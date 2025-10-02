import time
from pynput.keyboard import Controller, Key
import usb.core
import usb.util

# Device IDs (Xbox 360 Wired Controller)
VENDOR_ID = 0x045e
PRODUCT_ID = 0x028e

def find_controller():
    dev = usb.core.find(idVendor=VENDOR_ID, idProduct=PRODUCT_ID)
    if dev is None:
        raise ValueError("Controller not found")
    try:
        if dev.is_kernel_driver_active(0):
            dev.detach_kernel_driver(0)
    except Exception:
        pass
    dev.set_configuration()
    cfg = dev.get_active_configuration()
    intf = cfg[(0, 0)]
    endpoint = None
    for ep in intf:
        if usb.util.endpoint_direction(ep.bEndpointAddress) == usb.util.ENDPOINT_IN:
            endpoint = ep
            break
    if endpoint is None:
        raise ValueError("No IN endpoint found")
    return dev, endpoint

def read_packet(dev, endpoint):
    try:
        return dev.read(endpoint.bEndpointAddress, endpoint.wMaxPacketSize, timeout=2000)
    except usb.core.USBError as e:
        if e.errno == 110:  # timeout
            return None
        raise

# Keyboard controller
keyboard = Controller()

# Map controller inputs to keyboard keys
keymap = {
    # Buttons
    "A": 'k',
    "B": 'l',
    "X": 'j',
    "Y": 'i',
    "LB": 'q',
    "RB": 'e',
    "Start": Key.enter,
    "Back": Key.backspace,
    "Left Stick Button": '2',
    "Right Stick Button": '4',
    # D-Pad
    "D-Pad Up": Key.up,
    "D-Pad Down": Key.down,
    "D-Pad Left": Key.left,
    "D-Pad Right": Key.right,
    # Left Stick
    "Left Stick Up": 'w',
    "Left Stick Down": 's',
    "Left Stick Left": 'a',
    "Left Stick Right": 'd',
    # Right Stick
    "Right Stick Up": 't',
    "Right Stick Down": 'g',
    "Right Stick Left": 'f',
    "Right Stick Right": 'h',
    # Triggers
    "LT": '1',
    "RT": '3',
}

def parse_controller_state(data):
    """Parse raw controller packet into individual button/axis states."""
    if len(data) < 20:
        return {}

    state = {}

    # Byte 2: D-Pad (bit flags)
    dpad = data[2]
    state["D-Pad Up"] = bool(dpad & 0x01)
    state["D-Pad Down"] = bool(dpad & 0x02)
    state["D-Pad Left"] = bool(dpad & 0x04)
    state["D-Pad Right"] = bool(dpad & 0x08)
    state["Start"] = bool(dpad & 0x10)
    state["Back"] = bool(dpad & 0x20)
    state["Left Stick Button"] = bool(dpad & 0x40)
    state["Right Stick Button"] = bool(dpad & 0x80)

    # Byte 3: Face buttons (bit flags)
    buttons = data[3]
    state["A"] = bool(buttons & 0x10)
    state["B"] = bool(buttons & 0x20)
    state["X"] = bool(buttons & 0x40)
    state["Y"] = bool(buttons & 0x80)
    state["LB"] = bool(buttons & 0x01)
    state["RB"] = bool(buttons & 0x02)

    # Byte 4: Triggers (threshold-based)
    trigger_value = data[4]
    state["LT"] = (trigger_value >= 5 and trigger_value < 20)
    state["RT"] = (trigger_value >= 20)

    # Byte 7: Left Stick X-axis (neutral = 255 or 0, left = 128, right = 127)
    left_x = data[7]
    state["Left Stick Left"] = (left_x == 128)
    state["Left Stick Right"] = (left_x == 127)

    # Byte 8: Left Stick Y-axis (neutral = 255, up = 127, down = 128)
    left_y = data[8]
    state["Left Stick Up"] = (left_y == 127)
    state["Left Stick Down"] = (left_y == 128)

    # Byte 11: Right Stick X-axis (neutral = 0 or 255, left = 128, right = 127)
    right_x = data[11]
    state["Right Stick Left"] = (right_x == 128)
    state["Right Stick Right"] = (right_x == 127)

    # Byte 13: Right Stick Y-axis (neutral = 255, up = 127, down = 128)
    right_y = data[13]
    state["Right Stick Up"] = (right_y == 127)
    state["Right Stick Down"] = (right_y == 128)

    return state

def main():
    dev, endpoint = find_controller()
    print("Controller ready. Listening for input...")

    # Track which keys are currently pressed
    pressed_keys = set()

    while True:
        data = read_packet(dev, endpoint)
        if data is None:
            continue

        # Parse current controller state
        current_state = parse_controller_state(data)

        # Determine which keys should be pressed based on current state
        should_press = set()
        for action, is_active in current_state.items():
            if is_active and action in keymap:
                should_press.add(action)

        # Release keys that are no longer active
        for action in pressed_keys - should_press:
            key = keymap[action]
            keyboard.release(key)
            print(f"Released: {action} ({key})")

        # Press new keys
        for action in should_press - pressed_keys:
            key = keymap[action]
            keyboard.press(key)
            print(f"Pressed: {action} ({key})")

        # Update pressed keys tracking
        pressed_keys = should_press

        time.sleep(0.01)  # Small delay to avoid overwhelming the system

if __name__ == "__main__":
    main()
