# Guard Controller

from random import randint
from time import sleep_ms, ticks_diff, ticks_ms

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


manager = ESPNowManager()
manager.start()
pixels = ModulinoPixels()
buttons = ModulinoButtons()

pixels.clear_all()
pixels.show()

pwm = PWM(Pin(SERVO_PIN), freq=50)
servo = Servo(pwm, 1600, 8250)

def set_status(color):
    pixels.set_color(0, color)
    pixels.show()


def send_reliable(message, repeats=3, delay_ms=30):
    for _ in range(repeats):
        manager.send_broadcast(message)
        sleep_ms(delay_ms)


def handle_ack(message):
    if not message or not message.startswith(ACK):
        return

    parts = message[len(ACK):].split(":")
    if len(parts) != 2:
        return

    controller_mac, command = parts
    key = controller_mac + ":" + command
    if not acknowledged.get(key, False):
        acknowledged[key] = True
        print("Befehl bestaetigt:", command, "von", controller_mac)


RED = ModulinoColor(255, 0, 0)
GREEN = ModulinoColor(0, 255, 0)
YELLOW = ModulinoColor(255, 255, 0)
OFF = ModulinoColor(0, 0, 0)


watch_movements = False
game_started = False
game_finished = False
connected_macs = set()
active_macs = set()
acknowledged = {}
button_a_pressed = False
button_c_pressed = False
last_guard_repeat = ticks_ms()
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
        send_reliable(GUARD_ON)
        print("Bewegungserkennung aktiviert")
    else:
        servo.goto(0)
        send_reliable(GUARD_OFF)
        print("Bewegungserkennung deaktiviert")


last_hello = ticks_ms()
last_blink = ticks_ms()
search_pixel_on = True
while not game_started:
    now = ticks_ms()
    if ticks_diff(now, last_hello) >= 500:
        manager.send_broadcast(HELLO)
        last_hello = now

    if ticks_diff(now, last_blink) >= 500:
        search_pixel_on = not search_pixel_on
        set_status(RED if search_pixel_on else OFF)
        last_blink = now

    _, message = manager.get_message(0)
    if isinstance(message, (bytes, bytearray)):
        message = message.decode()
    handle_ack(message)
    if message:
        print("Lobby-Nachricht:", repr(message))
    if message and message.startswith(CONNECTED):
        controller_mac = message[len(CONNECTED):]
        if controller_mac:
            connected_macs.add(controller_mac)
            active_macs.add(controller_mac)
        set_status(GREEN)
        print("Alarm-Controller verbunden:", controller_mac)

    buttons.update()
    button_a_now = buttons.is_pressed(0)
    if button_a_now and not button_a_pressed and connected_macs:
        game_started = True
        set_status(GREEN)
        send_reliable(GUARD_OFF)
        send_reliable(START)
        toggle_guard()
        round_until = ticks_ms() + 5000
        print("Spiel gestartet mit", len(connected_macs), "Alarm-Controllern")
    button_a_pressed = button_a_now
    sleep_ms(50)
while True:
    _, message = manager.get_message(0)
    if isinstance(message, (bytes, bytearray)):
        message = message.decode()
    handle_ack(message)

    if not game_started:
        now = ticks_ms()
        if ticks_diff(now, last_hello) >= 500:
            manager.send_broadcast(HELLO)
            last_hello = now

        if ticks_diff(now, last_blink) >= 500:
            search_pixel_on = not search_pixel_on
            set_status(RED if search_pixel_on else OFF)
            last_blink = now

        if message and message.startswith(CONNECTED):
            controller_mac = message[len(CONNECTED):]
            if controller_mac:
                connected_macs.add(controller_mac)
                active_macs.add(controller_mac)
            set_status(GREEN)
            print("Alarm-Controller verbunden:", controller_mac)

        buttons.update()
        button_a_now = buttons.is_pressed(0)
        if button_a_now and not button_a_pressed and connected_macs:
            game_started = True
            set_status(GREEN)
            send_reliable(GUARD_OFF)
            send_reliable(START)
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
            send_reliable(GUARD_OFF)
            send_reliable(WINNER + winner_mac)
            print("Gewinner:", winner_mac)

    buttons.update()
    button_c_now = buttons.is_pressed(2)
    if button_c_now and not button_c_pressed:
        game_started = False
        game_finished = False
        watch_movements = False
        connected_macs = set()
        active_macs = set()
        servo.goto(0)
        pixels.clear_all()
        set_status(RED)
        send_reliable(RESTART)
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
    if watch_movements and ticks_diff(now, last_guard_repeat) >= 500:
        send_reliable(GUARD_ON)
        last_guard_repeat = now

    if ticks_diff(ticks_ms(), round_until) >= 0:
        toggle_guard()
        if watch_movements:
            round_until = ticks_ms() + 5000
        else:
            delay_seconds = randint(5, 15)
            round_until = ticks_ms() + delay_seconds * 1000 - 2000

    sleep_ms(50)
