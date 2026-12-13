"""Steuert einen Alarm-Controller fuer eine einzelne spielende Person.

Das Modul verbindet sich drahtlos mit dem Guard, ueberwacht waehrend der
Stopp-Phase den Bewegungssensor und meldet eine erkannte Bewegung als
Ausscheiden.
"""

# Mathematische Funktion fuer die Berechnung der Bewegungsstaerke.
from math import sqrt
# Zeitfunktionen mit ueberlaufsicherer Zeitmessung fuer MicroPython.
from time import sleep_ms, ticks_add, ticks_diff, ticks_ms

# Treiber fuer ESP-NOW und die angeschlossenen Modulino-Komponenten.
from micropython_utilities import ESPNowManager
from modulino import ModulinoBuzzer, ModulinoColor, ModulinoMovement, ModulinoPixels


# Aenderung der Beschleunigung, ab der eine Bewegung als Regelverstoss gilt.
MOVEMENT_THRESHOLD = 0.20
# Textkennungen der Nachrichten zwischen Guard und Alarm-Controllern.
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
# Zuverlaessige Nachrichten werden bei fehlender Bestaetigung erneut gesendet.
ACK_TIMEOUT_MS = 120
MAX_ATTEMPTS = 5


# Funkverbindung, Sensor, Statuslichter und akustische Rueckmeldung initialisieren.
manager = ESPNowManager()
movement = ModulinoMovement()
pixels = ModulinoPixels()
buzzer = ModulinoBuzzer()

# Beim Start alle Pixel ausschalten, damit kein alter Zustand angezeigt wird.
pixels.clear_all()
pixels.show()

# Wiederverwendbare Farben fuer Status- und Spielanzeigen.
RED = ModulinoColor(255, 0, 0)
GREEN = ModulinoColor(0, 255, 0)
YELLOW = ModulinoColor(255, 255, 0)
OFF = ModulinoColor(0, 0, 0)

# Sequenznummern machen Nachrichten-IDs eindeutig; empfangene IDs verhindern
# doppelte Verarbeitung wiederholter Funkpakete.
tx_sequence = 0
received_message_ids = []
# Nachrichten, die waehrend eines Sendewartens eintreffen, werden spaeter bearbeitet.
pending_messages = []


def set_status(color):
    """Setzt die Farbe des ersten Pixels fuer den Verbindungsstatus."""
    pixels.set_color(0, color)
    pixels.show()


def set_game_status(color):
    """Setzt die Farbe des fuenften Pixels (Index 4) fuer den Spielzustand."""
    pixels.set_color(4, color)
    pixels.show()


def format_mac(address):
    """Vereinheitlicht eine MAC-Adresse zu kleingeschriebenem Hexadezimaltext."""
    if isinstance(address, (bytes, bytearray)):
        return address.hex()

    text = str(address)
    for separator in (" ", ":", "-"):
        text = text.replace(separator, "")
    return text.lower()


def next_message_id():
    """Erzeugt eine pro Controller fortlaufende ID fuer eine ausgehende Nachricht."""
    global tx_sequence

    tx_sequence += 1
    return format_mac(mac) + "-" + str(tx_sequence)


def send_ack(message_id):
    """Bestaetigt dem Absender per Broadcast den Empfang einer Nachricht."""
    manager.send_broadcast(ACK + message_id + ":" + format_mac(mac))


def defer_message(message):
    """Legt eine waehrend eines Sendewartens empfangene Nachricht zurueck.

    Zuverlaessige Nachrichten werden sofort bestaetigt und anhand ihrer ID
    dedupliziert, bevor ihr Inhalt in die Warteschlange kommt.
    """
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
    """Sendet eine Nachricht wiederholt, bis der Guard sie bestaetigt.

    Andere waehrenddessen empfangene Nachrichten werden nicht verworfen,
    sondern fuer die normale Verarbeitung vorgemerkt.
    """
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
    """Liefert zuerst vorgemerkte Nachrichten, danach ein neues Funkpaket."""
    if pending_messages:
        return pending_messages.pop(0)
    _, message = manager.get_message(0)
    return message


def blink_search_pixel():
    """Laesst das Statuspixel waehrend der Suche alle 500 ms rot blinken."""
    global search_pixel_on, last_blink

    now = ticks_ms()
    if ticks_diff(now, last_blink) >= 500:
        search_pixel_on = not search_pixel_on
        set_status(RED if search_pixel_on else OFF)
        last_blink = now


