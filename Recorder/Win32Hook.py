"""纯 ctypes 的全局键鼠钩子，用来替代 pyWinhook

pyWinhook 只发布了源码包，在 Python 3.11+ 上需要 MSVC 才能编译；这个模块用
ctypes 直接调用 Win32 的低级钩子（WH_KEYBOARD_LL / WH_MOUSE_LL），对外提供
和 pyWinhook 一样的用法，方便打包和在没有编译环境的机器上运行：

    import pyWinhook-like as ...
    hm = HookManager()
    hm.KeyAll = handler
    hm.HookKeyboard()

    cpyHook.cSetHook(HookConstants.WH_MOUSE_LL, mouse_handler)
"""

import ctypes
import threading
from ctypes import wintypes

from loguru import logger

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

WH_KEYBOARD_LL = 13
WH_MOUSE_LL = 14
HC_ACTION = 0

WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105

WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
WM_MBUTTONDOWN = 0x0207
WM_MBUTTONUP = 0x0208
WM_MOUSEWHEEL = 0x020A
WM_XBUTTONDOWN = 0x020B
WM_XBUTTONUP = 0x020C

LLKHF_EXTENDED = 0x01
LLKHF_INJECTED = 0x10

KEY_MESSAGES = {
    WM_KEYDOWN: 'key down',
    WM_KEYUP: 'key up',
    WM_SYSKEYDOWN: 'key sys down',
    WM_SYSKEYUP: 'key sys up',
}

VK_NAMES = {
    0x08: 'back', 0x09: 'tab', 0x0C: 'clear', 0x0D: 'return',
    0x13: 'pause', 0x14: 'capital', 0x1B: 'escape', 0x20: 'space',
    0x21: 'prior', 0x22: 'next', 0x23: 'end', 0x24: 'home',
    0x25: 'left', 0x26: 'up', 0x27: 'right', 0x28: 'down',
    0x29: 'select', 0x2A: 'print', 0x2B: 'execute', 0x2C: 'snapshot',
    0x2D: 'insert', 0x2E: 'delete', 0x2F: 'help',
    0x5B: 'lwin', 0x5C: 'rwin', 0x5D: 'apps', 0x5F: 'sleep',
    0x6A: 'multiply', 0x6B: 'add', 0x6D: 'subtract',
    0x6E: 'decimal', 0x6F: 'divide',
    0x90: 'numlock', 0x91: 'scroll',
    0xA0: 'lshift', 0xA1: 'rshift',
    0xA2: 'lcontrol', 0xA3: 'rcontrol',
    0xA4: 'lmenu', 0xA5: 'rmenu',
    0x10: 'shift', 0x11: 'control', 0x12: 'menu',
}
VK_NAMES.update({0x30 + i: str(i) for i in range(10)})                  # 0-9
VK_NAMES.update({0x41 + i: chr(0x61 + i) for i in range(26)})          # a-z
VK_NAMES.update({0x60 + i: 'numpad%d' % i for i in range(10)})         # 小键盘
VK_NAMES.update({0x70 + i: 'f%d' % (i + 1) for i in range(24)})        # f1-f24


class KeyboardEvent:
    """尽量贴近 pyWinhook 的 KeyboardEvent，只保留本项目用到的字段"""

    __slots__ = ('MessageName', 'KeyID', 'Key', 'Extended', 'ScanCode', 'Injected')

    def __init__(self, message_name, key_id, key, extended, scan_code=0, injected=False):
        self.MessageName = message_name
        self.KeyID = key_id
        self.Key = key
        self.Extended = extended
        self.ScanCode = scan_code
        self.Injected = injected

    def __repr__(self):
        return '<KeyboardEvent {0} {1}({2})>'.format(self.MessageName, self.Key, self.KeyID)


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [('vkCode', wintypes.DWORD),
                ('scanCode', wintypes.DWORD),
                ('flags', wintypes.DWORD),
                ('time', wintypes.DWORD),
                ('dwExtraInfo', ctypes.c_size_t)]


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [('pt', wintypes.POINT),
                ('mouseData', wintypes.DWORD),
                ('flags', wintypes.DWORD),
                ('time', wintypes.DWORD),
                ('dwExtraInfo', ctypes.c_size_t)]


HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.CallNextHookEx.restype = ctypes.c_ssize_t
user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE


def vk_to_name(vk_code: int) -> str:
    if vk_code in VK_NAMES:
        return VK_NAMES[vk_code]
    return 'vk_%02x' % (vk_code & 0xFF)


def _message_loop():
    """低级钩子需要在安装了钩子的线程里跑消息循环"""
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))


class HookManager:
    """对应 pyWinhook.HookManager 的键盘部分"""

    def __init__(self):
        self.KeyAll = None
        self._hook = None
        self._thread = None
        self._proc = HOOKPROC(self._keyboard_proc)

    def _keyboard_proc(self, n_code, w_param, l_param):
        if n_code == HC_ACTION and callable(self.KeyAll):
            message_name = KEY_MESSAGES.get(int(w_param))
            if message_name:
                info = ctypes.cast(l_param, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                event = KeyboardEvent(
                    message_name,
                    info.vkCode,
                    vk_to_name(info.vkCode),
                    bool(info.flags & LLKHF_EXTENDED),
                    info.scanCode,
                    bool(info.flags & LLKHF_INJECTED))
                try:
                    self.KeyAll(event)
                except Exception as e:
                    logger.error('Keyboard hook callback failed: {0}'.format(e))
        # 永远放行，不拦截真实按键
        return user32.CallNextHookEx(None, n_code, w_param, l_param)

    def _keyboard_loop(self):
        self._hook = user32.SetWindowsHookExW(
            WH_KEYBOARD_LL, self._proc, kernel32.GetModuleHandleW(None), 0)
        if not self._hook:
            logger.error('SetWindowsHookEx(WH_KEYBOARD_LL) failed, error code {0}'.format(
                ctypes.get_last_error()))
            return
        logger.debug('Keyboard hook installed (ctypes)')
        _message_loop()

    def HookKeyboard(self):
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._keyboard_loop, name='keyboard-hook', daemon=True)
        self._thread.start()


class HookConstants:
    WH_KEYBOARD_LL = WH_KEYBOARD_LL
    WH_MOUSE_LL = WH_MOUSE_LL


_mouse_procs = []


def _make_mouse_proc(handler):
    def proc(n_code, w_param, l_param):
        if n_code == HC_ACTION:
            info = ctypes.cast(l_param, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            msg = int(w_param)
            data = 0
            if msg == WM_MOUSEWHEEL:
                delta = ctypes.c_short((info.mouseData >> 16) & 0xFFFF).value
                data = 1 if delta > 0 else -1
            elif msg in (WM_XBUTTONDOWN, WM_XBUTTONUP):
                # 侧键：和 cpyHook 一样把 XBUTTON 值放到高位
                data = 0x10000 if ((info.mouseData >> 16) & 0xFFFF) == 1 else 0x20000
            try:
                handler(msg, info.pt.x, info.pt.y, data, info.flags, info.time, 0, '')
            except Exception as e:
                logger.error('Mouse hook callback failed: {0}'.format(e))
        return user32.CallNextHookEx(None, n_code, w_param, l_param)

    proc_ref = HOOKPROC(proc)
    _mouse_procs.append(proc_ref)
    return proc_ref


class cpyHook:
    """对应 pyWinhook.cpyHook"""

    @staticmethod
    def cSetHook(hook_type, handler):
        if hook_type != WH_MOUSE_LL:
            logger.warning('Only WH_MOUSE_LL is supported, got {0}'.format(hook_type))
            return

        def _mouse_loop():
            proc = _make_mouse_proc(handler)
            hook = user32.SetWindowsHookExW(
                WH_MOUSE_LL, proc, kernel32.GetModuleHandleW(None), 0)
            if not hook:
                logger.error('SetWindowsHookEx(WH_MOUSE_LL) failed, error code {0}'.format(
                    ctypes.get_last_error()))
                return
            logger.debug('Mouse hook installed (ctypes)')
            _message_loop()

        threading.Thread(target=_mouse_loop, name='mouse-hook', daemon=True).start()
