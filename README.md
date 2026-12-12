<div align="center">

# KeymouseGo

<br>
<img src="Preview.png" width="50%" height="50%" />

<div>
    <img alt="platform" src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-blueviolet">
</div>
<div>
    <img alt="license" src="https://img.shields.io/github/license/slvain27/KeymouseGo">
    <img alt="language" src="https://img.shields.io/badge/python-%3E%3D%203.7-green">
    <img alt="stars" src="https://img.shields.io/github/stars/slvain27/KeymouseGo?style=social">
</div>
<br>

[简体中文](README.md) | [English](README_en-US.md)

</div>

功能：记录用户的鼠标键盘操作，通过触发按钮自动执行之前记录的操作，可设定执行的次数，可以理解为 `精简绿色版` 的 `按键精灵`。

用途：在进行某些操作简单、单调重复的工作时，使用本软件就可以很省力了。自己只要做一遍，然后接下来就让电脑来做。

> 本项目基于 [taojy123/KeymouseGo](https://github.com/taojy123/KeymouseGo) 修改而来，在保留原有功能的基础上做了一些改进（见下方「本仓库的改进」）。


# 目录

+ [安装](#安装)
+ [使用方法](#使用方法)
  + [基本操作](#基本操作)
  + [提示](#提示)
  + [脚本语法说明](#脚本语法说明)
+ [本仓库的改进](#本仓库的改进)
+ [许可证](#许可证)


# 安装

该软件通过 `Python` 语言编写，已打包为可执行文件，未安装 `Python` 的用户可直接下载 [release](https://github.com/slvain27/KeymouseGo/releases) 版本，直接点击 `KeymouseGo` 运行。

### 源码打包可执行文件

```
1. 安装 Python3
2. pip 安装依赖
- (Windows) pip install -r requirements-windows.txt
- (Linux/MacOS) pip3 install -r requirements-universal.txt
3. pip 安装 pyinstaller
- pip install pyinstaller
4. pyinstaller 打包
- (Windows) pyinstaller -F -w --add-data "./assets;assets" KeymouseGo.py
- (Linux X11) pyinstaller -F -w --add-data "./assets:assets" --hidden-import "pynput.keyboard._xorg" --hidden-import "pynput.mouse._xorg" KeymouseGo.py
- (Linux Wayland) pyinstaller -F -w --add-data "./assets:assets"  --hidden-import "pynput.keyboard._uinput" --hidden-import "pynput.mouse._uinput" KeymouseGo.py
- (MacOS) pyinstaller -F -w --add-data "./assets:assets" --hidden-import "pynput.keyboard._darwin" --hidden-import "pynput.mouse._darwin" KeymouseGo.py
```

打包完成后，可执行文件在项目路径的 `dist` 文件夹内。

> 说明：在 Python 3.11 及以上环境，`pyWinhook` 没有预编译轮子（需要 MSVC 编译）。本仓库已内置纯 ctypes 的钩子实现 `Recorder/Win32Hook.py` 作为兜底，无需编译即可打包。打包时建议额外加上 `--hidden-import Recorder.Win32Hook` 与 `--collect-data qt_material`。


# 使用方法

## 基本操作

### 桌面模式

1、点击 `录制` 按钮，开始录制。

2、在计算机上进行任意操作，如点击鼠标、键盘输入，这部分的动作会被记录下来。

3、点击 `结束` 按钮，结束录制。

4、点击 `启动` 按钮，计算机会重复执行一遍第2步中所录制的动作。

### 命令行模式

直接运行指定脚本:
```
> ./KeymouseGo scripts/0314_1452.txt
```

运行指定脚本3次:
```
> ./KeymouseGo scripts/0314_1452.txt -rt 3
> ./KeymouseGo scripts/0314_1452.txt --runtimes 3
```

## 提示

1、可设置脚本重复执行的次数，如果为 `0` 即为无限循环。

2、默认启动热键为 `F6`，功能等同于 `启动` 按钮；默认终止热键为 `F9`，按下后将会停止正在运行的脚本。

3、录制时只记录鼠标点击动作和键盘动作，不记录鼠标移动轨迹。

4、每次录制结束后都会在 `scripts` 目录下生成一个新的脚本文件。

5、运行前可以在列表中选择一个需要执行的脚本。

6、`scripts` 下的脚本文件内容可以修改，修改时可参考如下所述 `脚本格式说明`。

7、热键设置中的 `Middle` 指代鼠标中键，`XButton` 指代鼠标侧键。

8、由于程序速度受限，当输入的鼠标速度大于一定值时脚本将无法以预期的输入速度执行。

9、部分系统环境中，可能出现无法录制完整的鼠标事件的情况，请以管理员身份/root 身份运行此工具即可正常使用。

10、使用 Mac 的用户，需要确保程序在辅助功能白名单，如果使用打包的 exec 文件，则还需要确保终端也在辅助功能白名单。如果 app 程序闪退，请尝试给予 `~/.qt_material` 目录下文件的写权限:
```bash
chmod -R 770 ~/.qt_material
```

11、对于 Linux/Mac 用户，如果在以管理员身份运行后仍然存在无法录制或执行的问题，可以参考 [pynput 的文档](https://pynput.readthedocs.io/en/latest/limitations.html)。

## 脚本语法说明

> 演示屏幕分辨率为 `1920 * 1080`

脚本为 `json5` 格式，按顺序每个最内层的 json object 代表一个事件：

```json5
{
  scripts: [
    // 开始运行 `3000ms` 后，在屏幕相对坐标 `(0.05208, 0.1852)` 即 `(100,200)` 处 `按下鼠标右键`；
    {type: "event", event_type: "EM", delay: 3000, action_type: "mouse right down", action: ["0.05208%", "0.1852%"]},
    // 等待 `50ms` 后在相同位置 `抬起鼠标右键`；
    // 横纵坐标为 [-1, -1] 时，表示在鼠标当前所在位置执行操作。
    {type: "event", event_type: "EM", delay: 50, action_type: "mouse right up", action: [-1, -1]},
    // 等待 `1000ms` 后 `按下 f 键`；
    {type: "event", event_type: "EK", delay: 1000, action_type: "key down", action: [70, 'F', 0]},
    // 等待 `50ms` 后 `抬起 f 键`；
    {type: "event", event_type: "EK", delay: 50, action_type: "key up", action: [70, 'F', 0]},
    // 等待 `100ms` 后，在屏幕相对坐标 `(0.2604, 0.4630)` 即 `(500, 500)` 处 `按下鼠标左键`；
    {type: "event", event_type: "EM", delay: 100, action_type: "mouse left down", action: ["0.2604%", "0.4630%"]},
    // 等待 `100ms` 后，鼠标移动至相对坐标 `(0.2604, 0.5556)` 即 `(500, 600)` 位置；
    {type: "event", event_type: "EM", delay: 100, action_type: "mouse move", action: ["0.2604%", "0.5556%"]},
    // 等待 `100ms` 后，在屏幕相对坐标 `(0.3125, 0.5556)` 即 `(600, 600)` 处 `抬起鼠标左键`；
    {type: "event", event_type: "EM", delay: 100, action_type: "mouse left up", action: ["0.3125%", "0.5556%"]},
    // 等待 `100ms` 后，在当前位置输入 `你好 world` 文字。
    {type: "event", event_type: "EX", delay: 100, action_type: "input", action: "你好 world"}
  ]
}
```


## 高级功能

功能的使用详见原项目 [wiki](https://github.com/taojy123/KeymouseGo/wiki/文档#脚本语法)。


# 本仓库的改进

在 [taojy123/KeymouseGo](https://github.com/taojy123/KeymouseGo) 的基础上，本仓库做了以下改进：

1. **修复中断后修饰键粘滞**：脚本在运行中被停止时，如果正处于 `Ctrl` / `Shift` / `Alt` 等修饰键（或鼠标按键）按下状态，程序会自动补发抬起事件，不再需要手动按两下才能取消。脚本结束、异常退出、暂停、关闭程序时同样会兜底释放。

2. **日志更易读**：运行/录制日志由原来的机器格式（如 `mouse move at [...] after 403ms`）改为中文可读格式，并带动作序号、坐标换算成像素与相对比例，例如：
   ```
   #12  键盘按下 左Ctrl  延迟 100ms
   #3   鼠标移动  (1879, 1096) 相对 48.9%,50.7%  延迟 403ms
   ```

3. **纯 ctypes 钩子兜底**：新增 `Recorder/Win32Hook.py`，用纯 ctypes 实现 `WH_KEYBOARD_LL` / `WH_MOUSE_LL` 钩子，替代需要 MSVC 编译的 `pyWinhook`（Python 3.11+ 无预编译轮子）。原有 `pyWinhook` 可用时仍优先使用，行为不变。

4. **文案集中管理**：新增 `Event/EventText.py`，日志文案与单位换算集中在此，方便按需修改措辞。


# 许可证

本项目沿用原项目的 [GPL-3.0](LICENSE) 许可证。


# 致谢

本项目基于 [taojy123/KeymouseGo](https://github.com/taojy123/KeymouseGo) 修改而来，感谢原作者 [taojy123](https://github.com/taojy123) 的开源贡献。