# Zustandsvariablen fuer Verbindung, Spielphase und Ausscheiden.
guard_enabled = False
alarm_triggered = False
eliminated = False
connected = False
guard_mac = None
# Zeitbasis fuer das Blinksignal waehrend der Suche nach dem Guard.
search_pixel_on = True
last_blink = ticks_ms()
set_status(RED)


def handle_message(message):
    """Verarbeitet einen Befehl des Guards und aktualisiert den Spielzustand."""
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
        # Bestaetigung erfolgt auch bei Duplikaten, damit der Sender aufhoert,
        # dieselbe Nachricht erneut zu senden.
        send_ack(message_id)
        if message_id in received_message_ids:
            return
        received_message_ids.append(message_id)
        if len(received_message_ids) > 16:
            received_message_ids.pop(0)

    if message == HELLO or message.startswith(HELLO + ":"):
        # HELLO meldet den Guard an; danach kann dieser Controller Befehle senden.
        guard_mac = message[len(HELLO):].lstrip(":") or guard_mac
        connected = True
        set_status(GREEN)
        manager.send_broadcast(CONNECTED + format_mac(mac))
        print("Mit Guard-Controller verbunden")
    elif message == RESTART:
        # Ein Neustart setzt auch einen ausgeschiedenen Controller wieder zurueck.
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
        # Der Guard schaut zur Gruppe: Bewegung ist jetzt verboten und wird geprueft.
        set_game_status(RED)
        guard_enabled = True
        alarm_triggered = False
        print("Bewegungserkennung aktiviert")
    elif message == GUARD_OFF and connected:
        # In der Bewegungsphase wird der Sensor nicht auf Regelverstoesse geprueft.
        set_game_status(GREEN)
        guard_enabled = False
        alarm_triggered = False
        pixels.clear_all()
        print("Bewegungserkennung deaktiviert")
    elif message == START:
        print("Spiel gestartet")
    elif message.startswith(WINNER):
        # Nur der Controller mit der eigenen MAC-Adresse zeigt den Gewinn an.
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
    """Vergleicht aktuelle Beschleunigung mit dem vorherigen Messwert.

    Die euklidische Distanz der drei Achsen bildet die Bewegungsstaerke.
    Bei Ueberschreiten des Grenzwerts wird der Controller einmalig eliminiert.
    """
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

    # Der erste erkannte Verstoss beendet die Ueberwachung und wird dem Guard gemeldet.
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


# ESP-NOW starten; die kurze Wartezeit gibt dem Funknetz Gelegenheit anzulaufen.
mac = manager.start()
print(f"Listening at address: {mac}")
print("Warte auf Guard-Befehle...")
sleep_ms(2000)

# Hauptschleife: Nachrichten bearbeiten und waehrend GUARD:ON den Sensor ueberwachen.
while True:
    message = receive_message()
    if isinstance(message, (bytes, bytearray)):
        message = message.decode()
    if message:
        handle_message(message)

    if not connected:
        # Ohne Verbindung bleibt der Controller sichtbar im Suchzustand.
        blink_search_pixel()
        sleep_ms(50)
        continue

    if not guard_enabled:
        # In der Bewegungsphase reicht eine langsamere Abfrage der Funknachrichten.
        sleep_ms(100)
        continue

    # Fuer jede Ueberwachungsphase wird ein neuer Referenzwert ausgelesen.
    x_old = movement.acceleration.x
    y_old = movement.acceleration.y
    z_old = movement.acceleration.z
    monitoring_started = ticks_ms()
    alarm_triggered = False

    # Eine Stopp-Phase dauert hoechstens fuenf Sekunden; ein GUARD_OFF-Befehl
    # kann diese Schleife durch handle_message() frueher beenden.
    while guard_enabled and ticks_diff(ticks_ms(), monitoring_started) < 5000:
        x_old, y_old, z_old, movement_detected = check_for_movement(
            x_old, y_old, z_old
        )
        if movement_detected:
            alarm_triggered = True
        sleep_ms(100)

        # Auch waehrend der Sensorueberwachung werden neue Guard-Befehle verarbeitet.
        message = receive_message()
        if isinstance(message, (bytes, bytearray)):
            message = message.decode()
        if message:
            handle_message(message)
