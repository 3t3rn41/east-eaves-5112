"""East Eaves EE-2.2. Read-only in Blender 4.5.18. Only Blender's Python libraries are used.
Checks native render settings, editorial timing, keys, evaluated footwear, anchors and supports.
Distances in the log are in mm unless the label specifies metres. The file on disk is never saved.
"""
import bpy
from mathutils import Vector
from collections import Counter
import math
import numpy as np

s = bpy.context.scene
O = s.objects
CUTS = (1, 156, 289, 423, 577)
CAST = ('Shuo', 'Guan')
SIDES = ('.L', '.R')
TAGS = ('MS_', 'WD_')
OBSTACLES = ((12325.,13015.,530.), (30520.,32060.,0.), (49500.,50320.,635.))

def check(val, code, *info):
    if not val:
        raise ValueError(code, *info)

def ordinal(prefix):
    found = [o for o in O if o.name.startswith(prefix)]
    check(len(found)==1, 'object', prefix)
    return found[0]

def animated(o):
    return (o.animation_data is not None and o.animation_data.action
            and o.animation_data.action_slot and len(o.animation_data.action.fcurves)>0)

def plan():
    R = s.render
    S = R.image_settings
    check(s.get('Version')=='EE-2.2' and len(bpy.data.scenes)==1, 'edition')
    check((s.frame_start,s.frame_end,s.frame_step)==(1,576,1), 'duration')
    check((R.fps,R.fps_base,R.resolution_x,R.resolution_y,R.resolution_percentage)==(24,1.,1280,720,100), 'output')
    check(R.filepath.replace(chr(92),'/')=='//../04_render/S01/EastEaves_####' and
          (S.file_format,S.color_mode,S.color_depth)==('PNG','RGB','16'), 'plates')
    check(s.unit_settings.scale_length==1 and s.unit_settings.system=='METRIC', 'metric')
    check(R.engine=='CYCLES' and s.cycles.samples==96 and s.cycles.use_denoising
          and s.cycles.denoiser=='OPENIMAGEDENOISE' and not s.cycles.use_adaptive_sampling, 'sampling')
    V = s.view_settings
    check((V.view_transform,V.look)==('AgX','AgX - Medium High Contrast')
          and abs(V.exposure-.226)<1e-5 and V.gamma==1, 'grade')
    check(R.use_motion_blur and abs(R.motion_blur_shutter-.198)<1e-5 and
          s.use_nodes and R.use_compositing and any(n.type=='GLARE' for n in s.node_tree.nodes), 'finish')
    check(not any((bpy.data.libraries,bpy.data.sounds,bpy.data.movieclips,bpy.data.cache_files,
                   bpy.data.fonts,bpy.data.volumes,s.rigidbody_world)), 'external')
    if s.sequence_editor:
        check(len(s.sequence_editor.strips)==0, 'editor media')
    check(not [m for m in bpy.data.images if m.source in ('FILE','SEQUENCE','MOVIE','TILED') and m.filepath], 'media')
    check(not bpy.utils.blend_paths(absolute=True,packed=False), 'disk paths')
    for db in (bpy.data.objects,bpy.data.meshes,bpy.data.collections,bpy.data.armatures,
               bpy.data.actions,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
        check(all(x.users for x in db),'orphan data')
    for a in bpy.data.actions:
        for fc in a.fcurves:
            check(fc.is_valid and not fc.mute and fc.keyframe_points, 'curve', a.name, fc.data_path)
    for m in bpy.data.materials:
        check(m.use_nodes and any(n.type=='OUTPUT_MATERIAL' and n.inputs['Surface'].is_linked
              for n in m.node_tree.nodes), 'material', m.name)
    for t in bpy.data.node_groups:
        check(not any(n.type.startswith(('SIMULATION','BAKE')) for n in t.nodes), 'time dependent cache')
    for o in O:
        check(all(m.type in ('ARMATURE','NODES') for m in o.modifiers), 'modifier',o.name)
        check((o.type!='MESH' or o.visible_camera) and not o.hide_render and not o.hide_viewport, 'visibility',o.name)
        if o.type=='MESH':
            check(not any(m is None for m in o.data.materials), 'slot',o.name)
            if o.name.startswith(TAGS):
                role = CAST[int(o.name.startswith('WD_'))]
                mod = next((m for m in o.modifiers if m.type=='ARMATURE'),None)
                check(mod and mod.show_render and mod.show_viewport and mod.object==O['RIG_'+role],
                      'skin',o.name)
            for m in o.modifiers:
                if m.type=='NODES':
                    check(m.node_group and m.show_render and m.show_viewport and
                          any(n.type=='SET_POSITION' for n in m.node_group.nodes), 'compression',o.name)
    markers = sorted(s.timeline_markers,key=lambda q:q.frame)
    check(tuple(m.frame for m in markers)==CUTS[:-1] and len(bpy.data.cameras)==4,'cuts')
    for k,m in enumerate(markers,1):
        tag = 'S%02d'%k
        c = m.camera
        check(c and m.name.split()[0]==tag and c.name=='CAM_'+tag and animated(c) and animated(c.data)
              and c.data.dof.use_dof and c.data.sensor_width==36., 'shot',k)
    for j,role in enumerate(CAST):
        o = O.get('RIG_'+role)
        check(o and o.type=='ARMATURE' and animated(o) and o.data.pose_position=='POSE'
              and len(o.pose.bones)==(70,68)[j], 'skeleton',role)
        for k in ('eye','eyelid','brow','humerus','radius','palm','thumb_03','index_03',
                  'middle_03','ring_03','little_03','femur','tibia','foot'):
            check(all(k+t in o.pose.bones for t in SIDES), 'bone',role,k)
        check(all(len(fc.keyframe_points)==2082 for fc in o.animation_data.action.fcurves), 'subkeys',role)
    for tag in ('MS_01_Face','MS_34_Dispatch','MS_36_Belt_loop','MS_37_Coat_loop','WD_07_Helm',
                'WD_31_Lamellar','WD_01_Face','PROP_01','PROP_03','RIDGE_Running course.A','RIDGE_Running course.B'):
        ordinal(tag)
    for tag,n in [('BIRD_',15),('FX_Clay',55)]:
        check(sum(1 for o in O if o.name.startswith(tag) and animated(o))==n, 'motion objects',tag)
    check(len([o for o in O if o.type=='MESH' and o.data.shape_keys and animated(o.data.shape_keys)])>=10, 'banners')
    print('CHECK scene', len(O), 'objects', len(bpy.data.meshes),'meshes', len(bpy.data.actions),
          'actions', len(bpy.data.materials),'shaders',flush=True)

def vertices(mesh):
    xyz=np.empty(len(mesh.vertices)*3,dtype='f')
    mesh.vertices.foreach_get('co',xyz)
    return xyz.reshape(-1,3).astype(float)

def cloud(o,dg):
    geo=o.evaluated_get(dg)
    T=np.array(geo.matrix_world,dtype=float)
    return (vertices(geo.data)@T[:3,:3].T+T[:3,3])*1000.

def rolling_origin(f,world,local):
    # The material point supporting a rigid, rounded sole advances along its lower hull.
    # Use true mm of tread to account for the change between successive contact vertices.
    p=world[:2]-local[:2]
    if f<=437:
        edge=[(-84,63),(-74,82),(-60,87),(137,87),(160,86),(185,78),(200,61),(205,49)]
        tread=[0.]
        for (x,y),(a,b) in zip(edge,edge[1:]):
            tread.append(tread[-1]+math.hypot(a-x,b-y)-(a-x))
        k=min(range(len(edge)),key=lambda i:abs(edge[i][0]-local[0]))
        p[0]-=tread[k]-tread[2]
    return p

def architecture():
    d=bpy.context.evaluated_depsgraph_get()
    def bounds(name):
        v=cloud(ordinal(name),d)
        return tuple(float(x) for x in (v[:,0].min(),v[:,0].max(),v[:,2].max()))
    zones=(bounds('PROP_01'),(bounds('RIDGE_Running course.A')[1],bounds('RIDGE_Running course.B')[0],0.),bounds('PROP_03'))
    for now,design in zip(zones,OBSTACLES):
        check(max(abs(x-y) for x,y in zip(now,design))<.09,'obstacle',now)
    return zones

def point(r,key,delta=None):
    b=r.pose.bones[key]
    u=b.head
    if delta is not None:
        u=u+(b.matrix.to_3x3()@b.bone.matrix_local.to_3x3().inverted())@Vector(delta)
    return r.matrix_world@u

def margin(p):
    c=s.camera
    v=c.matrix_world.inverted()@p
    if v.z>=0:return -999.
    k=1280*c.data.lens/(-v.z*c.data.sensor_width)
    return min(640-abs(v.x)*k,360-abs(v.y)*k)

def measure():
    start=s.frame_current
    try:
        plan()
        s.frame_set(1)
        zones=architecture()
        rigs=[O['RIG_'+n] for n in CAST]
        boots={(j,t):ordinal(TAGS[j]+'24_Boot'+t) for j in range(2) for t in SIDES}
        # Local rolling support comes from the boot mesh in its own rest pose.
        local={}
        for (j,t),o in boots.items():
            b=rigs[j].data.bones['foot'+t]
            local[j,t]=(vertices(o.data)-np.array(b.head_local))*1000.
        palms=[ordinal('MS_16_Glove'+t) for t in SIDES]
        knees=[ordinal('WD_23_Knee'+t) for t in SIDES]
        travel=[[] for _ in range(4)]
        err=[0.,0.]
        holds=[0,0]
        pose_error=0.
        footing=Counter()
        previous={}
        slips=[]
        gaps={(j,t,k):[] for j,t in boots for k in range(3)}
        floor=[]
        support=[[],[],[],[]]
        runout={}
        heel_contact=[[],[]]
        corridor=[]
        for f in range(1,577):
            s.frame_set(f)
            d=bpy.context.evaluated_depsgraph_get()
            u=sum(f>=c for c in CUTS[1:-1])
            c=s.camera
            check(c.name=='CAM_S%02d'%(u+1) and c.data.dof.focus_distance>.5 and 28<c.data.lens<110, 'camera',f)
            travel[u].append(c.matrix_world.translation.copy())
            A,B=(point(r,'hips') for r in rigs)
            if f==1:check(abs((A.x-B.x)-2.94)<.0002, 'separation')
            if f<385:check(2.3<A.x-B.x<3.55,'spacing',f)
            if f==144:check(A.x-B.x<2.91,'closing after first obstacle',f)
            if f==251:check(A.x-B.x>3.01,'separation over the alley',f)
            if 480<=f<=505:
                # Read positions directly from the bones, including the feet and the palms that brake on the roof.
                runout[f]=[1000.*v.x for v in [A,B,point(rigs[0],'palm.R'),point(rigs[0],'palm.L'),
                                                 point(rigs[1],'tibia.R'),point(rigs[1],'tibia.L')]]
                for n,touch in enumerate([484,482]):
                    if f>=touch:
                        v=cloud(palms[n],d)
                        z=v[v[:,0]<=v[:,0].min()+.43*np.ptp(v[:,0]),2].min()
                        check(-.05<z<1.35,'palm heel',n,f,float(z))
                        heel_contact[n].append(float(z))
                for n,touch in enumerate([487,486]):
                    if f>=touch:
                        z=cloud(knees[n],d)[:,2].min()
                        check(-.075<z<1.35,'first kneel',n,f,float(z))
            if f>=494:
                check(A.z<.174 and .376<B.z<.448 and point(rigs[0],'head').x>A.x+.512
                      and point(rigs[1],'head').x>B.x+.366,'fall',f)
            if f>=493:
                for i,o in enumerate(palms+knees):
                    low=float(cloud(o,d)[:,2].min())
                    check(-.075<low<1.35,'settled contact',o.name,f,low)
                    support[i].append(low)
            for k,(t,first) in enumerate(zip(SIDES,(448,455))):
                if f<first:continue
                v=point(rigs[1],'palm'+t,(0.,(-.0305 if not k else .0305),-.0815))
                target=point(rigs[0],'loop'+t)
                delta=1000.*(v-target).length
                check(delta<.016,'hold',t,f,delta)
                holds[k]+=1
                err[k]=max(err[k],delta)
                if f<=522:check(margin(v)>8.,'hand in frame',f,t)
            for j,r in enumerate(rigs):
                # The opening and ending singles have a different field than the full-body shots.
                if j==0 or (60<=f<=517):
                    check(margin(point(r,'eye.R'))>9., 'gaze in frame',r.name,f)
                for t in SIDES:
                    for a,b,size in [('humerus','radius',326+15*j),('radius','palm',274+18*j),
                                     ('femur','tibia',449+7*j),('tibia','foot',443+5*j)]:
                        dev=abs((point(r,a+t)-point(r,b+t)).length*1000.-size)
                        pose_error=max(dev,pose_error)
                        check(dev<.055,'limb length',f,j,t,a,dev)
                    key=(j,t)
                    v=cloud(boots[key],d)
                    idx=int(v[:,2].argmin())
                    low=float(v[idx,2])
                    floor.append(low)
                    check(low>-.068,'roof plane',key,f,low)
                    if (70<=f<=124 or 204<=f<=257 or 343<=f<=389):
                        px=margin(point(r,'foot'+t))
                        corridor.append(px)
                        check(px>8.,'crossing in frame',f,j,t)
                    # A rolling sole changes its lowest vertex. Subtract the rest-space offset
                    # and tread length to compare the effective support point.
                    if f<=445 and abs(low)<.035:
                        pivot=rolling_origin(f,v[idx],local[key][idx])
                        if key in previous and previous[key][0]==f-1:
                            slip=float(np.linalg.norm(pivot-previous[key][1]))
                            slips.append((slip,f,j,t))
                            check(slip<.14,'slip',key,f,slip)
                            footing[key]+=1
                        previous[key]=(f,pivot)
                    if f>400:continue
                    left,right=float(v[:,0].min()),float(v[:,0].max())
                    for k,(a,b,crown) in enumerate(zones):
                        if left<=b and right>=a:
                            # Conservative clearance of the entire shoe over the rectangular footprint.
                            gaps[j,t,k].append((low-crown,f))
                            check(low-crown>15.,'obstruction',f,key,k,low-crown)
            if f%144==0:print('FRAME validated',f,flush=True)
        check(min(footing[key] for key in boots)>50,'ground contacts',footing)
        check(all(len(v)>=3 for v in gaps.values()),'crossings')
        clearance=[min(min(gaps[j,t,k]) for j,t in boots) for k in range(3)]
        dist=[sum((p-q).length for p,q in zip(g,g[1:])) for g in travel]
        check(min(dist)>10.,'tracking')
        check(all(g[0]>z for g,z in zip(clearance,[154.,531.,98.])), 'clearance minima')
        check(holds==[129,122],'latches')
        travel_after=[round(runout[494][i]-runout[st][i],3) for i,st in enumerate([482,482,482,484,486,487])]
        check(180.<travel_after[0]<275. and 310.<travel_after[1]<430.,'forward momentum',travel_after)
        check(0.<travel_after[3]<travel_after[2]<travel_after[0],'hands brake before hips',travel_after)
        check(all(37.<q<105. for q in travel_after[4:]),'kneeling brake',travel_after)
        speed=[(runout[t+1][0]-runout[t-1][0])*.012 for t in range(482,495,2)]
        check(all(a>b>0 for a,b in zip(speed,speed[1:])) and speed[-1]<.025,'deceleration',speed)
        check(max(abs(runout[t][i]-runout[494][i]) for i in (0,1) for t in range(495,506))<.025,'settled hips')
        print('CHECK advance mm (hips A, B, palms R/L, knees R/L)',travel_after)
        print('CHECK central velocity m/s, every other frame, 482 to 494',[round(v,5) for v in speed])
        print('CHECK palm heel mm',[(min(k),max(k)) for k in heel_contact])
        print('CHECK limb mm',pose_error,'boot Z',min(floor),'ground pairs',dict(footing),'max drift mm',max(slips))
        print('CHECK clearance mm and frame',clearance,'contact samples', {str(k):len(a) for k,a in gaps.items()})
        print('CHECK grip mm',err,'tested',holds,'palms and pads mm',[(min(a),max(a)) for a in support])
        print('CHECK camera travel metres',dist,'ankle margin at crossings px',min(corridor))
        print('RESULT PASS | EE-2.2 | 576 frames, 9216 segment checks, 2304 evaluated boots, 251 locks, 12 crossings')
    finally:
        s.frame_set(start)

if __name__=='__main__':
    measure()
