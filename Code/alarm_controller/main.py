# Alarm Controller

from math import sqrt
from time import sleep_ms, ticks_diff, ticks_ms

from micropython_utilities import ESPNowManager
from modulino import ModulinoBuzzer, ModulinoColor, ModulinoMovement, ModulinoPixels


MOVEMENT_THRESHOLD = 0.20
GUARD_ON = "GUARD:ON"
GUARD_OFF = "GUARD:OFF"
HELLO = "GUARD:HELLO"
CONNECTED = "GUARD:CONNECTED:"
TRIGGERED = "GUARD:TRIGGERED:"
START = "GUARD:START"
WINNER = "GUARD:WINNER:"
RESTART = "GUARD:RESTART"
ACK = "GUARD:ACK:"


manager = ESPNowManager()
movement = ModulinoMovement()
pixels = ModulinoPixels()
buzzer = ModulinoBuzzer()

pixels.clear_all()
pixels.show()

RED = ModulinoColor(255, 0, 0)
GREEN = ModulinoColor(0, 255, 0)
YELLOW = ModulinoColor(255, 255, 0)
OFF = ModulinoColor(0, 0, 0)


def set_status(color):
    pixels.set_color(0, color)
    pixels.show()


def set_game_status(color):
    pixels.set_color(4, color)
    pixels.show()


def format_mac(address):
    if isinstance(address, (bytes, bytearray)):
        return address.hex()

    text = str(address)
    for separator in (" ", ":", "-"):
        text = text.replace(separator, "")
    return text.lower()


def send_reliable(message, repeats=3, delay_ms=30):
    for _ in range(repeats):
        manager.send_broadcast(message)
        sleep_ms(delay_ms)


def send_ack(command):
    send_reliable(ACK + format_mac(mac) + ":" + command)


def blink_search_pixel():
    global search_pixel_on, last_blink

    now = ticks_ms()
    if ticks_diff(now, last_blink) >= 500:
        search_pixel_on = not search_pixel_on
        set_status(RED if search_pixel_on else OFF)
        last_blink = now


guard_enabled = False
alarm_triggered = False
eliminated = False
connected = False
search_pixel_on = True
last_blink = ticks_ms()
set_status(RED)


def handle_message(message):
    global connected, guard_enabled, alarm_triggered, eliminated

    if isinstance(message, (bytes, bytearray)):
        message = message.decode()

    if message == HELLO:
        connected = True
        set_status(GREEN)
        manager.send_broadcast(CONNECTED + format_mac(mac))
        print("Mit Guard-Controller verbunden")
    elif message == RESTART:
        guard_enabled = False
        alarm_triggered = False
        eliminated = False
        connected = False
        search_pixel_on = True
        last_blink = ticks_ms()
        pixels.clear_all()
        set_status(RED)
        send_ack("RESTART")
        print("Spiel wurde neugestartet")
    elif message == GUARD_ON and connected and not eliminated:
        set_game_status(RED)
        guard_enabled = True
        alarm_triggered = False
        send_ack("GUARD_ON")
        print("Bewegungserkennung aktiviert")
    elif message == GUARD_OFF and connected:
        set_game_status(GREEN)
        guard_enabled = False
        alarm_triggered = False
        pixels.clear_all()
        send_ack("GUARD_OFF")
        print("Bewegungserkennung deaktiviert")
    elif message.startswith(WINNER):
        winner_mac = message[len(WINNER):]
        if winner_mac == format_mac(mac):
            guard_enabled = False
            eliminated = False
            pixels.set_all_rgb(255, 255, 0, 10)
            pixels.show()
            buzzer.tone(523, 180, blocking=True)
            buzzer.tone(659, 180, blocking=True)
            buzzer.tone(784, 350, blocking=True)
            send_ack("WINNER")
            print("Gewonnen!")


def check_for_movement(x_old, y_old, z_old):
    global alarm_triggered, eliminated, guard_enabled

    x = movement.acceleration.x
    y = movement.acceleration.y
    z = movement.acceleration.z
    movement_strength = sqrt(
        (x - x_old) ** 2 +
        (y - y_old) ** 2 +
        (z - z_old) ** 2
    )

    print(f"Bewegung: {movement_strength:.2f}")

    if movement_strength > MOVEMENT_THRESHOLD and not alarm_triggered and not eliminated:
        eliminated = True
        alarm_triggered = True
        guard_enabled = False
        pixels.set_all_rgb(255, 0, 0, 10)
        pixels.set_color(0, RED)
        pixels.show()
        buzzer.tone(440, 500, blocking=True)
        print("Alarm ausgelöst!")
        send_reliable(TRIGGERED + format_mac(mac))

    return x, y, z, movement_strength > MOVEMENT_THRESHOLD


mac = manager.start()
print(f"Listening at address: {mac}")
print("Warte auf Guard-Befehle...")
sleep_ms(2000)

while True:
    _, message = manager.get_message(0)
    if isinstance(message, (bytes, bytearray)):
        message = message.decode()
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
        if isinstance(message, (bytes, bytearray)):
            message = message.decode()
        if message:
            handle_message(message)
