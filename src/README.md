# Quellcode – Zielstruktur gemäss Kursvorlage

Der aktuelle Code liegt unter [Code/](../Code/). Er bleibt während der laufenden Entwicklung unverändert am bisherigen Ort. Vor Abgabe einmalig die Verzeichnisse verschieben (nicht kopieren, damit keine konkurrierenden Codeversionen entstehen):

```sh
git mv Code/guard_controller src/guard_controller
git mv Code/alarm_controller src/alarm_controller
```

Danach die Links im Haupt-README, die Upload-Pfade und die Abgabe-Checkliste anpassen und die Programme erneut testen. Pro Board ist der jeweilige Einstiegspunkt als `main.py` hochzuladen.
