# ViewPower für Home Assistant

Sensoren und Steuerungen für USV-Geräte unter **ViewPower** / **ViewPowerHTML** (HTTP-Port 15178).

Die Einrichtung verlangt **Benutzername** und **Passwort**. Werksdefaults laut Handbuch: Benutzer `Administrator`, Passwort `administrator`. Der Client meldet sich wie die ViewPower-Weboberfläche an, behält die Session und meldet sich bei `nologin` erneut an.

## Konfiguration

| Feld | Standard |
|---|---|
| Host | — |
| Port | `15178` |
| URL-Pfad | `/ViewPower` |
| Benutzername | `Administrator` |
| Passwort | `administrator` |

### Optionen

| Option | Standard | Zweck |
|---|---|---|
| Angenommene OS-Herunterfahrdauer | 3 Min. | Basis der Empfehlung |
| Sicherheitsmarge | 3 Min. | Addiert zur OS-Dauer |
| USV nach OS-Shutdown abschalten | an | Entspricht `batModeShutdownUps` |
| Einstellungen automatisch schreiben | aus | Empfehlung bei Abweichung je Poll schreiben |

## Unterstützt vs. nicht verfügbar

**Unterstützt:** Monitor (Spannung/Last/Batterie/Laufzeit), Bypass, Summer-Schalter, Lade-/Übertemperatur-Flags, Warnungsanzahl, USV-Ratings, Herunterfahrzeit und Low-Battery-Schwelle (lesen + schreiben), Sicherheitsmarge-Number, empfohlene Herunterfahrzeit / Batteriereserve, Batterietest Start/Stop, empfohlene Einstellungen anwenden, Diagnostik-Download.

**Nicht verfügbar (keine Struts-API):** Command-File-Test, Laufzeitschätzung, Energie/CO₂, Connected Equipment, geplante Shutdowns, OS-Shutdown-Ping-Messung.

## Plattformen

`sensor`, `binary_sensor`, `switch`, `number`, `button` — plus Domain-Dienste und Options-Flow.
