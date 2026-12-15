# ViewPower für Home Assistant

Sensoren und Steuerungen für USV-Geräte unter **ViewPower** / **ViewPowerHTML** (HTTP-Port 15178).

Die Einrichtung verlangt **Benutzername** und **Passwort**. Werkseinstellungen laut Handbuch: Benutzer `Administrator`, Passwort `administrator`. Der Client meldet sich wie die ViewPower-Weboberfläche an, behält die Session und meldet sich bei `nologin` erneut an.

## Konfiguration

| Feld | Standard |
|---|---|
| Host | Hostname, IP oder ViewPower-URL (Schema/Pfad werden entfernt) |
| Port | `15178` |
| URL-Pfad | `/ViewPower` |
| Benutzername | `Administrator` |
| Passwort | `administrator` |

### Optionen

| Option | Standard | Zweck |
|---|---|---|
| Angenommene Herunterfahrdauer des Betriebssystems | 3 Min. | Basis der Empfehlung |
| Sicherheitszuschlag | 3 Min. | Addiert zur Betriebssystem-Dauer |
| USV nach dem Herunterfahren des Betriebssystems abschalten | an | Entspricht `batModeShutdownUps` |
| Einstellungen automatisch schreiben | aus | Empfehlung bei Abweichung je Poll schreiben |

## Unterstützt vs. nicht verfügbar

**Unterstützt:** Monitor (Spannung/Last/Batterie/Laufzeit), Bypass, Summer-Schalter, Lade-/Übertemperatur-Flags, Warnungsanzahl, USV-Ratings, Herunterfahrzeit und Schwelle schwache Batterie (lesen + schreiben), Sicherheitszuschlag, empfohlene Herunterfahrzeit / Restlaufzeitreserve, Batterie-Selbsttest Start/Stop, empfohlene Einstellungen übernehmen, Diagnostik-Download.

**Nicht verfügbar (keine Struts-API):** Befehlsdatei-Test, Laufzeitschätzung, Energie/CO₂, Connected Equipment, geplante Shutdowns, Ping-Messung der Betriebssystem-Herunterfahrdauer.

## Plattformen

`sensor`, `binary_sensor`, `switch`, `number`, `button` — plus Domain-Dienste und Options-Flow.
