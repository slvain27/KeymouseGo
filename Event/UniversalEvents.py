import re

# import pyperclip
import pyautogui
from Event.Event import Event
from Event.EventText import describe as describe_event
from loguru import logger

SW, SH = pyautogui.size()

# 记录脚本按下后还没有释放的按键与鼠标按钮
# 脚本被中断时（比如脚本里 Ctrl down 之后按了停止热键）系统会一直认为这些键还按着，
# 需要手动补按才能恢复，这里统一记录下来用于中断时释放
_pressed_keys: set = set()
_pressed_mouse_buttons: list = []


def release_pressed():
    """释放脚本按下但还没有释放的按键 / 鼠标按钮，返回释放前的快照

    快照可以直接传给 restore_pressed() 恢复当时按下的状态（用于暂停后继续运行）
    """
    global _pressed_keys, _pressed_mouse_buttons

    keys, buttons = set(_pressed_keys), list(_pressed_mouse_buttons)
    if not keys and not buttons:
        return keys, buttons

    _pressed_keys = set()
    _pressed_mouse_buttons = []
    try:
        for key_name in keys:
            pyautogui.keyUp(key_name)
        for button in buttons:
            pyautogui.mouseUp(button=button)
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
        for key_name in keys:
            if key_name in _pressed_keys:
                continue
            pyautogui.keyDown(key_name)
            _pressed_keys.add(key_name)
        for button in buttons:
            if button in _pressed_mouse_buttons:
                continue
            pyautogui.mouseDown(button=button)
            _pressed_mouse_buttons.append(button)
    except Exception as e:
        logger.error('Restore pressed key failed: {0}'.format(e))
    logger.debug('Restored pressed keys: {0}, mouse buttons: {1}'.format(list(keys), buttons))


def _hold_key(key_name: str):
    _pressed_keys.add(key_name)


def _release_key(key_name: str):
    _pressed_keys.discard(key_name)


def _hold_mouse_button(button: str):
    if button not in _pressed_mouse_buttons:
        _pressed_mouse_buttons.append(button)


def _release_mouse_button(button: str):
    if button in _pressed_mouse_buttons:
        _pressed_mouse_buttons.remove(button)


class UniversalEvent(Event):
    def describe(self) -> str:
        return describe_event(self.event_type, self.action_type, self.action, self.delay, SW, SH)

    # 改变坐标
    # pos 为包含横纵坐标的元组
    # 值为int型:绝对坐标
    # 值为float型:相对坐标
    def changepos(self, pos: tuple):
        if self.event_type == 'EM':
            x, y = pos
            if isinstance(x, int):
                self.action[0] = x
            else:
                self.action[0] = int(x * SW)
            if isinstance(y, int):
                self.action[1] = y
            else:
                self.action[1] = int(y * SH)

    def execute(self, thd=None):
        self.sleep(thd)

        if self.event_type == 'EM':
            x, y = self.action
            # 兼容旧版的绝对坐标
            if not isinstance(x, int) and not isinstance(y, int):
                x = float(re.match('([0-1].[0-9]+)%', x).group(1))
                y = float(re.match('([0-1].[0-9]+)%', y).group(1))

            if self.action == [-1, -1]:
                # 约定 [-1, -1] 表示鼠标保持原位置不动
                pass
            else:
                if not isinstance(x, int):
                    x = int(x * SW)
                if not isinstance(y, int):
                    y = int(y * SH)
                pyautogui.moveTo(x, y)

            if self.action_type == 'mouse left down':
                pyautogui.mouseDown(button='left')
                _hold_mouse_button('left')
            elif self.action_type == 'mouse left up':
                pyautogui.mouseUp(button='left')
                _release_mouse_button('left')
            elif self.action_type == 'mouse right down':
                pyautogui.mouseDown(button='right')
                _hold_mouse_button('right')
            elif self.action_type == 'mouse right up':
                pyautogui.mouseUp(button='right')
                _release_mouse_button('right')
            elif self.action_type == 'mouse middle down':
                pyautogui.mouseDown(button='middle')
                _hold_mouse_button('middle')
            elif self.action_type == 'mouse middle up':
                pyautogui.mouseUp(button='middle')
                _release_mouse_button('middle')
            elif self.action_type == 'mouse wheel up':
                pyautogui.scroll(1)
            elif self.action_type == 'mouse wheel down':
                pyautogui.scroll(-1)
            elif self.action_type == 'mouse move':
                pass
            else:
                logger.warning('Unknown mouse event:%s' % self.action_type)

        elif self.event_type == 'EK':
            key_code, key_name, extended = self.action

            if self.action_type == 'key down':
                pyautogui.keyDown(key_name)
                _hold_key(key_name)
            elif self.action_type == 'key up':
                pyautogui.keyUp(key_name)
                _release_key(key_name)
            else:
                logger.warning('Unknown keyboard event:', self.action_type)

        elif self.event_type == 'EX':
            if self.action_type == 'input':
                text = self.action
                # pyperclip.copy(text)

                pyautogui.write(text)
                # Ctrl+V
                # keyboardctl.press('ctrl')
                # keyboardctl.press('v')
                # keyboardctl.release('v')
                # keyboardctl.release('ctrl')
            else:
                logger.warning('Unknown extra event:%s' % self.action_type)

