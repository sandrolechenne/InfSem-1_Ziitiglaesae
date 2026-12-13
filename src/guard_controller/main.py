# Guard Controller

"""Steuert den Guard, die Servo-Figur und den Ablauf des Gruppenspiels.

Der Guard entdeckt Alarm-Controller per ESP-NOW, schaltet ihre Bewegungssensoren
phasenweise ein und bestimmt nach einer Ausscheidung, ob noch ein Gewinner bleibt.
"""

# Zufallszeiten erzeugen die wechselnden Bewegungsphasen.
from random import randint
# Tick-Funktionen messen Zeitdauern ueberlaufsicher auf MicroPython.
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

# Hardwaretreiber fuer Servo-PWM sowie die Modulino-Komponenten.
from machine import PWM, Pin
from servo import Servo
from micropython_utilities import ESPNowManager
from modulino import ModulinoButtons, ModulinoColor, ModulinoPixels


# Servo-Signalpin und Kennungen fuer die Funknachrichten.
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
# Sendewiederholungen begrenzen die Wartezeit, falls ein Controller nicht antwortet.
ACK_TIMEOUT_MS = 120
MAX_ATTEMPTS = 5
# Ein Pixel ist fuer den Guard-Status reserviert; die restlichen zaehlen Controller.
PIXEL_COUNT = 8


# Funkkommunikation starten und Bedienelemente vorbereiten.
manager = ESPNowManager()
mac = manager.start()
pixels = ModulinoPixels()
buttons = ModulinoButtons()

# Statusanzeigen definiert starten.
pixels.clear_all()
pixels.show()

# Servo mit PWM am angegebenen Pin und den Kalibrierwerten initialisieren.
pwm = PWM(Pin(SERVO_PIN), freq=50)
servo = Servo(pwm, 1600, 8250)


def set_status(color):
    """Zeigt den Lobby- oder Verbindungsstatus am ersten Pixel."""
    pixels.set_color(0, color)
    pixels.show()


# IDs und Bestaetigungen fuer zuverlaessig gesendete Nachrichten.
tx_sequence = 0
active_message_id = None
acknowledged_macs = set()
# Bereits empfangene IDs verhindern eine mehrfache Ausfuehrung von Retries.
received_message_ids = []
# Nachrichten, die beim Warten auf ACK eintreffen, werden spaeter verarbeitet.
pending_messages = []


def format_mac(address):
    """Wandelt MAC-Adressen in eine einheitliche kleingeschriebene Form um."""
    if isinstance(address, (bytes, bytearray)):
        return address.hex()

    text = str(address)
    for separator in (" ", ":", "-"):
        text = text.replace(separator, "")
    return text.lower()


def next_message_id():
    """Erzeugt eine neue Nachrichten-ID aus Guard-MAC und Sequenznummer."""
    global tx_sequence

    tx_sequence += 1
    return format_mac(mac) + "-" + str(tx_sequence)


def handle_ack(message):
    """Merkt sich, welcher Empfaenger die aktuell gesendete Nachricht bestaetigt."""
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
    """Sendet einen Broadcast und wartet auf ACKs aller erwarteten Controller.

    Fehlende Bestaetigungen loesen Wiederholungen aus. Nachrichten anderer Art,
    die waehrenddessen eintreffen, werden fuer spaeter vorgemerkt.
    """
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
            # Sobald alle erwarteten Controller bestaetigt haben, ist der Versand fertig.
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
    """Sendet die Empfangsbestaetigung mit der eigenen Guard-MAC."""
    manager.send_broadcast(ACK + message_id + ":" + format_mac(mac))


def process_message(message):
    """Entpackt und validiert eine Funknachricht; liefert ihren Nutzinhalt."""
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
        # Zuerst bestaetigen, damit der Sender auch bei Duplikaten aufhoert.
        send_ack(message_id)
        if message_id in received_message_ids:
            return None
        received_message_ids.append(message_id)
        if len(received_message_ids) > 16:
            received_message_ids.pop(0)

    return message


def defer_message(message):
    """Stellt eine waehrend des ACK-Wartens empfangene Nachricht zurueck."""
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
    """Liefert vorgemerkte Nachrichten vor neuen Funkpaketen aus."""
    if pending_messages:
        return pending_messages.pop(0)
    _, message = manager.get_message(0)
    return message


# Farben fuer Verbindungs-, Spiel- und ausgeschaltete Pixel.
RED = ModulinoColor(255, 0, 0)
GREEN = ModulinoColor(0, 255, 0)
YELLOW = ModulinoColor(255, 255, 0)
OFF = ModulinoColor(0, 0, 0)


