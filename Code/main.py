
from modulino import ModulinoMovement, ModulinoPixels
from math import sqrt
from time import sleep_ms

movement = ModulinoMovement()
pixels = ModulinoPixels()

pixels.clear_all()
pixels.show()

# Empfindlichkeit einstellen
MOVEMENT_THRESHOLD = 0.20

# Sensor zu Beginn stabilisieren lassen
sleep_ms(2000)

# Anfangswerte speichern
x_old = movement.acceleration.x
y_old = movement.acceleration.y
z_old = movement.acceleration.z

while True:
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

    if movement_strength > MOVEMENT_THRESHOLD:
        pixels.set_all_rgb(255, 0, 0, 10)
        pixels.show()
        break

    # Werte für nächsten Vergleich speichern
    x_old = x
    y_old = y
    z_old = z

    sleep_ms(100)
