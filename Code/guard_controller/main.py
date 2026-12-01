# Guard Controller

from random import randint
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

from machine import PWM, Pin
from servo import Servo
from micropython_utilities import ESPNowManager
from modulino import ModulinoButtons, ModulinoColor, ModulinoPixels


SERVO_PIN = "A1"
GUARD_OFF = "GUARD:OFF"
GUARD_ON = "GUARD:ON"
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
PIXEL_COUNT = 8


manager = ESPNowManager()
mac = manager.start()
pixels = ModulinoPixels()
buttons = ModulinoButtons()

pixels.clear_all()
pixels.show()

pwm = PWM(Pin(SERVO_PIN), freq=50)
servo = Servo(pwm, 1600, 8250)


def set_status(color):
    pixels.set_color(0, color)
    pixels.show()


tx_sequence = 0
active_message_id = None
acknowledged_macs = set()
received_message_ids = []
pending_messages = []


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


def handle_ack(message):
    if not message or not message.startswith(ACK):
        return

    parts = message[len(ACK):].split(":", 1)
    if len(parts) != 2:
        return

    message_id, controller_mac = parts
    if message_id == active_message_id and controller_mac not in acknowledged_macs:
        acknowledged_macs.add(controller_mac)
        print("Nachricht bestaetigt von", controller_mac)


def send_reliable(message, expected_macs):
    global active_message_id, acknowledged_macs

    expected_macs = {format_mac(address) for address in expected_macs}
    if not expected_macs:
        print("Keine Empfaenger fuer Nachricht:", message)
        return False

    message_id = next_message_id()
    packet = RELIABLE + message_id + ":" + message
    active_message_id = message_id
    acknowledged_macs = set()

    for _ in range(MAX_ATTEMPTS):
        manager.send_broadcast(packet)
        deadline = ticks_add(ticks_ms(), ACK_TIMEOUT_MS)
        while ticks_diff(deadline, ticks_ms()) > 0:
            if expected_macs.issubset(acknowledged_macs):
                active_message_id = None
                return True

            _, incoming = manager.get_message(0)
            if isinstance(incoming, (bytes, bytearray)):
                incoming = incoming.decode()

            if incoming and incoming.startswith(ACK):
                handle_ack(incoming)
            elif incoming:
                defer_message(incoming)

            sleep_ms(10)

        if expected_macs.issubset(acknowledged_macs):
            active_message_id = None
            return True

    missing_macs = [
        address for address in expected_macs
        if address not in acknowledged_macs
    ]
    active_message_id = None
    print("Keine Bestaetigung von:", ", ".join(missing_macs))
    return False


def send_ack(message_id):
    manager.send_broadcast(ACK + message_id + ":" + format_mac(mac))


def process_message(message):
    if isinstance(message, (bytes, bytearray)):
        message = message.decode()

    if not message:
        return None

    if message.startswith(ACK):
        handle_ack(message)
        return None

    if message.startswith(RELIABLE):
        parts = message[len(RELIABLE):].split(":", 1)
        if len(parts) != 2:
            return None
        message_id, message = parts
        send_ack(message_id)
        if message_id in received_message_ids:
            return None
        received_message_ids.append(message_id)
        if len(received_message_ids) > 16:
            received_message_ids.pop(0)

    return message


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


def receive_message():
    if pending_messages:
        return pending_messages.pop(0)
    _, message = manager.get_message(0)
    return message


RED = ModulinoColor(255, 0, 0)
GREEN = ModulinoColor(0, 255, 0)
YELLOW = ModulinoColor(255, 255, 0)
OFF = ModulinoColor(0, 0, 0)


watch_movements = False
game_started = False
game_finished = False
connected_macs = set()
active_macs = set()
button_a_pressed = False
button_c_pressed = False


def update_controller_pixels():
    controller_count = len(connected_macs)
    available_pixels = PIXEL_COUNT - 1

    for pixel_index in range(1, PIXEL_COUNT):
        pixels.set_color(pixel_index, OFF)

    for offset in range(min(controller_count, available_pixels)):
        pixels.set_color(PIXEL_COUNT - 1 - offset, YELLOW)

    pixels.show()
    if controller_count > available_pixels:
        print("Warnung: Nicht alle verbundenen Controller passen auf die LEDs")


servo.goto(0)
set_status(RED)
print("Druecke Button A zum Starten")