# Spielzustand: Lobby, aktive Runde, Controller und Tastendruck-Flankenerkennung.
watch_movements = False
game_started = False
game_finished = False
connected_macs = set()
active_macs = set()
button_a_pressed = False
button_c_pressed = False


def update_controller_pixels():
    """Zeigt die verbundenen Alarm-Controller mit gelben Pixeln an."""
    controller_count = len(connected_macs)
    available_pixels = PIXEL_COUNT - 1

    # Zuerst alte Zaehleranzeigen loeschen, dann fuer jeden Controller ein Pixel setzen.
    for pixel_index in range(1, PIXEL_COUNT):
        pixels.set_color(pixel_index, OFF)

    for offset in range(min(controller_count, available_pixels)):
        pixels.set_color(PIXEL_COUNT - 1 - offset, YELLOW)

    pixels.show()
    if controller_count > available_pixels:
        print("Warnung: Nicht alle verbundenen Controller passen auf die LEDs")


# Figur in Ausgangsposition bringen und Lobby als Suchzustand anzeigen.
servo.goto(0)
set_status(RED)
print("Druecke Button A zum Starten")


def toggle_guard():
    """Wechselt zwischen Bewegungs- und Stopp-Phase.

    Der Servo durchlaeuft vor dem Umschalten zwei Sekunden lang die
    Zwischenposition. Danach wird der neue Zustand an alle verbundenen
    Alarm-Controller gesendet.
    """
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


# Lobby: Guard meldet sich wiederholt an, waehrend sein Statuspixel blinkt.
# Ein Controller wird erst nach seiner CONNECTED-Nachricht registriert.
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

    # Empfangene Nachrichten zuerst aus der verlaesslichen Transporthuelle loesen.
    message = process_message(receive_message())
    if message:
        print("Lobby-Nachricht:", repr(message))
    if message and message.startswith(CONNECTED):
        controller_mac = message[len(CONNECTED):]
        if controller_mac:
            # Verbundene und noch aktive Controller werden getrennt verfolgt:
            # ausgeschiedene Controller bleiben verbunden, sind aber nicht mehr aktiv.
            is_new_controller = controller_mac not in connected_macs
            connected_macs.add(controller_mac)
            active_macs.add(controller_mac)
            if is_new_controller:
                update_controller_pixels()
        set_status(GREEN)
        print("Alarm-Controller verbunden:", controller_mac)

    buttons.update()
    button_a_now = buttons.is_pressed(0)
    # Nur die neu gedrueckte Taste startet das Spiel; mindestens ein Controller
    # muss bereits registriert sein.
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

# Laufende Spielschleife: je nach Zustand Lobby, Ausscheidung, Reset oder
# zeitgesteuerter Wechsel zwischen den beiden Spielphasen bearbeiten.
while True:
    message = process_message(receive_message())

    if not game_started:
        # Nach einem Reset bleibt das Programm in der Lobby, ohne neu zu starten.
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
            # Startablauf wie in der ersten Lobby: alle Sensoren aus,
            # START melden und anschliessend die erste Phase einschalten.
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
        # Eine Alarmmeldung entfernt den Controller aus der aktiven Spielermenge.
        controller_mac = message[len(TRIGGERED):]
        active_macs.discard(controller_mac)
        print("Alarm-Controller ausgeschieden:", controller_mac)
        if not game_finished and len(active_macs) == 1:
            # Bei genau einer verbleibenden Person ist die Runde entschieden.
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
        # Vor dem Loeschen die bisherigen Empfaenger sichern, damit sie RESTART
        # noch erhalten koennen und ihren lokalen Zustand zuruecksetzen.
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

    # Nach Spielende bleibt die Anzeige stehen, bis Button C die Lobby oeffnet.
    if game_finished:
        sleep_ms(50)
        continue

    now = ticks_ms()
    # Ist die aktuelle Phase abgelaufen, wechselt der Guard die Blickrichtung.
    if ticks_diff(ticks_ms(), round_until) >= 0:
        toggle_guard()
        if watch_movements:
            # Die Stopp-Phase ist fest fuenf Sekunden lang.
            round_until = ticks_ms() + 5000
        else:
            # Die Bewegungsphase erhaelt ein zufaelliges Intervall von 5 bis
            # 15 Sekunden; die Servo-Drehung wird auf diese Zeit angerechnet,
            # indem ihre zwei Sekunden von der Frist abgezogen werden.
            delay_seconds = randint(7, 10)
            round_until = ticks_ms() + delay_seconds * 1000 - 2000

    sleep_ms(50)
