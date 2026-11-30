# Alarm Controller

from math import sqrt
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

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
RELIABLE = "GUARD:MSG:"
ACK_TIMEOUT_MS = 120
MAX_ATTEMPTS = 5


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

tx_sequence = 0
received_message_ids = []
pending_messages = []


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


def next_message_id():
    global tx_sequence

    tx_sequence += 1
    return format_mac(mac) + "-" + str(tx_sequence)


def send_ack(message_id):
    manager.send_broadcast(ACK + message_id + ":" + format_mac(mac))


def defer_message(message):
    if isinstance(message, (bytes, bytearray)):
        message = message.decode()

    if message.startswith(RELIABLE):
        parts = message[len(RELIABLE):].split(":", 1)
        if len(parts) != 2:
            return
        message_id, message = parts
        send_ack(message_id)
        if message_id in received_message_ids:
            return
        received_message_ids.append(message_id)
        if len(received_message_ids) > 16:
            received_message_ids.pop(0)

    pending_messages.append(message)


def send_reliable(message):
    if not guard_mac:
        print("Guard-Controller ist nicht bekannt; Nachricht nicht gesendet:", message)
        return False

    message_id = next_message_id()
    packet = RELIABLE + message_id + ":" + message

    for _ in range(MAX_ATTEMPTS):
        manager.send_broadcast(packet)
        deadline = ticks_add(ticks_ms(), ACK_TIMEOUT_MS)
        while ticks_diff(deadline, ticks_ms()) > 0:
            _, incoming = manager.get_message(0)
            if isinstance(incoming, (bytes, bytearray)):
                incoming = incoming.decode()

            if incoming and incoming.startswith(ACK):
                acknowledgement = incoming[len(ACK):].split(":", 1)
                if (
                    len(acknowledgement) == 2
                    and acknowledgement[0] == message_id
                    and acknowledgement[1] == guard_mac
                ):
                    return True
            elif incoming:
                defer_message(incoming)

            sleep_ms(10)

    print("Keine Bestaetigung fuer Nachricht:", message)
    return False


def receive_message():
    if pending_messages:
        return pending_messages.pop(0)
    _, message = manager.get_message(0)
    return message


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
guard_mac = None
search_pixel_on = True
last_blink = ticks_ms()
set_status(RED)


def handle_message(message):
    global connected, guard_enabled, alarm_triggered, eliminated, guard_mac

    if isinstance(message, (bytes, bytearray)):
        message = message.decode()

    if message.startswith(ACK):
        return

    if message.startswith(RELIABLE):
        parts = message[len(RELIABLE):].split(":", 1)
        if len(parts) != 2:
            return
        message_id, message = parts
        send_ack(message_id)
        if message_id in received_message_ids:
            return
        received_message_ids.append(message_id)
        if len(received_message_ids) > 16:
            received_message_ids.pop(0)

    if message == HELLO or message.startswith(HELLO + ":"):
        guard_mac = message[len(HELLO):].lstrip(":") or guard_mac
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
        print("Spiel wurde neugestartet")
    elif message == GUARD_ON and connected and not eliminated:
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
    elif message == START:
        print("Spiel gestartet")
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
    message = receive_message()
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

        message = receive_message()
        if isinstance(message, (bytes, bytearray)):
            message = message.decode()
        if message:
            handle_message(message)
