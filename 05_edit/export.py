"""Read the four bound shots and render a private set of checks or a replacement sequence.
Call with -- checks, -- S01, -- S02, -- S03, -- S04 or -- all.
Optional second argument optix selects the first available OptiX GPU. Default is the saved device.
"""
from pathlib import Path
import bpy
import sys
from datetime import datetime

def export(flags=None):
    s=bpy.context.scene
    if flags is None:flags=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    target=flags[0] if flags else 'checks'
    if target not in ('checks','all','S01','S02','S03','S04'):
        raise ValueError('Pass checks, all or one shot, e.g. S04')
    if len(flags)>2 or len(flags)>1 and flags[1].lower()!='optix':
        raise ValueError('The optional second argument is optix')
    if not bpy.data.filepath:raise RuntimeError('Open EastEaves.blend first')
    folder=Path(bpy.data.filepath).resolve().parents[1]/'04_render'/'review'
    root=folder/(datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'-'+target)
    old=(s.frame_current,s.render.filepath,s.cycles.device,s.render.use_persistent_data)
    markers=sorted(s.timeline_markers,key=lambda q:q.frame)
    if [m.frame for m in markers]!=[1,156,289,423]:
        raise ValueError('Unexpected shot ranges. Check the timeline markers before rendering')
    todo=[]
    for j,m in enumerate(markers):
        q=m.name.split()[0]
        if target not in (q,'all','checks'):continue
        if m.camera is None or m.camera.name!='CAM_'+q:raise ValueError('Camera',q)
        last=markers[j+1].frame-1 if j+1<len(markers) else s.frame_end
        seq=[(m.frame+last)//2] if target=='checks' else range(m.frame,last+1)
        for f in seq:todo.append((f,m,root/q/('EastEaves_%04d.png'%f)))
    if not todo:raise ValueError('Empty selection')
    prefs=None
    if len(flags)>1:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        old_compute=prefs.compute_device_type
        prefs.refresh_devices()
        old_use={a.id:a.use for a in prefs.devices}
    try:
        if prefs is not None:
            prefs.compute_device_type='OPTIX'
            prefs.refresh_devices()
            choices=[a for a in prefs.devices if a.type=='OPTIX']
            if not choices:raise RuntimeError('OptiX not available. Use the default command')
            for a in prefs.devices:a.use=(a.id==choices[0].id and a.type=='OPTIX')
            s.cycles.device='GPU'
            print('CHECK rendering device',choices[0].name,flush=True)
        s.render.use_persistent_data=True
        root.mkdir(exist_ok=False,parents=True)
        for f,m,path in todo:
            s.frame_set(f)
            if s.camera!=m.camera:raise RuntimeError('Camera at frame',f)
            path.parent.mkdir(parents=True,exist_ok=True)
            if path.exists():raise FileExistsError(path)
            s.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            if not path.is_file():raise RuntimeError('Render failed',f)
            print('FRAME',m.name,f,path.name,path.stat().st_size,flush=True)
        print('RESULT rendered',len(todo),'frames in',root,flush=True)
    finally:
        s.frame_set(old[0])
        s.render.filepath,s.cycles.device,s.render.use_persistent_data=old[1:]
        if prefs is not None:
            for a in prefs.devices:
                if a.id in old_use:a.use=old_use[a.id]
            prefs.compute_device_type=old_compute

if __name__=='__main__':
    export()
