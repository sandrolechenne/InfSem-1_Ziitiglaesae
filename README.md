# Ziitigläsä

«Ziitigläsä» ist eine moderne Interpretation eines klassischen Geschicklichkeitsspiels, welches analogen Spielspass mit digitaler Technologie kombiniert, indem eine automatisierte Spielfigur und Bewegungssensoren den Spielablauf steuern, sodass ein spannendes Gruppenspiel für drinnen und draussen entsteht.

**Projekt:** Physical Computing, OST – Digital Design, Herbstsemester 2026  
**Team:** Vollständige Namen der Projektgruppe vor Abgabe ergänzen.  
**Projektmedien:** Foto des fertigen Prototyps und Demo-Video (30–90 Sekunden) noch ergänzen; Ablage unter [docs/assets](docs/assets/).

> Dokumentationsstand: 1. Dezember 2026, basierend auf dem [Code-Stand 751ac18](https://github.com/sandrolechenne/InfSem-1_Ziitiglaesae/commit/751ac18f07d28f221b6140bbece9659d7118803a). Die Software wurde anhand des Quellcodes beschrieben, nicht auf den physischen Geräten ausgeführt. Nicht belegte mechanische und elektrische Details sind entsprechend gekennzeichnet.

---

## Inhaltsverzeichnis

1. [Konzept (Concept)](#konzept-concept)
2. [Spielanleitung (How to Play)](#spielanleitung-how-to-play)
3. [Zentrale Interaktionen (Key Interactions)](#zentrale-interaktionen-key-interactions)
4. [Anforderungen (Requirements)](#anforderungen-requirements)
5. [Aufbau (How to Build)](#aufbau-how-to-build)
6. [Codeübersicht (Code Overview)](#codeübersicht-code-overview)
7. [Quellen und Lizenz (Credits & License)](#quellen-und-lizenz-credits--license)
8. [Feedback und Fragen (Feedback and Questions)](#feedback-und-fragen-feedback-and-questions)

---

## Konzept (Concept)

**Projektbrief:** Ein physisches Gruppenspiel entwickeln, bei dem digitale Technologie die Interaktion mit der realen Umgebung unterstützt, anstatt das Spiel auf einen Bildschirm zu verlagern.

**Idee:** Ziitigläsä basiert auf einem bekannten Kinderspiel: Die Spielenden dürfen sich einer Figur nur nähern, solange diese von ihnen wegschaut. Als Spielleiterin dient eine Eule, deren Kopf sich motorisiert um 180 Grad dreht. Jede spielende Person trägt einen eigenen Bewegungssensor. Dreht sich die Eule zu den Spielenden, müssen diese stillstehen. Wird in dieser Phase eine zu starke Bewegung erkannt, scheidet die betreffende Person aus. Licht und Ton geben unmittelbar Rückmeldung.

**Inspiration:** Das klassische Spiel Ziitigläsä sowie die ähnliche Spielmechanik «Red Light, Green Light», die unter anderem durch die Serie Squid Game bekannt ist.

**Zielgruppe und Kontext:** Kinder und Jugendliche, die gemeinsam auf einer freien Fläche drinnen oder draussen spielen. Die Elektronik muss vor Feuchtigkeit geschützt werden. Ein Guard-Controller steuert die Figur; pro Person wird ein Alarm-Controller benötigt. Für eine Runde mit automatischer Gewinnerkennung sind mindestens zwei Spielermodule sinnvoll. Die maximale zuverlässig getestete Anzahl ist noch festzuhalten.

**Motivation:** Wir wollen ein analoges Spiel durch Physical Computing erweitern, ohne den physischen Spielspass zu verlieren. Bewegung dient als Eingabe; eine motorisierte Figur, Licht und Ton bilden die Ausgabe. Zufällige Zeitintervalle erzeugen Spannung und die individuellen Sensoren machen Regelverstösse nachvollziehbar. Dadurch werden Bewegung, Aufmerksamkeit und Reaktionsfähigkeit gefördert.

**Ziel der Spielenden:** Gemäss ursprünglicher Spielidee soll die Eule erreicht werden, ohne während einer Stopp-Phase auszuscheiden. Der aktuelle Code erkennt allerdings nicht die Distanz zur Eule, sondern erklärt die letzte verbleibende Person zum Gewinner, sobald durch einen empfangenen Alarm genau ein aktiver Controller übrig bleibt. Diese beiden Endbedingungen müssen für die definitive Spielregel noch abgeglichen werden.

**Gestaltung der Eule:** Die Eule wurde gewählt, weil sie mit Beobachten assoziiert wird. Der drehbare Kopf und die leuchtenden Augen unterstützen die Rolle als aufmerksame Spielleiterin. Die Blickrichtung macht die Spielphase ohne Bildschirm verständlich.

---

## Spielanleitung (How to Play)

1. **Vorbereitung:** Eule am Ziel aufstellen, Startlinie festlegen und jeder Person einen Alarm-Controller zuweisen. Sensoren einheitlich und sicher am Körper befestigen. Eine hindernisfreie Spielfläche wählen.
2. **Einschalten:** Alarm-Controller und Guard-Controller mit Strom versorgen. Die Programme starten automatisch, wenn sie als `main.py` auf dem jeweiligen Board gespeichert wurden.
3. **Verbinden:** Der erste Pixel der Alarm-Controller blinkt bei der Suche rot und wird beim Empfang des Guard-HELLO grün. Der Guard zeigt die registrierten Controller durch gelbe Pixel an (bis zu sieben sichtbare Zählpixel).
4. **Start:** Sobald alle Spielenden registriert sind, Button A am Guard drücken. Der Code verlangt mindestens einen verbundenen Controller, für einen sinnvollen Wettbewerb aber zwei oder mehr. Der Guard sendet START und GUARD:OFF und führt anschliessend die erste Drehung in die Stopp-Phase aus.
5. **Bewegungsphase:** Bei abgewandter Eule dürfen sich die Spielenden in Richtung Ziel bewegen. Nach zufälligen 5–15 Sekunden erfolgt der nächste Phasenwechsel (inklusive des vorgesehenen zweisekündigen Drehübergangs).
6. **Stopp-Phase:** Sobald die Eule zu den Spielenden schaut und GUARD:ON empfangen wurde, ist die Bewegungserkennung aktiv. Diese Phase dauert am Guard fünf Sekunden. Eine Überschreitung des Bewegungsschwellwerts führt zum Ausscheiden.
7. **Ausscheiden:** Das Spielermodul leuchtet rot, spielt einen Alarmton und meldet dem Guard den Regelverstoss. Ausgeschiedene Personen verlassen die Spielfläche. Die rote Anzeige kann im aktuellen Code durch ein späteres GUARD:OFF verändert werden; der Ausschluss bleibt logisch bestehen.
8. **Spielende:** Sobald der Guard nach einer Ausscheidensmeldung nur noch einen aktiven Controller zählt, stoppt er die Runde. Guard und Gewinner-Modul zeigen gelbe LEDs; das Gewinner-Modul spielt drei Töne. Das Erreichen der Eule wird nicht automatisch erkannt.
9. **Neue Runde:** Button C am Guard drücken. Der Guard setzt seine Registrierung und Spielzustände zurück, sendet RESTART an die bisherigen Controller und öffnet wieder die Lobby. Erneut alle Geräte verbinden lassen und mit Button A starten.

---

## Zentrale Interaktionen (Key Interactions)

| Nr. | Aktion / Ereignis | Sensor / Komponente | Systemreaktion |
|---|---|---|---|
| 1 | Geräte einschalten | ESP-NOW, Modulino Pixels | Verbindungsaufbau; erster Pixel blinkt rot |
| 2 | Alarm-Controller meldet sich an | ESP-NOW, Guard Pixels | Registrierung anhand MAC; gelber Zählpixel am Guard; grüner Status beim HELLO |
| 3 | Button A drücken | Modulino Buttons, Index 0 | Start bei mindestens einem registrierten Controller |
| 4 | Zeitintervall endet | Servo, PWM an A1 | Kopf dreht sich über Zwischenposition; Guard sendet neuen Phasenstatus |
| 5 | Bewegung bei GUARD:OFF | Modulino Movement | Keine aktive Bewegungserkennung; kein Alarm |
| 6 | Stillstehen bei GUARD:ON | Modulino Movement | Kein Alarm unterhalb bzw. auf dem Schwellenwert |
| 7 | Bewegung oberhalb der Schwelle bei GUARD:ON | Movement, Pixels, Buzzer | Rote LEDs, Alarmton (440 Hz, 500 ms), TRIGGERED-Meldung |
| 8 | Eine aktive Person bleibt nach Alarm übrig | Guard-Logik, Pixels, Buzzer | Runde endet; gelbe LEDs am Guard und Gewinner; Melodie 523/659/784 Hz |
| 9 | Button C drücken | Modulino Buttons, Index 2 | Reset, neue Lobby, Servo in Ausgangsposition |

### Zustandsdiagramm

```mermaid
stateDiagram-v2
    [*] --> Lobby
    Lobby --> Uebergang: A gedrückt / Controller registriert
    Uebergang --> Stopp: Servo 1024 / GUARD ON
    Stopp --> Bewegung: nach 5 s und Drehübergang / GUARD OFF
    Bewegung --> Stopp: Zufallsintervall und Drehübergang / GUARD ON
    Stopp --> Gewinner: Alarm / genau 1 aktiver Controller
    Bewegung --> Gewinner: verspätete Alarmmeldung / genau 1 aktiver Controller
    Gewinner --> Lobby: Button C
    Stopp --> Lobby: Button C
    Bewegung --> Lobby: Button C
```

Spielermodul (vereinfachte logische Zustände):

```mermaid
stateDiagram-v2
    [*] --> Suche
    Suche --> Verbunden: HELLO empfangen
    Verbunden --> Ueberwachung: GUARD ON
    Ueberwachung --> Verbunden: GUARD OFF
    Ueberwachung --> Ausgeschieden: Bewegungsstärke > 0.20
    Verbunden --> Gewinner: WINNER mit eigener MAC
    Ueberwachung --> Gewinner: WINNER mit eigener MAC
    Verbunden --> Suche: RESTART
    Ueberwachung --> Suche: RESTART
    Ausgeschieden --> Suche: RESTART
    Gewinner --> Suche: RESTART
```

**Designentscheidungen:** Die Eule als körperliche Spielleiterin und die Kopfrotation bilden die Spielregel unmittelbar ab. Die zufälligen Zeitabstände erzeugen Spannung. Die Sensorik ist pro Person dezentral, damit ein Regelverstoss individuell zugeordnet wird. Licht und Ton kombinieren zwei Rückmeldekanäle. Die gelben Zählpixel am Guard helfen vor dem Start zu erkennen, ob alle Controller registriert sind.

**Entwicklungsprozess:** Die Erkennung wurde zunächst anhand von Änderungen der Beschleunigung erprobt. Aufgrund unzuverlässiger Controller-Kommunikation wurde eine Logik mit Nachrichten-IDs, Empfangsbestätigungen und Wiederholungen ergänzt. Der aktuelle Code zeigt zusätzlich die Anzahl registrierter Controller visuell an. Konkrete Testprotokolle und Interaktions-GIFs werden vor der Abgabe ergänzt.

---

## Anforderungen (Requirements)

### Hardware

Für eine Runde mit n Spielenden:

| Anzahl | Komponente | Einsatz |
|---|---|---|
| 1 + n | Arduino Nano ESP32 | Ein Guard, n Alarm-Controller; Boardtyp in VS-Code-Projekteinstellungen |
| 1 | Servomotor | Drehbarer Eulenkopf; exaktes Modell offen |
| 1 | Arduino Modulino Buttons | Start (A), Reset (C) am Guard |
| 1 + n | Arduino Modulino Pixels | Status, Controlleranzahl, Alarm und Gewinner |
| n | Arduino Modulino Movement | Bewegungserkennung |
| n | Arduino Modulino Buzzer | Alarmton und Gewinnmelodie |
| Nach Bedarf | Qwiic-/I²C-Kabel, Servo-Anschlusskabel | Verbindungen; genaue Anzahl offen |
| 1 + n | Stromversorgung | USB bzw. geeignete mobile Versorgung; Servo-Versorgung noch verifizieren |
| 1 | Eulengehäuse mit drehbarem Kopf | Mechanische Konstruktion und leuchtende Augen; Ausführung offen |
| n | Sensorbefestigung / Gehäuse | Sicheres Tragen am Körper; Ausführung offen |

Die genaue Hardware-Stückliste inklusive Bezugsquellen, Modellnummern und Kosten wird in [hardware/BOM.csv](hardware/BOM.csv) gepflegt. Ob die leuchtenden Augen über Modulino Pixels oder separate LEDs realisiert sind, ist aus dem Code allein nicht ersichtlich.

### Software

- [MicroPython](https://micropython.org/download/) für Arduino Nano ESP32; tatsächlich installierte Firmware-Version noch ergänzen.
- [Visual Studio Code](https://code.visualstudio.com/) mit [MicroPython for Arduino](https://github.com/ost-micropython-extension/micropython-for-arduino).
- [Arduino MicroPython Installer](https://labs.arduino.cc/en/labs/micropython-installer), sofern Firmwareinstallation nötig.
- Git / GitHub für Versionsverwaltung.

### Bibliotheken

| Bibliothek | Guard | Alarm | Zweck / Quelle |
|---|---|---|---|
| `modulino` | Ja | Ja | Buttons, Pixels, Movement, Buzzer; [Arduino Modulino MicroPython](https://github.com/arduino/arduino-modulino-mpy) |
| `micropython_utilities` | Ja | Ja | `ESPNowManager` für drahtlose Kommunikation; genaue Paketquelle/Version noch nachtragen |
| `servo` | Ja | Nein | `Servo` zur Positionssteuerung; genaue Paketquelle/Version noch nachtragen |
| `machine` | Ja | Nein | Pin und PWM; MicroPython-Bestandteil |
| `random` | Ja | Nein | Zufallsintervall; MicroPython-Bestandteil |
| `math` | Nein | Ja | Quadratwurzel für Bewegungsstärke; MicroPython-Bestandteil |
| `time` | Ja | Ja | Timing, Wartezeiten und Zeitdifferenzen; MicroPython-Bestandteil |

Die tatsächlich verwendeten Versionen der externen Bibliotheken sind nicht im Repository festgeschrieben. Für einen reproduzierbaren Nachbau bitte die Installationsquellen und Versionen ergänzen.

---

## Aufbau (How to Build)

### 1. Verkabelung

![Vorläufiger Anschlussplan für Guard und Alarm](hardware/wiring/wiring-overview.svg)

Die Grafik dokumentiert die im Code belegten Komponenten und die vorgesehene I²C-Topologie. Sie ist **kein verifizierter elektrischer Schaltplan**: Servoversorgung, Masse, Kabelbelegung und mechanische Befestigung müssen mit dem realen Aufbau abgeglichen werden. Bearbeitbare Diagrammquelle: [wiring-overview.mmd](hardware/wiring/wiring-overview.mmd).

| Einheit | Komponente | Anschluss |
|---|---|---|
| Guard | Servo-Signal | A1, PWM 50 Hz |
| Guard | Servo VCC / GND | Versorgung gemäss Servomodell; gemeinsame Signalmasse prüfen |
| Guard | Modulino Buttons | I²C / Qwiic |
| Guard | Modulino Pixels | I²C / Qwiic |
| Alarm | Modulino Movement | I²C / Qwiic |
| Alarm | Modulino Pixels | I²C / Qwiic |
| Alarm | Modulino Buzzer | I²C / Qwiic |
| Beide | Controller-Kommunikation | ESP-NOW, drahtlos |

Für die Nano-ESP32-I²C-Pins sind A4 (SDA) und A5 (SCL) die Standardzuordnung; die tatsächlichen Anschlüsse bzw. Adapter am Prototyp sind zu bestätigen. Die Qwiic-Module können am jeweiligen I²C-Bus verbunden werden. Servo nicht direkt aus einem GPIO speisen; geeignete Versorgung und gemeinsame Masse gemäss Bauteilen sicherstellen.

### 2. 3D-gedruckte Teile / Gehäuse

Die Figur besteht konzeptionell aus Eulenkörper und drehbarem Kopf. Die tatsächliche Fertigung und die Befestigung der Spielermodule sind noch zu ergänzen. Falls Teile gedruckt oder lasergeschnitten wurden, bitte die druckbaren Dateien, bearbeitbaren Modelle und Fertigungseinstellungen unter [3d-models](3d-models/) ablegen. Ansonsten den tatsächlichen Gehäuseaufbau mit Materialien und Fotos beschreiben.

### 3. Zusammenbau

Vorgesehene Reihenfolge, am realen Aufbau zu bestätigen:

1. Eulenkörper und Kopf vorbereiten, Servo sicher befestigen und Drehbereich ohne Blockierung testen.
2. Servosignal an A1 anschliessen und geeignete Versorgung gemäss tatsächlichem Servomodell bereitstellen.
3. Modulino Buttons und Pixels am Guard über I²C verbinden.
4. Pro Spielermodul Movement, Pixels und Buzzer mit dem jeweiligen Nano ESP32 verbinden.
5. Die Elektronik in Figur bzw. tragbaren Gehäusen sichern. Bewegliche Teile und Kabel so befestigen, dass keine Quetsch- oder Stolperstellen entstehen.
6. Die Programme gemäss folgendem Abschnitt hochladen. Komponenten einzeln prüfen und anschliessend eine komplette Spielrunde testen.

Montagefotos unter [docs/assets/images](docs/assets/images/) ergänzen.

### 4. Code auf die Mikrocontroller laden

1. Repository klonen: `git clone https://github.com/sandrolechenne/InfSem-1_Ziitiglaesae.git`. Für das private Repository ist Zugriff erforderlich.
2. VS Code öffnen und Nano ESP32 via USB anschliessen. Falls nötig passende MicroPython-Firmware installieren ([Installationsanleitung](https://docs.arduino.cc/micropython/first-steps/install-guide/)).
3. In der MicroPython-Erweiterung die benötigten Bibliotheken installieren: `modulino`, `micropython_utilities` und auf dem Guard zusätzlich `servo`. Bei nicht auffindbaren Paketen die tatsächlich verwendete Quelle aus der Entwicklungsumgebung übernehmen.
4. Auf den Guard den Inhalt von [Code/guard_controller/main.py](Code/guard_controller/main.py) als `main.py` im Wurzelverzeichnis des Boards speichern.
5. Auf jeden Alarm-Controller den Inhalt von [Code/alarm_controller/main.py](Code/alarm_controller/main.py) ebenfalls als `main.py` speichern. Alle Alarm-Controller verwenden dasselbe Programm.
6. Alarm-Controller und Guard einschalten bzw. neu starten. Eine manuelle MAC-Konfiguration ist nicht nötig: Der Guard sendet HELLO als Broadcast; die Controller registrieren sich mit ihrer MAC-Adresse.
7. Auf dem Guard die Anzahl gelber Pixel prüfen, Button A drücken und eine Runde testen. Mit C zurücksetzen.

Die Installationsanleitung wurde aus den vorhandenen Imports und Programmabläufen abgeleitet. Ein Test auf frisch eingerichteten Boards steht noch aus.

### 5. Konfiguration

| Einstellung | Datei | Wert | Bedeutung |
|---|---|---|---|
| `SERVO_PIN` | Guard | A1 | PWM-Signal |
| PWM-Frequenz | Guard | 50 Hz | Servoansteuerung |
| `Servo(pwm, 1600, 8250)` | Guard | 1600 / 8250 | Aktuelle Bibliotheksparameter; nicht ohne Kalibrierung ändern |
| `servo.goto()` | Guard | 0, 512, 1024 | Ausgangs-, Zwischen- und Endpositionen |
| Drehübergang | Guard | 2000 ms | Wartezeit an Zwischenposition |
| Stopp-Phase | Guard | 5000 ms | Zeit bis zum nächsten Umschalten |
| Zufallsintervall | Guard | 5–15 s | Bewegungsintervall, Timer um 2000 ms verkürzt für Drehübergang |
| `MOVEMENT_THRESHOLD` | Alarm | 0.20 | Schwelle für Beschleunigungsänderung |
| Messpause | Alarm | 100 ms | Pause zwischen Messungen; Laufzeit kann durch Kommunikation abweichen |
| `ACK_TIMEOUT_MS` | Beide | 120 ms | Wartefenster auf Bestätigung je Versuch |
| `MAX_ATTEMPTS` | Beide | 5 | Maximale Sendeversuche |
| `PIXEL_COUNT` | Guard | 8 | 1 Statuspixel und bis zu 7 Zählpixel |

---

## Codeübersicht (Code Overview)

Der Quellcode befindet sich derzeit in zwei getrennten Ordnern:

```text
Code/
├── guard_controller/
│   └── main.py
└── alarm_controller/
    └── main.py
```

- [Guard-Controller](Code/guard_controller/main.py): Lobby, Registrierung, Buttons, Servo, Phasenwechsel, Ausscheidensverwaltung, Gewinnerkennung und Reset.
- [Alarm-Controller](Code/alarm_controller/main.py): Registrierung, Bewegungserkennung, LED- und Tonfeedback, Ausscheidensmeldung, Gewinner- und Reset-Verarbeitung.

Die Kursvorlage verlangt `src/` mit einem Unterordner pro Board. Der aktuelle Code bleibt während der laufenden Entwicklung unter `Code/`, damit bestehende Upload- und Arbeitsabläufe nicht unterbrochen werden. Die einmalige Migration vor Abgabe ist unter [src/README.md](src/README.md) beschrieben.

### Programmablauf und Funktionsweise

**Guard-Controller:** Startet ESP-NOW, Servo und Modulino-Komponenten. In der Lobby sendet er alle 500 ms HELLO mit eigener MAC-Adresse. Eingehende CONNECTED-Meldungen ergänzen `connected_macs` und `active_macs`. `update_controller_pixels()` visualisiert die Anzahl registrierter Controller. Button A startet das Spiel; `toggle_guard()` wechselt die Spielphase und sendet den neuen Zustand. Bei TRIGGERED wird die entsprechende MAC aus `active_macs` entfernt. Bleibt genau eine Person übrig, wird die Runde beendet. Button C startet eine neue Lobby.

**Alarm-Controller:** Startet Bewegungssensor, Pixels, Buzzer und ESP-NOW. Beim HELLO registriert er sich und merkt sich die Guard-MAC. `handle_message()` verarbeitet die Spielbefehle. Während GUARD:ON misst `check_for_movement()` Änderungen der Beschleunigung. Bei einem Alarm wird `eliminated` gesetzt, die lokale Überwachung beendet, Licht und Ton ausgelöst und TRIGGERED an den Guard gemeldet.

**Bewegungserkennung:** Die Differenzen der Beschleunigungswerte zweier Messungen werden zu einem gemeinsamen Wert zusammengefasst:

```python
movement_strength = sqrt(
    (x - x_old) ** 2 +
    (y - y_old) ** 2 +
    (z - z_old) ** 2
)
```

Liegt der Wert über 0.20 und ist der Controller noch aktiv, wird der Alarm ausgelöst. Gemessen wird die Änderung der Beschleunigung, nicht die Position oder Distanz zur Eule. Die Sensorbefestigung und Messfrequenz beeinflussen die Empfindlichkeit.

### Kommunikation über ESP-NOW

Die Controller verwenden `ESPNowManager` und Broadcast-Nachrichten. Es ist keine manuelle Eingabe einzelner MAC-Adressen vorgesehen.

| Nachricht | Sender → Empfänger | Bedeutung |
|---|---|---|
| GUARD:HELLO:<MAC> | Guard → Alarm | Guard bekannt machen |
| GUARD:CONNECTED:<MAC> | Alarm → Guard | Controller registrieren |
| GUARD:START | Guard → Alarm | Spielstart |
| GUARD:ON / OFF | Guard → Alarm | Überwachung aktivieren / deaktivieren |
| GUARD:TRIGGERED:<MAC> | Alarm → Guard | Ausscheiden melden |
| GUARD:WINNER:<MAC> | Guard → Alarm | Gewinner identifizieren |
| GUARD:RESTART | Guard → Alarm | Zurück in Lobby |
| GUARD:MSG:<ID>:<Nutzlast> | Beide | Rahmen für bestätigte Übertragung |
| GUARD:ACK:<ID>:<MAC> | Beide | Empfang bestätigen |

`send_reliable()` erzeugt Nachrichten-IDs aus MAC und Sequenznummer, sendet die Nachricht und wartet auf Bestätigungen. Der Guard erwartet Bestätigungen der vorgesehenen Controller, der Alarm die des Guards. Bleiben Bestätigungen aus, folgen bis zu fünf Sendeversuche. Bereits verarbeitete IDs werden in einer Liste von bis zu 16 Einträgen gespeichert, um Duplikate zu erkennen. Während der Wartezeit empfangene andere Nachrichten werden für die spätere Verarbeitung zwischengespeichert.

```mermaid
sequenceDiagram
    participant G as Guard
    participant A as Alarm-Controller
    G-->>A: HELLO + Guard-MAC
    A-->>G: CONNECTED + Alarm-MAC
    G->>A: MSG mit GUARD ON
    A-->>G: ACK
    Note over A: Bewegung über Schwellwert
    A->>G: MSG mit TRIGGERED + MAC
    G-->>A: ACK
    Note over G: Aktive Controller auswerten
```

### Offene Punkte für den finalen Test

Die folgenden Punkte ergeben sich aus der statischen Codeanalyse und sind keine behaupteten Testergebnisse:

- **Gewinnregel:** Zielerreichung und letzte verbleibende Person unterscheiden sich; endgültige Regel festlegen. Auch den Fall testen, dass alle bzw. nur eine Person registriert sind.
- **LED-Anzeige:** GUARD:OFF ruft im Alarm `pixels.clear_all()` nach `set_game_status(GREEN)` auf. Ob das rote Ausscheidensfeedback dauerhaft sichtbar bleibt, muss geprüft werden. Der logische Status `eliminated` bleibt gesetzt.
- **Kommunikation:** `send_reliable()` meldet fehlende Bestätigungen, der Guard wertet den Rückgabewert bei Phasenwechseln jedoch nicht aus. Gleichzeitige Alarme, Reichweite, verlorene Nachrichten und Phasensynchronisation gezielt testen.
- **Reset:** `handle_message()` setzt `search_pixel_on` und `last_blink` ohne deren globale Deklaration; Blinkzustand nach RESTART prüfen.
- **Fairness:** Drehübergang und Freigabezeit, Sensorposition, kleine unabsichtliche Bewegungen und unterschiedliche Bewegungsmuster überprüfen.

Ein konkreter Prüfplan befindet sich in [docs/TESTPLAN.md](docs/TESTPLAN.md).

---

## Quellen und Lizenz (Credits & License)

- [Sebastian Romero – Physical Computing Documentation Template](https://github.com/sebromero/physical-computing-docs): Aufbau der Dokumentation.
- [Arduino – Modulino MicroPython](https://github.com/arduino/arduino-modulino-mpy): Bibliothek für die Modulino-Komponenten.
- [MicroPython](https://micropython.org/): Firmware und Standardmodule.
- Spielmechanische Inspiration: klassisches Kinderspiel Ziitigläsä / Red Light, Green Light und die Darstellung in Squid Game.

Quellen für die verwendeten Servo- und ESP-NOW-Hilfsbibliotheken sowie gegebenenfalls fremde Modelle noch ergänzen. Eine Projektlizenz wurde nicht festgelegt; die jeweiligen Lizenzen fremder Komponenten sind zu beachten.

---

## Feedback und Fragen (Feedback and Questions)

Fragen, Anregungen und Fehlerberichte können über [GitHub Issues](https://github.com/sandrolechenne/InfSem-1_Ziitiglaesae/issues) eingereicht werden, sofern Zugriff besteht.

Vor Abgabe bitte die [Abgabe-Checkliste](SUBMISSION_CHECKLIST.md) abarbeiten.
