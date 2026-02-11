import socket
import vgamepad as vg
import pygame
import time
import collections
import math

# *** UDP BUFFER ***
PC_IP = "0.0.0.0"
PC_PORT = 5005
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((PC_IP, PC_PORT))
sock.setblocking(False)

gamepad = vg.VX360Gamepad()
JOYSTICK_DEADZONE = 0.4
MAX_JOYSTICK = 32767

# ***SMOOTHING ***
smoothed_rx, smoothed_ry = 0.0, 0.0
SMOOTHING = 0.95

# *** PACKET BUFFER ***
imu_buffer = collections.deque(maxlen=10)

# Pygame NON-BLOCKING
pygame.init()
pygame.joystick.init()
usb_gamepad = None
if pygame.joystick.get_count() > 0:
    usb_gamepad = pygame.joystick.Joystick(0)
    usb_gamepad.init()
    print(f"USB: {usb_gamepad.get_name()}")

# Button states
button_states = {i: False for i in range(12)}

print("HYBRID CONTROLLER: USB=LEFT + Pico=RIGHT")

try:
    while True:
        current_time = time.time()
        
        # *** 1. CLEAR ALL UDP PACKETS ***
        while True:
            try:
                data, addr = sock.recvfrom(64)
                line = data.decode('utf-8', errors='ignore').strip()
                if line and line.count(',') == 2:
                    ax, ay, az = map(float, line.split(',')) 
                    imu_buffer.append((ax, ay, current_time))
            except BlockingIOError:
                break
        
        # *** 2. PICO IMU → RIGHT JOYSTICK + PUNCH DETECTION ***
        right_x, right_y = 0, 0

        if imu_buffer:
            ax, ay, timestamp = imu_buffer[-1]
            
            # *** OFFSET FIRST (before deadzone) ***
            ax_offset = 0.8 * (ax) #+ 0.4)
            ay_offset = 0.8 * (ay) #- 0.5)
            
            magnitude = math.sqrt(ax_offset*ax_offset + ay_offset*ay_offset)
            if magnitude > JOYSTICK_DEADZONE:
                # Normalize to unit circle, then scale
                raw_rx = max(-1.0, min(1.0, -2 * ax_offset / magnitude))
                raw_ry = max(-1.0, min(1.0, 2 * ay_offset / magnitude))
            else:
                raw_rx, raw_ry = 0, 0
            
            # *** SMOOTHING ***
            smoothed_rx = SMOOTHING * smoothed_rx + (1 - SMOOTHING) * raw_rx
            smoothed_ry = SMOOTHING * smoothed_ry + (1 - SMOOTHING) * raw_ry
            
            right_x = smoothed_rx
            right_y = smoothed_ry
            
            print(f"RX:{right_x:6.2f} RY:{right_y:6.2f} ax:{ax_offset:6.2f} ay:{ay_offset:6.2f}", end='\r')

                        
        # *** 3. USB GAMEPAD → LEFT STICK + BUTTONS ***
        left_x, left_y = 0, 0
        if usb_gamepad:
            try:
                pygame.event.pump()
                left_x = max(-1.0, min(1.0, usb_gamepad.get_axis(0)))
                left_y = max(-1.0, min(1.0, usb_gamepad.get_axis(1)))
            except:
                pass
        
        # *** 4. FAST BUTTON SCAN ***
        if usb_gamepad:
            buttons = min(usb_gamepad.get_numbuttons(), 8)
            for i in range(buttons):
                try:
                    state = usb_gamepad.get_button(i)
                    if state != button_states[i]:
                        button_states[i] = state
                        if state:
                            if i == 0: gamepad.press_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
                            elif i == 1: gamepad.press_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_B)
                            elif i == 2: gamepad.press_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_X)
                            elif i == 3: gamepad.press_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_Y)
                            elif i == 4: gamepad.press_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_SHOULDER)
                            elif i == 5: gamepad.press_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER)
                        else:
                            if i == 0: gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
                            elif i == 1: gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_B)
                            elif i == 2: gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_X)
                            elif i == 3: gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_Y)
                            elif i == 4: gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_SHOULDER)
                            elif i == 5: gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER)
                except:
                    pass
        
        # *** 5. ULTRA-FAST UPDATE (NO WRAPPING) ***
        gamepad.right_joystick_float(right_x, right_y)
        gamepad.right_joystick(int(right_x * MAX_JOYSTICK), int(right_y * MAX_JOYSTICK))
        gamepad.left_joystick_float(left_x, left_y)
        gamepad.left_joystick(int(left_x * MAX_JOYSTICK), int(left_y * MAX_JOYSTICK))
        
        gamepad.update()
        time.sleep(0.002)

except KeyboardInterrupt:
    gamepad.reset()
    gamepad.update()
    pygame.quit()
    sock.close()
    print("Closed")
