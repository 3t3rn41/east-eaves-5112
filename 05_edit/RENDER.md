# 切点、重渲与编码

四镜由工程的标记与镜头绑定完成。针孔位置和朝向在摄影机物体上，镜头焦距、焦平面和光圈在相机数据上。最终辉光和混合量保存在同一场景的合成节点里。所有切点见 [shotlist.csv](../shotlist.csv)。原片连续使用第 1–576 帧，变速、叠字、外部剪辑及额外调色工程均为零。

## 复原画面

在 east-eaves 根目录运行。将 blender 换为本机 Blender 4.5.18 LTS 可执行文件。若命令路径带空格，在 PowerShell 用 & 和带引号的完整路径。

~~~
blender -b --factory-startup --disable-autoexec 01_project/EastEaves.blend --python-exit-code 1 -P 05_edit/export.py -- checks
~~~

- checks 单独输出 78、222、355、499 帧。将 checks 换为 S01、S02、S03、S04 或 all，可出一镜或全部 576 帧。默认沿用文件内设备。兼容的 NVIDIA 设备可在末尾追加空格和 optix，使用第一个可用的 OptiX 设备。
- 脚本核对标记与每个待渲帧的机位，结果写入 04_render/review/时间戳-选择项/镜号/。适合与原图并排比较。保存的 Blender 默认输出槽以 //../04_render/S01/EastEaves_#### 起始，直接执行整段动画前先把输出改到工作副本的新目录。只核一帧也可切到目标帧按 F12。
- 保持 Cycles 96 采样、OpenImageDenoise、五次最大反弹、运动模糊快门 0.198、AgX / Medium High Contrast、曝光 +0.226、Gamma 1。RGB 16 位 PNG，1280×720，100%，24 fps。制作时采用 OptiX。显卡、驱动和去噪设备可能带来微小像素差，优先对照镜头、遮挡、颜色和焦点。

## 重新编码

使用 04_render 四镜的连续原图。每个目录保留对应的帧号范围。可选装带 libx264 的 FFmpeg 用以下命令在本地生成 07_output/Review.mp4。命令适用于 PowerShell 与 Bash。复用修订后的原图时，将四个输入路径分别指向工作副本。保留原始序号和每镜张数。

~~~
ffmpeg -n -hide_banner -loglevel error -framerate 24 -start_number 1 -i 04_render/S01/EastEaves_%04d.png -framerate 24 -start_number 156 -i 04_render/S02/EastEaves_%04d.png -framerate 24 -start_number 289 -i 04_render/S03/EastEaves_%04d.png -framerate 24 -start_number 423 -i 04_render/S04/EastEaves_%04d.png -filter_complex "[0:v][1:v][2:v][3:v]concat=n=4:v=1:a=0,scale=1280:720:in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p[v]" -map "[v]" -an -map_metadata -1 -fps_mode cfr -r 24 -frames:v 576 -c:v libx264 -threads 8 -preset slow -profile:v high -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -g 48 -force_key_frames "0,6.458333333,12,17.583333333" -crf 12 -movflags +faststart 07_output/Review.mp4
~~~

主片采用 BT.709、有限范围、H.264 High、yuv420p、CRF 12。小样分别选单镜原图，以 640×360、24 fps、CRF 22、最大码率 1000 kbit/s 和缓冲 1750 kbit 编码。原图已经过色彩管理，保持输入原色值。输入 PNG 位深为每通道 16 位，供二次剪辑或逐帧检查。
