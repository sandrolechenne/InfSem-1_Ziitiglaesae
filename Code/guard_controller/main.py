# Guard Controller

from random import randint
from time import sleep_ms, ticks_diff, ticks_ms

from machine import PWM, Pin
from servo import Servo
from micropython_utilities import ESPNowManager
from modulino import ModulinoColor, ModulinoPixels


SERVO_PIN = "A1"
GUARD_OFF = "GUARD:OFF"
GUARD_ON = "GUARD:ON"
HELLO = "GUARD:HELLO"
CONNECTED = "GUARD:CONNECTED"


manager = ESPNowManager()
manager.start()
pixels = ModulinoPixels()

pixels.clear_all()
pixels.show()

pwm = PWM(Pin(SERVO_PIN), freq=50)
servo = Servo(pwm, 1600, 8250)

def set_status(color):
    pixels.set_color(0, color)
    pixels.show()


RED = ModulinoColor(255, 0, 0)
GREEN = ModulinoColor(0, 255, 0)
OFF = ModulinoColor(0, 0, 0)


watch_movements = False
connected = False
servo.goto(0)
set_status(RED)
print("Suche zweites Arduino...")


last_hello = ticks_ms()
last_blink = ticks_ms()
search_pixel_on = True
while not connected:
    now = ticks_ms()
    if ticks_diff(now, last_hello) >= 500:
        manager.send_broadcast(HELLO)
        last_hello = now

    if ticks_diff(now, last_blink) >= 500:
        search_pixel_on = not search_pixel_on
        set_status(RED if search_pixel_on else OFF)
        last_blink = now

    _, message = manager.get_message(0)
    if message == CONNECTED:
        connected = True
        set_status(GREEN)
        manager.send_broadcast(GUARD_OFF)
        print("Arduino verbunden - Spiel beginnt")
    sleep_ms(50)


def toggle_guard():
    global watch_movements

    servo.goto(512)
    sleep_ms(2000)
    watch_movements = not watch_movements

    if watch_movements:
        servo.goto(1024)
        manager.send_broadcast(GUARD_ON)
        print("Bewegungserkennung aktiviert")
    else:
        servo.goto(0)
        manager.send_broadcast(GUARD_OFF)
        print("Bewegungserkennung deaktiviert")


while True:
    delay_seconds = randint(5, 15)
    print(f"Warte {delay_seconds} Sekunden...")
    sleep_ms(delay_seconds * 1000 - 2000)
    toggle_guard()
    sleep_ms(5000)
    toggle_guard()