def toggle_guard():
    global watch_movements

    servo.goto(512)
    sleep_ms(2000)
    watch_movements = not watch_movements

    if watch_movements:
        servo.goto(1024)
        send_reliable(GUARD_ON, connected_macs)
        print("Bewegungserkennung aktiviert")
    else:
        servo.goto(0)
        send_reliable(GUARD_OFF, connected_macs)
        print("Bewegungserkennung deaktiviert")


last_hello = ticks_ms()
last_blink = ticks_ms()
search_pixel_on = True
while not game_started:
    now = ticks_ms()
    if ticks_diff(now, last_hello) >= 500:
        manager.send_broadcast(HELLO + ":" + format_mac(mac))
        last_hello = now

    if ticks_diff(now, last_blink) >= 500:
        search_pixel_on = not search_pixel_on
        set_status(RED if search_pixel_on else OFF)
        last_blink = now

    message = process_message(receive_message())
    if message:
        print("Lobby-Nachricht:", repr(message))
    if message and message.startswith(CONNECTED):
        controller_mac = message[len(CONNECTED):]
        if controller_mac:
            is_new_controller = controller_mac not in connected_macs
            connected_macs.add(controller_mac)
            active_macs.add(controller_mac)
            if is_new_controller:
                update_controller_pixels()
        set_status(GREEN)
        print("Alarm-Controller verbunden:", controller_mac)

    buttons.update()
    button_a_now = buttons.is_pressed(0)
    if button_a_now and not button_a_pressed and connected_macs:
        game_started = True
        set_status(GREEN)
        send_reliable(GUARD_OFF, connected_macs)
        send_reliable(START, connected_macs)
        toggle_guard()
        round_until = ticks_ms() + 5000
        print("Spiel gestartet mit", len(connected_macs), "Alarm-Controllern")
    button_a_pressed = button_a_now
    sleep_ms(50)
while True:
    message = process_message(receive_message())

    if not game_started:
        now = ticks_ms()
        if ticks_diff(now, last_hello) >= 500:
            manager.send_broadcast(HELLO + ":" + format_mac(mac))
            last_hello = now

        if ticks_diff(now, last_blink) >= 500:
            search_pixel_on = not search_pixel_on
            set_status(RED if search_pixel_on else OFF)
            last_blink = now

        if message and message.startswith(CONNECTED):
            controller_mac = message[len(CONNECTED):]
            if controller_mac:
                is_new_controller = controller_mac not in connected_macs
                connected_macs.add(controller_mac)
                active_macs.add(controller_mac)
                if is_new_controller:
                    update_controller_pixels()
            set_status(GREEN)
            print("Alarm-Controller verbunden:", controller_mac)

        buttons.update()
        button_a_now = buttons.is_pressed(0)
        if button_a_now and not button_a_pressed and connected_macs:
            game_started = True
            set_status(GREEN)
            send_reliable(GUARD_OFF, connected_macs)
            send_reliable(START, connected_macs)
            toggle_guard()
            round_until = ticks_ms() + 5000
            print("Spiel gestartet mit", len(connected_macs), "Alarm-Controllern")
        button_a_pressed = button_a_now
        sleep_ms(50)
        continue

    if message and message.startswith(TRIGGERED):
        controller_mac = message[len(TRIGGERED):]
        active_macs.discard(controller_mac)
        print("Alarm-Controller ausgeschieden:", controller_mac)
        if not game_finished and len(active_macs) == 1:
            winner_mac = next(iter(active_macs))
            game_finished = True
            watch_movements = False
            servo.goto(0)
            pixels.set_all_rgb(255, 255, 0, 10)
            pixels.show()
            send_reliable(GUARD_OFF, connected_macs)
            send_reliable(WINNER + winner_mac, connected_macs)
            print("Gewinner:", winner_mac)

    buttons.update()
    button_c_now = buttons.is_pressed(2)
    if button_c_now and not button_c_pressed:
        reset_targets = set(connected_macs)
        game_started = False
        game_finished = False
        watch_movements = False
        connected_macs = set()
        active_macs = set()
        servo.goto(0)
        pixels.clear_all()
        set_status(RED)
        send_reliable(RESTART, reset_targets)
        print("Spiel wird neugestartet")
        round_until = ticks_ms()
        button_c_pressed = button_c_now
        sleep_ms(50)
        continue
    button_c_pressed = button_c_now

    if game_finished:
        sleep_ms(50)
        continue

    now = ticks_ms()
    if ticks_diff(ticks_ms(), round_until) >= 0:
        toggle_guard()
        if watch_movements:
            round_until = ticks_ms() + 5000
        else:
            delay_seconds = randint(5, 15)
            round_until = ticks_ms() + delay_seconds * 1000 - 2000

    sleep_ms(50)
