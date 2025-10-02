from map import find_controller, read_packet
import time

dev, endpoint = find_controller()

while True:
    data = read_packet(dev, endpoint)
    print(data)
    time.sleep(1)
