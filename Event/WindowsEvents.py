import pyperclip
import win32api

from Event.Event import Event
from Event.EventText import describe as describe_event
from loguru import logger

import ctypes
import win32con
user32 = ctypes.windll.user32
user32.SetProcessDPIAware()
numofmonitors = user32.GetSystemMetrics(win32con.SM_CMONITORS)
# 主屏分辨率
SW, SH = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)

# 记录脚本按下后还没有释放的按键与鼠标按钮
# 脚本被中断时（比如脚本里 Ctrl down 之后按了停止热键）系统会一直认为这些键还按着，
# 需要手动补按才能恢复，这里统一记录下来用于中断时释放
_pressed_keys: dict = {}            # {key_code: extended}
_pressed_mouse_buttons: list = []   # ['left', 'right', 'middle']

MOUSEEVENTF_DOWN = {
    'left': win32con.MOUSEEVENTF_LEFTDOWN,
    'right': win32con.MOUSEEVENTF_RIGHTDOWN,
    'middle': win32con.MOUSEEVENTF_MIDDLEDOWN,
}
MOUSEEVENTF_UP = {
    'left': win32con.MOUSEEVENTF_LEFTUP,
    'right': win32con.MOUSEEVENTF_RIGHTUP,
    'middle': win32con.MOUSEEVENTF_MIDDLEUP,
}


def release_pressed():
    """释放脚本按下但还没有释放的按键 / 鼠标按钮，返回释放前的快照

    快照可以直接传给 restore_pressed() 恢复当时按下的状态（用于暂停后继续运行）
    """
    global _pressed_keys, _pressed_mouse_buttons

    keys, buttons = dict(_pressed_keys), list(_pressed_mouse_buttons)
    if not keys and not buttons:
        return keys, buttons

    _pressed_keys = {}
    _pressed_mouse_buttons = []
    try:
        for key_code, extended in keys.items():
            base = win32con.KEYEVENTF_EXTENDEDKEY if extended else 0
            win32api.keybd_event(key_code, 0, base | win32con.KEYEVENTF_KEYUP, 0)
        for button in buttons:
            win32api.mouse_event(MOUSEEVENTF_UP[button], 0, 0, 0, 0)
    except Exception as e:
        logger.error('Release pressed key failed: {0}'.format(e))
    logger.debug('Released stuck keys: {0}, mouse buttons: {1}'.format(list(keys), buttons))
    return keys, buttons


def restore_pressed(snapshot):
    """重新按下 release_pressed() 释放掉的按键 / 鼠标按钮（用于暂停后继续运行脚本）"""
    global _pressed_keys, _pressed_mouse_buttons

    if not snapshot:
        return
    keys, buttons = snapshot
    try:
        for key_code, extended in keys.items():
            if key_code in _pressed_keys:
                continue
            base = win32con.KEYEVENTF_EXTENDEDKEY if extended else 0
            win32api.keybd_event(key_code, 0, base, 0)
            _pressed_keys[key_code] = extended
        for button in buttons:
            if button in _pressed_mouse_buttons:
                continue
            win32api.mouse_event(MOUSEEVENTF_DOWN[button], 0, 0, 0, 0)
            _pressed_mouse_buttons.append(button)
    except Exception as e:
        logger.error('Restore pressed key failed: {0}'.format(e))
    logger.debug('Restored pressed keys: {0}, mouse buttons: {1}'.format(list(keys), buttons))


def _hold_key(key_code: int, extended: bool):
    _pressed_keys[key_code] = bool(extended)


def _release_key(key_code: int):
    _pressed_keys.pop(key_code, None)


def _hold_mouse_button(button: str):
    if button not in _pressed_mouse_buttons:
        _pressed_mouse_buttons.append(button)


def _release_mouse_button(button: str):
    if button in _pressed_mouse_buttons:
        _pressed_mouse_buttons.remove(button)


