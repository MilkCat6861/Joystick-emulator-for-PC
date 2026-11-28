import time
import ctypes
import threading
import vgamepad as vg
from pynput import keyboard, mouse

user32 = ctypes.windll.user32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    user32.SetProcessDPIAware()

gamepad = vg.VX360Gamepad()

SENSITIVITY = 0.035
DECAY = 0.72
lock_mouse = False
running = True

mouse_dx = 0.0
mouse_dy = 0.0
lock = threading.Lock()

CENTER_X = user32.GetSystemMetrics(0) // 2
CENTER_Y = user32.GetSystemMetrics(1) // 2

class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

def get_cursor_pos():
    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y

def set_cursor_pos(x, y):
    user32.SetCursorPos(x, y)

def set_cursor_lock(enable):
    if enable:
        set_cursor_pos(CENTER_X, CENTER_Y)
        # Ограничиваем зону движения курсора квадратом 3x3 пикселя в центре экрана
        rect = RECT(CENTER_X - 1, CENTER_Y - 1, CENTER_X + 2, CENTER_Y + 2)
        user32.ClipCursor(ctypes.byref(rect))
    else:
        user32.ClipCursor(None)

move_keys = {'w': False, 'a': False, 's': False, 'd': False}

CHAR_BUTTONS = {
    'e': vg.XUSB_BUTTON.XUSB_GAMEPAD_X,
    'r': vg.XUSB_BUTTON.XUSB_GAMEPAD_X,
    'f': vg.XUSB_BUTTON.XUSB_GAMEPAD_Y,
    'c': vg.XUSB_BUTTON.XUSB_GAMEPAD_B,
    'q': vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_SHOULDER,
    'v': vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER,
    '1': vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP,
    '2': vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN,
    '3': vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_LEFT,
    '4': vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_RIGHT,
}

SPECIAL_BUTTONS = {
    keyboard.Key.space: vg.XUSB_BUTTON.XUSB_GAMEPAD_A,
    keyboard.Key.ctrl_l: vg.XUSB_BUTTON.XUSB_GAMEPAD_B,
    keyboard.Key.shift_l: vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_THUMB,
    keyboard.Key.tab: vg.XUSB_BUTTON.XUSB_GAMEPAD_BACK,
    keyboard.Key.enter: vg.XUSB_BUTTON.XUSB_GAMEPAD_START,
    keyboard.Key.up: vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP,
    keyboard.Key.down: vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN,
    keyboard.Key.left: vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_LEFT,
    keyboard.Key.right: vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_RIGHT,
}

def on_press(key):
    global running, lock_mouse, SENSITIVITY

    if key == keyboard.Key.esc:
        lock_mouse = False
        set_cursor_lock(False)
        running = False
        return False

    if key == keyboard.Key.f1:
        lock_mouse = not lock_mouse
        set_cursor_lock(lock_mouse)
        print(f"[РЕЖИМ КАМЕРЫ (F1)]: {'ВКЛЮЧЕН (курсор заперт в центре)' if lock_mouse else 'ВЫКЛЮЧЕН (свободный курсор)'}")
        return

    if key == keyboard.Key.f2:
        SENSITIVITY = max(0.005, round(SENSITIVITY - 0.005, 3))
        print(f"[ЧУВСТВИТЕЛЬНОСТЬ]: {SENSITIVITY}")
        return
    if key == keyboard.Key.f3:
        SENSITIVITY = min(0.15, round(SENSITIVITY + 0.005, 3))
        print(f"[ЧУВСТВИТЕЛЬНОСТЬ]: {SENSITIVITY}")
        return

    if key in SPECIAL_BUTTONS:
        gamepad.press_button(button=SPECIAL_BUTTONS[key])
        return

    try:
        k = key.char.lower()
        if k in move_keys:
            move_keys[k] = True
        elif k in CHAR_BUTTONS:
            gamepad.press_button(button=CHAR_BUTTONS[k])
    except AttributeError:
        pass

def on_release(key):
    if key in SPECIAL_BUTTONS:
        gamepad.release_button(button=SPECIAL_BUTTONS[key])
        return

    try:
        k = key.char.lower()
        if k in move_keys:
            move_keys[k] = False
        elif k in CHAR_BUTTONS:
            gamepad.release_button(button=CHAR_BUTTONS[k])
    except AttributeError:
        pass

last_x, last_y = get_cursor_pos()

def on_move(x, y):
    global last_x, last_y, mouse_dx, mouse_dy
    if not lock_mouse:
        with lock:
            mouse_dx += (x - last_x) * SENSITIVITY
            mouse_dy += (last_y - y) * SENSITIVITY
        last_x, last_y = x, y

def on_click(x, y, button, pressed):
    if button == mouse.Button.left:
        gamepad.right_trigger_float(value_float=1.0 if pressed else 0.0)
    elif button == mouse.Button.right:
        gamepad.left_trigger_float(value_float=1.0 if pressed else 0.0)
    elif button == mouse.Button.middle:
        if pressed:
            gamepad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_THUMB)
        else:
            gamepad.release_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_THUMB)

k_listener = keyboard.Listener(on_press=on_press, on_release=on_release)
m_listener = mouse.Listener(on_move=on_move, on_click=on_click)
k_listener.start()
m_listener.start()

print("=== ВИРТУАЛЬНЫЙ ГЕЙМПАД XBOX 360 ЗАПУЩЕН ===")
print("F1  - Вкл/Выкл захват мыши (для вращения камеры в играх)")
print("F2 / F3 - Уменьшить / Увеличить чувствительность мыши")
print("ESC - Выход из программы")

try:
    while running:
        if lock_mouse:
            # Постоянно поддерживаем системный замок курсора, чтобы окна не сбрасывали его
            rect = RECT(CENTER_X - 1, CENTER_Y - 1, CENTER_X + 2, CENTER_Y + 2)
            user32.ClipCursor(ctypes.byref(rect))
            cur_x, cur_y = get_cursor_pos()
            dx = cur_x - CENTER_X
            dy = CENTER_Y - cur_y
            if dx != 0 or dy != 0:
                with lock:
                    mouse_dx += dx * SENSITIVITY * 4.0
                    mouse_dy += dy * SENSITIVITY * 4.0
                set_cursor_pos(CENTER_X, CENTER_Y)
                last_x, last_y = CENTER_X, CENTER_Y

        lx = float(move_keys['d']) - float(move_keys['a'])
        ly = float(move_keys['w']) - float(move_keys['s'])
        gamepad.left_joystick_float(x_value_float=lx, y_value_float=ly)

        with lock:
            rx = max(-1.0, min(1.0, mouse_dx))
            ry = max(-1.0, min(1.0, mouse_dy))
            mouse_dx *= DECAY
            mouse_dy *= DECAY

        gamepad.right_joystick_float(x_value_float=rx, y_value_float=ry)
        gamepad.update()
        time.sleep(0.004)
finally:
    user32.ClipCursor(None)
    m_listener.stop()
    print("Работа завершена.")
