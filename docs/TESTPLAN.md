# Testplan

Die folgenden Tests sind vorgeschlagen und nicht als durchgeführt zu verstehen. Ergebnisse am realen Prototyp festhalten.

| Test | Erwartetes Verhalten | Ergebnis |
|---|---|---|
| Lobby mit mehreren Alarm-Controllern | Alle MACs werden registriert; Zählpixel entsprechen Anzahl (bis 7) | Offen |
| Start über A | Spiel startet, wenn alle benötigten Controller verbunden sind | Offen |
| Servo-Positionen | Kopf dreht ohne Kollision; sichtbare Phase stimmt mit Funkstatus überein | Offen |
| Bewegung während Freigabe | Kein Alarm | Offen |
| Stillstehen während Stopp | Kein Alarm | Offen |
| Bewegung während Stopp | Alarmton, rote LEDs und genau ein Ausschluss | Offen |
| Ausgeschiedener Controller bei Phasenwechsel | Bleibt ausgeschlossen; Anzeige bleibt verständlich | Offen |
| Gleichzeitige Alarme / Nachrichtenverlust | Keine doppelte Auswertung; konsistente Spielzustände | Offen |
| Letzte verbleibende Person | Gewinner wird korrekt erkannt, gelbe LEDs und Melodie | Offen |
| Keine aktive Person bzw. Einzelspieler | Sinnvolle Behandlung des Sonderfalls | Offen |
| Button C während und nach Runde | Neue Lobby, alle Controller wieder aktiv nach Registrierung | Offen |
| Spiel mit Zielerreichung | Spielende gemäss endgültiger Regel; Distanz wird derzeit nicht erfasst | Offen |
| Neustart ohne PC | Beide Programme starten von main.py bei Stromversorgung | Offen |

Zusätzlich mit Personen aus der Zielgruppe Regelverständnis, Erkennbarkeit der Lichtsignale, Fairness der Sensorik und Spielspass beobachten. Keine Ergebnisse ohne tatsächliche Beobachtungen eintragen.
