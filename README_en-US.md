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

Features:
  + Record mouse/keyboard operations
  + Reproduce operations recorded before
  + Can be regarded as simplified *Quick Macro*

Usage:
  + Free users away from works that are simple and repetitive
  + You can record the necessary operations once and left the rest of works to computer

> This project is a modified fork of [taojy123/KeymouseGo](https://github.com/taojy123/KeymouseGo). See [Improvements](#improvements) for what has been changed.


# Table of content

- [KeymouseGo](#keymousego)
- [Table of content](#table-of-content)
- [Installation](#installation)
    - [Bundle with source code](#bundle-with-source-code)
- [Usage](#usage)
  - [Basic operation](#basic-operation)
    - [Desktop mode](#desktop-mode)
    - [Command line mode](#command-line-mode)
  - [Tips](#tips)
  - [Grammar of scripts](#grammar-of-scripts)
  - [Advanced Operations](#advanced-operations)
- [Improvements](#improvements)
- [License](#license)
- [Acknowledgements](#acknowledgements)

# Installation

This program is written in `Python` and packed as executable file. You can download [release version](https://github.com/slvain27/KeymouseGo/releases) directly without installation of Python.

### Bundle with source code

```
1. Install Python 3
2. Install requirement with pip3
- (Windows) pip install -r requirements-windows.txt
- (Linux/MacOS) pip3 install -r requirements-universal.txt
3. Install pyinstaller
-  pip install pyinstaller
4. Bundle with pyinstaller
- (Windows) pyinstaller -F -w --add-data "./assets;assets" KeymouseGo.py
- (Linux X11) pyinstaller -F -w --add-data "./assets:assets" --hidden-import "pynput.keyboard._xorg" --hidden-import "pynput.mouse._xorg" KeymouseGo.py
- (Linux Wayland) pyinstaller -F -w --add-data "./assets:assets"  --hidden-import "pynput.keyboard._uinput" --hidden-import "pynput.mouse._uinput" KeymouseGo.py
- (MacOS) pyinstaller -F -w --add-data "./assets:assets" --hidden-import "pynput.keyboard._darwin" --hidden-import "pynput.mouse._darwin" KeymouseGo.py
```

The executable program would appear at folder `your_poject_location/dist`.

> Note: on Python 3.11+, `pyWinhook` has no prebuilt wheel (it requires MSVC to build). This repo bundles a pure-ctypes fallback hook `Recorder/Win32Hook.py`, so no compiler is needed. When packaging, it is recommended to also add `--hidden-import Recorder.Win32Hook` and `--collect-data qt_material`.

# Usage

## Basic operation

### Desktop mode

1. Click `Record` button to start recording

2. Do anything like clicking mouse or tapping keyboard, which will be recorded

3. Click `Finish` button to stop recording

4. Click `Launch` button to reproduce the operation recorded in step 2

### Command line mode

Run specific script
```
> ./KeymouseGo scripts/0314_1452.txt
```

Run specific script for 3 times
```
> ./KeymouseGo scripts/0314_1452.txt -rt 3
> ./KeymouseGo scripts/0314_1452.txt --runtimes 3
```

## Tips

1. The program will endlessly run the script if run times is set to `0`

2. The default launch hotkey is `F6`, which functions the same as the launch button. The default stop hotkey is `F9`, which will terminate the running script

3. Only mouse click operation and keyboard operation will be recorded. Mouse trail won't be recorded.

4. A new script file will be generated in directory `scripts` at the end of recording.

5. You can choose the script to run in choice list.

6. The content of script can be edited with reference of `Grammar of script`.

7. In hotkey setting, `Middle` refers mouse middle button and `XButton` refers mouse side button.

8. Due to the limitation of execution speed, the running speed cannot be set too high.

9. In some system environment, there may be circumstances that the mouse events cannot be fully recorded. To settle this, you can run this program as administrator/root.

10. For mac users, make sure that application must be white listed under Enable access for assistive devices. You may also need to whitelist terminal application if running from terminal. If the app crashes, you may try to give write permission for directory `~/.qt_material`.
```bash
chmod -R 770 ~/.qt_material
```

11. For Linux/Mac users, if you have problems recording or executing event after running this program as root, you may refer to [documentation of pynput](https://pynput.readthedocs.io/en/latest/limitations.html)

## Grammar of scripts
> Assume that the resolution of screen is `1920 * 1080`

The script is saved in `json5` format, in which each line represents an event
```json5
{
  scripts: [
    // Press mouse right button at the relative coordinates `(0.05208, 0.1852)`(i.e. absolute coordinates `(100,200)`) after 3000ms
    {type: "event", event_type: "EM", delay: 3000, action_type: "mouse right down", action: ["0.05208%", "0.1852%"]},
    // Release mouse right button at the coordinates after 50ms
    // The mouse event will execute on the position that the cursor is currently in when the coordinate is set to [-1, -1]
    {type: "event", event_type: "EM", delay: 50, action_type: "mouse right up", action: [-1, -1]},
    // Press key 'f' after 1000ms
    {type: "event", event_type: "EK", delay: 1000, action_type: "key down", action: [70, 'F', 0]},
    // Release key 'f' after 50ms
    {type: "event", event_type: "EK", delay: 50, action_type: "key up", action: [70, 'F', 0]},
    // Press mouse left button at the relative coordinates `(0.2604, 0.4630)`(i.e. absolute coordinates `(500,500)`) after 100ms
    {type: "event", event_type: "EM", delay: 100, action_type: "mouse left down", action: ["0.2604%", "0.4630%"]},
    // Move mouse to the relative coordinates `(0.2604, 0.4630)`(i.e. absolute coordinates `(500,500)`) after 100ms
    {type: "event", event_type: "EM", delay: 100, action_type: "mouse move", action: ["0.2604%", "0.5556%"]},
    // Release mouse left button at the relative coordinates `(0.3125, 0.5556)`(i.e. absolute coordinates `(600,600)`) after 100ms
    {type: "event", event_type: "EM", delay: 100, action_type: "mouse left up", action: ["0.3125%", "0.5556%"]},
    // Input 'Hello world' at current coordinate after 100ms
    {type: "event", event_type: "EX", delay: 100, action_type: "input", action: "你好 world"}
  ]
}
```
+ It is recommended to back up script before editing. And make sure to follow the format while editing, otherwise it may result in failure of execution.

## Advanced Operations

Please check the original project [wiki](https://github.com/taojy123/KeymouseGo/wiki/Document#grammar)

# Improvements

Built on top of [taojy123/KeymouseGo](https://github.com/taojy123/KeymouseGo), this repo adds:

1. **Fix stuck modifier keys on interruption**: when a running script is stopped while `Ctrl` / `Shift` / `Alt` (or a mouse button) is held down, the program now auto-releases it, so you no longer need to press the key twice. The same applies on normal completion, exception, pause, and window close.

2. **More readable logs**: logs are now human-friendly (e.g. `#12  keyboard down LeftCtrl  delay 100ms`) with an action index and pixel + relative coordinates, instead of the old machine format (`mouse move at [...] after 403ms`).

3. **Pure-ctypes hook fallback**: added `Recorder/Win32Hook.py`, a pure-ctypes implementation of `WH_KEYBOARD_LL` / `WH_MOUSE_LL` replacing `pyWinhook` (which has no prebuilt wheel on Python 3.11+). The original `pyWinhook` is still preferred when available.

4. **Centralized log text**: added `Event/EventText.py` to keep log wording and unit conversion in one place, making them easy to customize.

# License

This project keeps the original [GPL-3.0](LICENSE) license.

# Acknowledgements

This project is a modified fork of [taojy123/KeymouseGo](https://github.com/taojy123/KeymouseGo). Thanks to [taojy123](https://github.com/taojy123) for the open-source work.