class WindowsEvent(Event):
    def describe(self) -> str:
        return describe_event(self.event_type, self.action_type, self.action, self.delay, SW, SH)

    @staticmethod
    def _to_px(value, screen_len):
        """把脚本里的坐标统一换算成像素 int：
        - int：绝对像素，直接返回
        - float：0~1 相对比例，乘屏幕宽高
        - "0.5638%" 字符串：旧版相对坐标，解析后乘屏幕宽高
        解析不了返回 None
        """
        if value is None or screen_len is None:
            return None
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value * screen_len)
        try:
            return int(float(str(value).strip().rstrip('%')) * screen_len)
        except (TypeError, ValueError):
            return None

    # 改变坐标
    # pos 为包含横纵坐标的元组
    # 值为 int 型：绝对像素坐标，直接保存
    # 值为 float 型：0~1 相对坐标，乘屏幕宽高转像素
    def changepos(self, pos: tuple):
        if self.event_type == 'EM':
            x, y = pos
            self.action[0] = int(x) if isinstance(x, int) else int(x * SW)
            self.action[1] = int(y) if isinstance(y, int) else int(y * SH)

    # 执行操作
    def execute(self, thd=None):
        self.sleep(thd)

        if self.event_type == 'EM':
            # 统一换算成像素坐标：
            # - int：绝对像素（新脚本直接存像素）
            # - float / "0.5638%" 字符串：相对比例（旧脚本），乘屏幕宽高转像素
            x, y = self.action
            x = self._to_px(x, SW)
            y = self._to_px(y, SH)

            if self.action == [-1, -1]:
                # 约定 [-1, -1] 表示鼠标保持原位置不动
                pass
            elif x is not None and y is not None:
                # 挪动鼠标 普通做法
                # ctypes.windll.user32.SetCursorPos(x, y)
                # or
                # win32api.SetCursorPos([x, y])

                # 更好的兼容 win10 屏幕缩放问题
                if numofmonitors > 1:
                    win32api.SetCursorPos([x, y])
                else:
                    nx = int(x * 65535 / SW)
                    ny = int(y * 65535 / SH)
                    win32api.mouse_event(win32con.MOUSEEVENTF_ABSOLUTE | win32con.MOUSEEVENTF_MOVE, nx, ny, 0, 0)

            if self.action_type == 'mouse left down':
                win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
                _hold_mouse_button('left')
            elif self.action_type == 'mouse left up':
                win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
                _release_mouse_button('left')
            elif self.action_type == 'mouse right down':
                win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
                _hold_mouse_button('right')
            elif self.action_type == 'mouse right up':
                win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
                _release_mouse_button('right')
            elif self.action_type == 'mouse middle down':
                win32api.mouse_event(win32con.MOUSEEVENTF_MIDDLEDOWN, 0, 0, 0, 0)
                _hold_mouse_button('middle')
            elif self.action_type == 'mouse middle up':
                win32api.mouse_event(win32con.MOUSEEVENTF_MIDDLEUP, 0, 0, 0, 0)
                _release_mouse_button('middle')
            elif self.action_type == 'mouse wheel up':
                win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, win32con.WHEEL_DELTA, 0)
            elif self.action_type == 'mouse wheel down':
                win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, -win32con.WHEEL_DELTA, 0)
            elif self.action_type == 'mouse move':
                pass
            else:
                logger.warning('Unknown mouse event:%s' % self.action_type)

        elif self.event_type == 'EK':
            key_code, key_name, extended = self.action

            # shift ctrl alt
            # if key_code >= 160 and key_code <= 165:
            #     key_code = int(key_code/2) - 64

            # 不执行热键
            # if key_name in HOT_KEYS:
            #     return

            base = 0
            if extended:
                base = win32con.KEYEVENTF_EXTENDEDKEY

            if self.action_type == 'key down':
                win32api.keybd_event(key_code, 0, base, 0)
                _hold_key(key_code, extended)
            elif self.action_type == 'key up':
                win32api.keybd_event(key_code, 0, base | win32con.KEYEVENTF_KEYUP, 0)
                _release_key(key_code)
            else:
                logger.warning('Unknown keyboard event:', self.action_type)

        elif self.event_type == 'EX':

            if self.action_type == 'input':
                text = self.action
                pyperclip.copy(text)
                # Ctrl+V
                win32api.keybd_event(162, 0, 0, 0)  # ctrl
                win32api.keybd_event(86, 0, 0, 0)  # v
                win32api.keybd_event(86, 0, win32con.KEYEVENTF_KEYUP, 0)
                win32api.keybd_event(162, 0, win32con.KEYEVENTF_KEYUP, 0)
            else:
                logger.warning('Unknown extra event:%s' % self.action_type)
