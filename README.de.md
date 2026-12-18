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
| Angenommene Herunterfahrdauer des Betriebssystems | 3 Min. | Basis der Empfehlung; **Aus Messung** nutzt einen Messwert |
| Sicherheitszuschlag | 3 Min. | Addiert zur Betriebssystem-Dauer |
| USV nach dem Herunterfahren des Betriebssystems abschalten | an | Entspricht `batModeShutdownUps` |
| Einstellungen automatisch schreiben | aus | Empfehlung bei Abweichung je Poll schreiben |
| Ping-Ziel für Betriebssystem-Abschaltzeit-Messung | (leer) | Optionaler Host für den Ping-Beobachter; leer lassen für geführte/HassOS-Messung |

## Unterstützt vs. nicht verfügbar

**Unterstützt:** Monitor (Spannung/Last/Batterie/Laufzeit), Bypass, Summer-Schalter, Lade-/Übertemperatur-Flags, Warnungsanzahl, USV-Ratings, Herunterfahrzeit und Schwelle schwache Batterie (lesen + schreiben), Sicherheitszuschlag, Select für angenommene OS-Dauer (feste Werte oder Messung), Sensor gemessene OS-Abschaltzeit, empfohlene Herunterfahrzeit / Restlaufzeitreserve, Batterie-Selbsttest Start/Stop, empfohlene Einstellungen übernehmen, Betriebssystem-Abschaltzeit messen (geführt, HassOS-Host-Logs oder optionaler Ping), getestetes Gerät melden, Diagnostik-Download.

**Nicht verfügbar (keine Struts-API):** Befehlsdatei-Test, Laufzeitschätzung, Energie/CO₂, Connected Equipment, geplante Shutdowns.

## Plattformen

`sensor`, `binary_sensor`, `switch`, `number`, `select`, `button` — plus Domain-Dienste und Options-Flow.

## Aktionen

| Aktion | Wirkung |
|---|---|
| `viewpower.apply_recommended_shutdown_settings` | Schreibt die berechnete Herunterfahrzeit und „USV nach OS-Abschaltung ausschalten“. Schreibt nichts, wenn die Empfehlung ein Problem meldet (z. B. Messung gewählt, aber noch kein Messwert). |
| `viewpower.start_os_shutdown_measurement` | Startet eine geführte Betriebssystem-Abschaltzeit-Messung oder pinged das konfigurierte Ziel bis unerreichbar. Unter Home Assistant OS werden Host-Logs des vorherigen Boots genutzt, wenn verfügbar. Button: **Betriebssystem-Abschaltzeit messen**. |
| `viewpower.start_battery_test` / `viewpower.stop_battery_test` | Batterie-Selbsttest starten oder abbrechen. |
| `viewpower.report_tested_device` | Erzeugt eine Benachrichtigung mit vorausgefülltem GitHub-Issue-Formular für die Geräteliste. Es wird nichts automatisch hochgeladen. Button: **Getestetes Gerät melden**. |

## Installation

1. In HACS nach **ViewPower** suchen und aus dem Standardkatalog installieren.
2. Home Assistant neu starten.
3. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** **ViewPower** wählen.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=viewpower)

Falls die Integration noch nicht gelistet ist (oder du dieses Repo bevorzugst), füge dieses Repository in HACS als benutzerdefiniertes Repository hinzu (Kategorie: Integration), installiere dann **ViewPower** und starte neu.

## Unterstützte Geräte

<!-- supported-devices:start -->
USV-Geräte, die über **ViewPower** verwaltet werden.

| Hersteller | Modell | Agent-Version | USV-Firmware | Hardware | Ergebnis | Hinweise |
|---|---|---|---|---|---|---|

Weitere funktionierende Modelle bitte über das Issue-Formular **Tested device** melden. Neue Meldungen werden automatisch in diese Liste übernommen.
<!-- supported-devices:end -->
