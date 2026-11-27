import time
import ctypes
import threading
import vgamepad as vg
from pynput import keyboard, mouse

gamepad = vg.VX360Gamepad()

# Настройки управления
SENSITIVITY = 0.035      # Базовая чувствительность мыши
DECAY = 0.72             # Скорость возврата правого стика в центр
lock_mouse = False       # Режим захвата мыши в центре экрана (вкл/выкл на F1)
running = True

mouse_dx = 0.0
mouse_dy = 0.0
lock = threading.Lock()
mouse_ctrl = mouse.Controller()

# Получаем центр экрана
user32 = ctypes.windll.user32
CENTER_X = user32.GetSystemMetrics(0) // 2
CENTER_Y = user32.GetSystemMetrics(1) // 2

# Клавиши движения (левый стик)
move_keys = {'w': False, 'a': False, 's': False, 'd': False}

# Соответствие буквенных и цифровых клавиш кнопкам Xbox 360
CHAR_BUTTONS = {
    'e': vg.XUSB_BUTTON.XUSB_GAMEPAD_X,              # X (действие / перезарядка)
    'r': vg.XUSB_BUTTON.XUSB_GAMEPAD_X,              # X (дубль на R)
    'f': vg.XUSB_BUTTON.XUSB_GAMEPAD_Y,              # Y (смена оружия / взаимодействие)
    'c': vg.XUSB_BUTTON.XUSB_GAMEPAD_B,              # B (присесть / уклонение)
    'q': vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_SHOULDER,  # LB (левый бампер)
    'v': vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER, # RB (правый бампер)
    '1': vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP,        # Крестовина Вверх
    '2': vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN,      # Крестовина Вниз
    '3': vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_LEFT,      # Крестовина Влево
    '4': vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_RIGHT,     # Крестовина Вправо
}

# Соответствие специальных клавиш кнопкам Xbox 360
SPECIAL_BUTTONS = {
    keyboard.Key.space: vg.XUSB_BUTTON.XUSB_GAMEPAD_A,             # A (прыжок / принять)
    keyboard.Key.ctrl_l: vg.XUSB_BUTTON.XUSB_GAMEPAD_B,            # B (назад / присесть)
    keyboard.Key.shift_l: vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_THUMB,  # L3 (бег / нажатие левого стика)
    keyboard.Key.tab: vg.XUSB_BUTTON.XUSB_GAMEPAD_BACK,            # Back / View (карта / инвентарь)
    keyboard.Key.enter: vg.XUSB_BUTTON.XUSB_GAMEPAD_START,         # Start / Menu (пауза)
    keyboard.Key.up: vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP,          # Стрелки = крестовина
    keyboard.Key.down: vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN,
    keyboard.Key.left: vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_LEFT,
    keyboard.Key.right: vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_RIGHT,
}

def on_press(key):
    global running, lock_mouse, SENSITIVITY

    if key == keyboard.Key.esc:
        running = False
        return False

    # F1 — включить/выключить фиксацию курсора в центре экрана для вращения камеры
    if key == keyboard.Key.f1:
        lock_mouse = not lock_mouse
        if lock_mouse:
            mouse_ctrl.position = (CENTER_X, CENTER_Y)
        print(f"[РЕЖИМ КАМЕРЫ (F1)]: {'ВКЛЮЧЕН (мышь в центре)' if lock_mouse else 'ВЫКЛЮЧЕН (свободный курсор)'}")
        return

    # F2 / F3 — уменьшить или увеличить чувствительность мыши на лету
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

last_x, last_y = None, None
ignore_warp = False

def on_move(x, y):
    global last_x, last_y, mouse_dx, mouse_dy, ignore_warp

    if lock_mouse:
        if ignore_warp:
            ignore_warp = False
            return
        dx = x - CENTER_X
        dy = CENTER_Y - y
        if dx != 0 or dy != 0:
            with lock:
                mouse_dx += dx * SENSITIVITY
                mouse_dy += dy * SENSITIVITY
            ignore_warp = True
            mouse_ctrl.position = (CENTER_X, CENTER_Y)
    else:
        if last_x is not None and last_y is not None:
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
            gamepad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_THUMB) # R3 (нажатие правого стика)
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

while running:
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
    time.sleep(0.008)

m_listener.stop()
print("Работа завершена.")
