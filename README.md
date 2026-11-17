# InfSem-1_Ziitiglaesae
«Ziitigläsä» ist eine moderne Interpretation eines klassischen Geschicklichkeitsspiels, welches analogen Spielspass mit digitaler Technologie kombiniert, indem eine automatisierte Spielfigur und Bewegungssensoren den Spielablauf steuern, sodass ein spannendes Gruppenspiel für drinnen und draussen entsteht.

## Zwei Arduino-Boards

Der Code liegt in zwei getrennten Programmen im Ordner `Code`:

- `guard_controller.py`: Auf das Board mit dem Servo laden. Dieses Board schaltet
  den Guard und sendet über ESP-NOW `GUARD:ON` oder `GUARD:OFF` als Broadcast.
- `alarm_controller.py`: Auf das Board mit Modulino Movement, Pixels und Buzzer
  laden. Dieses Board empfängt den Guard-Zustand, misst die Bewegung und löst
  bei Überschreitung des Schwellwerts den Alarm aus.

Beide Boards müssen gleichzeitig eingeschaltet sein. Das Board mit
`alarm_controller.py` sollte zuerst gestartet werden; seine MAC-Adresse wird
für die Kontrolle angezeigt. Die Programme verwenden Broadcast, deshalb muss
keine MAC-Adresse im Code eingetragen werden.

Während die Verbindung gesucht wird, blinkt der erste Pixel beider Boards rot.
Nach dem erfolgreichen ESP-NOW-Handshake leuchtet der erste Pixel dauerhaft
grün und das Spiel startet. Bei einem Alarm werden die übrigen Pixel rot;
der erste Pixel bleibt als Verbindungsanzeige grün.

Der Servo bleibt an Pin `A1`. Die Bibliotheken `micropython_utilities`,
`servo` und `modulino` müssen auf dem jeweiligen Board verfügbar sein.
