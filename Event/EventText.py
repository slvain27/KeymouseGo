"""把脚本事件翻译成方便人阅读的描述

脚本里现在直接保存屏幕像素坐标（int），人看着直观、编辑也方便。
这里把各种坐标格式（像素 int / 旧版相对比例 float / "0.489%" 字符串）统一换算成像素显示。
"""

MOUSE_ACTIONS = {
    'mouse move': '鼠标移动',
    'mouse left down': '鼠标左键按下',
    'mouse left up': '鼠标左键松开',
    'mouse right down': '鼠标右键按下',
    'mouse right up': '鼠标右键松开',
    'mouse middle down': '鼠标中键按下',
    'mouse middle up': '鼠标中键松开',
    'mouse wheel up': '鼠标滚轮上滚',
    'mouse wheel down': '鼠标滚轮下滚',
}

KEY_NAMES = {
    'lcontrol': '左Ctrl', 'rcontrol': '右Ctrl',
    'lshift': '左Shift', 'rshift': '右Shift',
    'lmenu': '左Alt', 'rmenu': '右Alt',
    'lwin': '左Win', 'rwin': '右Win',
    'space': '空格', 'return': '回车', 'escape': 'Esc', 'back': '退格',
    'tab': 'Tab', 'delete': 'Delete', 'insert': 'Insert',
    'home': 'Home', 'end': 'End', 'prior': 'PageUp', 'next': 'PageDown',
    'up': '↑', 'down': '↓', 'left': '←', 'right': '→',
    'capital': 'CapsLock', 'apps': '菜单键', 'snapshot': 'PrintScreen',
    'add': '小键盘+', 'subtract': '小键盘-', 'multiply': '小键盘*',
    'divide': '小键盘/', 'decimal': '小键盘.',
    'numpad0': '小键盘0', 'numpad1': '小键盘1', 'numpad2': '小键盘2',
    'numpad3': '小键盘3', 'numpad4': '小键盘4', 'numpad5': '小键盘5',
    'numpad6': '小键盘6', 'numpad7': '小键盘7', 'numpad8': '小键盘8',
    'numpad9': '小键盘9',
}

MAX_TEXT_LENGTH = 30


def _format_delay(delay) -> str:
    try:
        delay = int(delay)
    except (TypeError, ValueError):
        return '延迟 ?'
    if delay >= 1000:
        return '延迟 {0:g}s'.format(delay / 1000)
    return '延迟 {0}ms'.format(delay)


def _to_px(value, screen_len):
    """把脚本里的坐标统一换算成像素：
    - int：绝对像素，直接返回
    - float：0~1 相对比例，乘屏幕宽高
    - "0.489%" 字符串：旧版相对坐标（0~1 小数 + % 后缀），解析后乘屏幕宽高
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


def _format_pos(action, screen_w, screen_h) -> str:
    if not isinstance(action, (list, tuple)) or len(action) < 2:
        return ''
    x, y = action[0], action[1]
    # [-1, -1] 约定为鼠标保持原位置不动
    if x == -1 and y == -1:
        return ''
    px, py = _to_px(x, screen_w), _to_px(y, screen_h)
    if px is None or py is None:
        return '位置 ({0}, {1})'.format(x, y)
    # 脚本里直接存像素坐标，这里直接显示像素即可
    return '({0}, {1})'.format(px, py)


def _is_stay_still(action) -> bool:
    """[-1, -1] 约定为鼠标保持原位置不动"""
    return isinstance(action, (list, tuple)) and len(action) >= 2 \
        and action[0] == -1 and action[1] == -1


def _friendly_key_name(key_name) -> str:
    name = str(key_name or '')
    if name.lower() in KEY_NAMES:
        return KEY_NAMES[name.lower()]
    if len(name) == 1:
        return name.upper()
    return name or '?'


def _describe_mouse(action_type, action, delay, screen_w, screen_h) -> str:
    parts = [MOUSE_ACTIONS.get(action_type, action_type)]
    if _is_stay_still(action):
        parts.append('（不移动，只在当前位置操作）')
    else:
        pos = _format_pos(action, screen_w, screen_h)
        if pos:
            parts.append(pos)
    parts.append(_format_delay(delay))
    return '  '.join(parts)


def _describe_keyboard(action_type, action, delay) -> str:
    action_name = '键盘按下' if action_type == 'key down' else '键盘松开'
    key_name = None
    if isinstance(action, (list, tuple)) and len(action) >= 2:
        key_name = action[1]
    return '{0} {1}  {2}'.format(action_name, _friendly_key_name(key_name), _format_delay(delay))


def _describe_extra(action_type, action, delay) -> str:
    if action_type == 'input':
        text = str(action)
        if len(text) > MAX_TEXT_LENGTH:
            text = '{0}…（共 {1} 字）'.format(text[:MAX_TEXT_LENGTH], len(text))
        return '输入文本「{0}」  {1}'.format(text, _format_delay(delay))
    return '{0} {1}  {2}'.format(action_type, action, _format_delay(delay))


def describe(event_type, action_type, action, delay, screen_w=None, screen_h=None) -> str:
    """返回一行给人看的事件描述"""
    if event_type == 'EM':
        return _describe_mouse(action_type, action, delay, screen_w, screen_h)
    if event_type == 'EK':
        return _describe_keyboard(action_type, action, delay)
    if event_type == 'EX':
        return _describe_extra(action_type, action, delay)
    return '{0} {1} {2}  {3}'.format(event_type, action_type, action, _format_delay(delay))
