import network
import socket
from machine import Pin, I2C
from time import sleep, ticks_ms, ticks_diff
from mpu6050 import MPU6050

# ---------- Wi-Fi CONFIG ----------
SSID = "Padda"
PASSWORD = "captaiN12"
PC_IP = "10.91.206.123"    # Your PC IP
PC_PORT = 5005

# ---------- CONNECT TO WIFI ----------
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

while not wlan.isconnected():
    sleep(0.2)

print("Connected! Pico IP:", wlan.ifconfig()[0])

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# ---------- IMU SETUP ----------
i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=400000)
mpu = MPU6050(i2c)

prev_ax = 0
prev_time = ticks_ms()

while True:
    ax, ay, az = mpu.accel()
    # *** SEND IMU DATA (for right joystick) ***
    msg = "{:.2f},{:.2f},{:.2f}".format(ax, ay, az)
    print(msg)
    sock.sendto(msg.encode(), (PC_IP, PC_PORT))
    
    sleep(0.005)  # 200Hz - matches PC speed perfectly

