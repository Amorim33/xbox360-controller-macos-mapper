import usb.core
import usb.util
import json
import time

# Device IDs (Xbox 360 Wired Controller)
VENDOR_ID = 0x045e
PRODUCT_ID = 0x028e

MAPPING_STEPS = [
    "Press A",
    "Press B",
    "Press X",
    "Press Y",
    "Press LB",
    "Press RB",
    "Press Start",
    "Press Back",
    "Press Left Stick Button",
    "Press Right Stick Button",
    "Move Left Stick Up",
    "Move Left Stick Down",
    "Move Left Stick Left",
    "Move Left Stick Right",
    "Move Right Stick Up",
    "Move Right Stick Down",
    "Move Right Stick Left",
    "Move Right Stick Right",
    "Press D-Pad Up",
    "Press D-Pad Down",
    "Press D-Pad Left",
    "Press D-Pad Right",
    "Press LT",
    "Press RT"
]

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

def wait_for_change(dev, endpoint, baseline, mapping):
    """Wait until input changes compared to baseline and not present in mapping"""
    while True:
        data = read_packet(dev, endpoint)
        if data is None:
            continue
        if list(data) != baseline and not any(list(data) == mapping[key] for key in mapping):
            return list(data)

def map():
    dev, endpoint = find_controller()
    print("Controller found. Let's map the keys!")
    mapping = {}

    # Get a baseline (neutral) state
    baseline = [0, 20, 0, 0, 0, 0, 0, 0, 0, 255, 0, 0, 0, 255, 0, 0, 0, 0, 0, 0]

    for action in MAPPING_STEPS:
        print(f"\n👉 {action} ...")
        time.sleep(1)  # Give user time
        packet = wait_for_change(dev, endpoint, baseline, mapping)
        print(f"Captured for {action}: {packet}")
        mapping[action] = packet

    # Save to JSON
    with open("controller_mapping.json", "w") as f:
        json.dump(mapping, f, indent=2)

    print("\n✅ Mapping complete! Saved to controller_mapping.json")

if __name__ == "__main__":
    map()
