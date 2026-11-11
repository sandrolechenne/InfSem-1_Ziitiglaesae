
from modulino import ModulinoMovement, ModulinoPixels, ModulinoBuzzer
from servo import Servo
from machine import Pin, PWM
from math import sqrt
from random import randint
from time import sleep_ms, ticks_diff, ticks_ms

pwm = PWM(Pin("A1"), freq=50)   # Servo an A1
movement = ModulinoMovement()
pixels = ModulinoPixels()
buzzer = ModulinoBuzzer()
servo = Servo(pwm, 1600, 8250)  # Servo initialisieren

pixels.clear_all()
pixels.show()

# Empfindlichkeit einstellen
MOVEMENT_THRESHOLD = 0.20

# Sensor zu Beginn stabilisieren lassen
sleep_ms(2000)


watch_movements = False
print("Bewegungserkennung deaktiviert")

def toggle_guard():
    global watch_movements
    servo.goto(512) # Servo dreht in die Mitte, um anzukündigen dass die Bewegungserkennung aktiviert ist
    sleep_ms(2000) # 1 Sekunde warten, bevor die Bewegungserkennung aktiviert wird
    watch_movements = not watch_movements
    if watch_movements:
        servo.goto(1024) # Servo dreht sich auf die andere Seite (180°)
        print("Bewegungserkennung aktiviert")
    else:
        servo.goto(0) # Servo dreht sich zurück (0°)
        print("Bewegungserkennung deaktiviert")


def random_delay_then_toggle_guard():
    delay_seconds = randint(5, 15)
    print(f"Warte {delay_seconds} Sekunden...")
    sleep_ms(delay_seconds * 1000 - 2000)  # 2 Sekunden vor Ende der Wartezeit
    toggle_guard()


while True:
    random_delay_then_toggle_guard()

    # Anfangswerte für diese Überwachungsphase speichern
    x_old = movement.acceleration.x
    y_old = movement.acceleration.y
    z_old = movement.acceleration.z

    monitoring_started = ticks_ms()
    alarm_triggered = False

    while watch_movements and ticks_diff(ticks_ms(), monitoring_started) < 5000:
        # Aktuelle Beschleunigung messen
        x = movement.acceleration.x
        y = movement.acceleration.y
        z = movement.acceleration.z

        # Veränderung seit der letzten Messung berechnen
        movement_strength = sqrt(
            (x - x_old)**2 +
            (y - y_old)**2 +
            (z - z_old)**2
        )

        print(f"Bewegung: {movement_strength:.2f}")

        if movement_strength > MOVEMENT_THRESHOLD and not alarm_triggered:
            pixels.set_all_rgb(255, 0, 0, 10)
            pixels.show()
            buzzer.tone(440, 500, blocking=True)
            alarm_triggered = True
            print("Alarm ausgelöst!")

        # Werte für nächsten Vergleich speichern
        x_old = x
        y_old = y
        z_old = z

        sleep_ms(100)

    toggle_guard()
