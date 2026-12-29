# ViewPower für Home Assistant

Sensoren und Steuerungen für USV-Geräte unter **ViewPower** / **ViewPowerHTML** (HTTP-Port 15178).

Die Einrichtung verlangt **Benutzername** und **Passwort**. Werkseinstellungen laut Handbuch: Benutzer `Administrator`, Passwort `administrator`. Der Client meldet sich wie die ViewPower-Weboberfläche an, behält die Session und meldet sich bei `nologin` erneut an.

## Voraussetzungen

- Home Assistant 2026.12.0 oder neuer
- ViewPowerHTML mit angeschlossener USV (`isInitialized` → `SYSTEM_INITIALIZED`)
- Netzwerkzugriff auf `http://{host}:15178/ViewPower`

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
| Geplante Batterie-Selbsttests ausführen | aus | Opt-in: Batterie-Selbsttest automatisch im Intervall unten (Netz + `canBatteryTest`) |
| Intervall des Batterie-Selbsttests (Tage) | 30 | Nur wirksam, wenn geplante Selbsttests aktiviert sind (1–365) |
| Ping-Ziel für Betriebssystem-Abschaltzeit-Messung | (leer) | Optionaler Host für den Ping-Beobachter; auf Home Assistant OS leer lassen für die geführte Supervisor-Host-Log-Messung. Ohne Supervisor erforderlich |

## Unterstützt vs. nicht verfügbar

**Unterstützt:** Monitor (Spannung/Last/Batterie/Laufzeit), Bypass, Summer-Schalter, Lade-/Übertemperatur-Flags, Warnungsanzahl, USV-Ratings, Herunterfahrzeit und Schwelle schwache Batterie (lesen + schreiben), Sicherheitszuschlag, Select für angenommene OS-Dauer (feste Werte oder Messung), Sensor gemessene OS-Abschaltzeit, empfohlene Herunterfahrzeit / Restlaufzeitreserve, Batterie-Selbsttest Start/Stop (geplant opt-in), empfohlene Einstellungen übernehmen, Betriebssystem-Abschaltzeit messen (geführt über zeitgestempelte HassOS-Host-Logs, oder Ping ohne Supervisor), getestetes Gerät melden, Diagnostik-Download.

**Nicht verfügbar (keine Struts-API):** Befehlsdatei-Test, Laufzeitschätzung, Energie/CO₂, Connected Equipment, geplante Shutdowns.

## Plattformen

`sensor`, `binary_sensor`, `switch`, `number`, `select`, `button` — plus Domain-Dienste und Options-Flow.

## Aktionen

Alle Aktionen erwarten den Konfigurationseintrag (`entry_id`). Aufruf unter **Entwicklerwerkzeuge → Aktionen** oder aus Automationen. Nur Administratoren dürfen diese Dienste aufrufen. Die zugehörigen Buttons am Gerät stehen jedem zur Verfügung, der die ViewPower-Entitäten steuern darf.

| Aktion | Wirkung |
|---|---|
| `viewpower.apply_recommended_shutdown_settings` | Schreibt die berechnete Herunterfahrzeit und „USV nach OS-Abschaltung ausschalten“. Schreibt nichts, wenn die Empfehlung ein Problem meldet (z. B. Messung gewählt, aber noch kein Messwert). |
| `viewpower.start_os_shutdown_measurement` | Unter Home Assistant OS startet eine geführte Messung aus zeitgestempelten Host-Logs des vorherigen Boots. Ohne Supervisor ein Ping-Ziel setzen; der Ping läuft, bis das Ziel unerreichbar ist. Button: **Betriebssystem-Abschaltzeit messen**. |
| `viewpower.start_battery_test` / `viewpower.stop_battery_test` | Batterie-Selbsttest starten oder abbrechen. Geplante Läufe sind opt-in (siehe Optionen). |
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

## Datenaktualisierung

Der Coordinator fragt ViewPower alle **60 Sekunden** ab (Monitor, USV-Info, Shutdown-Einstellungen). Entitäten aktualisieren sich aus diesem Poll. Schreibvorgänge (Optionen, Number, Buttons, Dienste) gehen sofort an die USV und lösen danach einen Refresh aus.

## Anwendungsfälle

- USV-Status, Last und Batterie auf einem Dashboard beobachten.
- Benachrichtigung bei Batteriebetrieb oder niedriger Ladung.
- Messen, wie lange Home Assistant zum Herunterfahren braucht, und den Wert für die empfohlene Herunterfahrzeit nutzen.
- Empfohlene Shutdown-Einstellungen einmalig übernehmen oder Auto-Apply nach Prüfung aktivieren.
- Ein funktionierendes USV-Modell für die Geräteliste melden, ohne Home Assistant zu verlassen.

## Automationsbeispiele

Benachrichtigung bei Statuswechsel (Entity-IDs anpassen):

```yaml
alias: "ViewPower: Status"
triggers:
  - trigger: state
    entity_id: sensor.viewpower_ups_status
    not_to:
      - unavailable
      - unknown
actions:
  - action: notify.send_message
    target:
      entity_id: notify.my_device
    data:
      message: "USV-Status: {{ states('sensor.viewpower_ups_status') }}"
```

Benachrichtigung bei niedriger Batterieladung:

```yaml
alias: "ViewPower: Batterie niedrig"
triggers:
  - trigger: numeric_state
    entity_id: sensor.viewpower_battery_charge
    below: 25
actions:
  - action: notify.send_message
    target:
      entity_id: notify.my_device
    data:
      message: "USV-Batterieladung unter 25 Prozent."
```

`notify.my_device` und die Entity-IDs unter **Einstellungen → Geräte & Dienste → ViewPower → Entitäten** ersetzen.

## Fehlerbehebung

| Symptom | Ursache und Lösung |
|---|---|
| Anmeldung fehlgeschlagen / erneute Authentifizierung | Passwort in ViewPower geändert. Dialog zur erneuten Authentifizierung oder **Neu konfigurieren** nutzen. |
| Keine Verbindung / nicht initialisiert | Host, Port `15178`, Pfad `/ViewPower` prüfen. URL vom Home-Assistant-Host im Browser öffnen. ViewPower muss `SYSTEM_INITIALIZED` melden. |
| Gemessene OS-Abschaltzeit bleibt leer | Auf Home Assistant OS **Betriebssystem-Abschaltzeit messen** ausführen und den geführten Neustart abschließen. Ohne Supervisor zuerst ein Ping-Ziel setzen. Dann **Aus Messung** wählen. |
| Auto-Apply macht nichts | Standardmäßig aus. Option/Schalter aktivieren oder `apply_recommended_shutdown_settings` aufrufen. Bei Problemmeldung der Empfehlung wird nichts geschrieben. |
| Diagnosesensoren fehlen | Viele sind standardmäßig deaktiviert — unter den Entity-Einstellungen aktivieren. |

Diagnostik unter **Einstellungen → Geräte & Dienste → ViewPower → Diagnostik herunterladen** (Zugangsdaten redigiert).

## Entfernen

1. **Einstellungen → Geräte & Dienste**, **ViewPower** wählen.
2. Drei-Punkte-Menü des Eintrags → **Löschen**.

Home Assistant entfernt Gerät und Entitäten. ViewPower-Software und USV bleiben unverändert.

## Lizenz

Apache License 2.0, siehe [LICENSE](LICENSE).
