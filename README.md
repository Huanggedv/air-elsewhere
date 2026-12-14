# Air, Elsewhere

Air, Elsewhere 把加州伯克利的空气质量和风速数据转化成可见的变化。PM2.5 改变灯板颜色，风速改变镜组摆动速度。透明箱体内的雾让部分反射光路显现出来。

Air, Elsewhere is an ambient display for Berkeley, California. PM2.5 changes the LED color, wind speed changes how quickly the mirrors swing, and mist makes the reflected light visible.

![装置出雾实拍](<work/air_journal/final/Air, Elsewhere - Final Assembly and Tuning/assets/mist.jpg>)

## 过程记录 · Process

1. [早期过程日志](<work/air_journal/import/Air, Elsewhere - Process Journal/Air, Elsewhere - Process Journal.html>)记录概念草图、材料和初版原型。查看完整排版可先克隆仓库，再用浏览器打开 HTML。
2. [完整过程日志](<work/air_journal/expanded/Air, Elsewhere - Full Journal/Air, Elsewhere - Full Journal.html>)整理结构迭代、设计选择和组装过程。
3. [最终组装与调试](<work/air_journal/final/Air, Elsewhere - Final Assembly and Tuning/Air, Elsewhere - Final Assembly and Tuning.html>)记录湿区水盒、磨砂扩散板、走线、凝结与实物状态。另附 [11 月 30 日出雾测试实拍](<work/air_journal/final/Air Elsewhere - November 30 mist test.mp4>)。
4. [装配与测试手册](outputs/V6_简装方盒/V6_光雾方盒_装配与测试手册.pdf)、[组装说明](outputs/V6_简装方盒/V6_简装方盒装配说明.md)和 [接线与上手指南](outputs/V6_上手测试/V6_从开箱到运行.md)对应 V6。打印、切割前请核对文件名中的版本和纸样尺寸。

## 代码与设计文件 · Code and design files

| 内容 | 路径 |
| --- | --- |
| 展演控制台，含 macOS、Windows 启动入口和离线记录 | [exhibit-controls](exhibit-controls/) |
| Feather ESP32 V2 Arduino 固件 | [AmbientBox](outputs/V6_上手测试/AmbientBox/) |
| V6 方盒、底座、水盒和亚克力切割文件 | [方盒](outputs/V6_简装方盒/) · [底座](outputs/V6_分体底座/) · [高水盒](outputs/V6_湿区高水盒/) · [切割纸样](outputs/V5_亚克力激光切割/) |
| 可交互爆炸图、Blender 装配和静帧 | [爆炸图编辑器](sites/air-elsewhere-exploded/) · [装配模型及图面](outputs/Air_Elsewhere_Film/) |
| 过程日志、CAD、动画及图面生成脚本 | [工作目录](work/) |
| 短片预览 | [项目开场](media/intro-preview.mp4) · [Berkeley API](media/berkeley-api-preview.mp4) · [光、镜面与雾](media/light-and-mist-preview.mp4) |

工作目录包含过程阶段的脚本。部分脚本依赖制作时的本地工具、字体或素材路径。展演控制台和爆炸图编辑器使用各自目录中的本地文件。

## 启动展演控制台 · Run the exhibit controls

从仓库根目录运行：

```sh
python3 exhibit-controls/serve.py --no-open
```

在桌面 Chrome 打开 `http://127.0.0.1:8769/`。界面支持预览，已烧录项目固件的 Feather 可用 USB 数据线连接。按[交接操作说明](<exhibit-controls/START HERE.txt>)连接板子并运行离线回放。离线数据为本项目的伯克利记录，数据管线由控制台向 Feather 发送。烧录和硬件验收参见[上手指南](outputs/V6_上手测试/V6_从开箱到运行.md)。

爆炸图编辑器可在本地浏览器打开 [index.html](sites/air-elsewhere-exploded/dist/index.html)。其部件、几何数据和相机控制代码都在同一目录。
