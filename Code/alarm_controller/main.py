# Alarm Controller

from math import sqrt
from time import sleep_ms, ticks_diff, ticks_ms

from micropython_utilities import ESPNowManager
from modulino import ModulinoBuzzer, ModulinoColor, ModulinoMovement, ModulinoPixels


MOVEMENT_THRESHOLD = 0.20
GUARD_ON = "GUARD:ON"
GUARD_OFF = "GUARD:OFF"
HELLO = "GUARD:HELLO"
CONNECTED = "GUARD:CONNECTED"


manager = ESPNowManager()
movement = ModulinoMovement()
pixels = ModulinoPixels()
buzzer = ModulinoBuzzer()

pixels.clear_all()
pixels.show()

RED = ModulinoColor(255, 0, 0)
GREEN = ModulinoColor(0, 255, 0)
OFF = ModulinoColor(0, 0, 0)


def set_status(color):
    pixels.set_color(0, color)
    pixels.show()


def set_game_status(color):
    pixels.set_color(4, color)
    pixels.show()


def blink_search_pixel():
    global search_pixel_on, last_blink

    now = ticks_ms()
    if ticks_diff(now, last_blink) >= 500:
        search_pixel_on = not search_pixel_on
        set_status(RED if search_pixel_on else OFF)
        last_blink = now


guard_enabled = False
alarm_triggered = False
connected = False
search_pixel_on = True
last_blink = ticks_ms()
set_status(RED)


def handle_message(message):
    global connected, guard_enabled, alarm_triggered

    if message == HELLO:
        connected = True
        set_status(GREEN)
        manager.send_broadcast(CONNECTED)
        print("Arduino verbunden - Spiel beginnt")
    elif message == GUARD_ON and connected:
        set_game_status(RED)
        guard_enabled = True
        alarm_triggered = False
        print("Bewegungserkennung aktiviert")
    elif message == GUARD_OFF and connected:
        set_game_status(GREEN)
        guard_enabled = False
        alarm_triggered = False
        pixels.clear_all()
        print("Bewegungserkennung deaktiviert")


def check_for_movement(x_old, y_old, z_old):
    x = movement.acceleration.x
    y = movement.acceleration.y
    z = movement.acceleration.z
    movement_strength = sqrt(
        (x - x_old) ** 2 +
        (y - y_old) ** 2 +
        (z - z_old) ** 2
    )

    print(f"Bewegung: {movement_strength:.2f}")

    if movement_strength > MOVEMENT_THRESHOLD and not alarm_triggered:
        pixels.set_all_rgb(255, 0, 0, 10)
        pixels.set_color(0, GREEN)
        pixels.show()
        buzzer.tone(440, 500, blocking=True)
        print("Alarm ausgelöst!")

    return x, y, z, movement_strength > MOVEMENT_THRESHOLD


mac = manager.start()
print(f"Listening at address: {mac}")
print("Warte auf Guard-Befehle...")
sleep_ms(2000)

while True:
    _, message = manager.get_message(0)
    if message:
        handle_message(message)

    if not connected:
        blink_search_pixel()
        sleep_ms(50)
        continue

    if not guard_enabled:
        sleep_ms(100)
        continue

    x_old = movement.acceleration.x
    y_old = movement.acceleration.y
    z_old = movement.acceleration.z
    monitoring_started = ticks_ms()
    alarm_triggered = False

    while guard_enabled and ticks_diff(ticks_ms(), monitoring_started) < 5000:
        x_old, y_old, z_old, movement_detected = check_for_movement(
            x_old, y_old, z_old
        )
        if movement_detected:
            alarm_triggered = True
        sleep_ms(100)

        _, message = manager.get_message(0)
        if message:
            handle_message(message)
