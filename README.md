# Star Citizen // Touch Panel (v4) & WebSocket Bridge

Ein anpassbares, responsives **MFD-Touch-Panel (HTML5)** für Tablets und Zweitbildschirme in Kombination mit einer **Windows WebSocket-Bridge (`sc_bridge.py`)**, die echte DirectX/Scan-Code-Tastatureingaben an Star Citizen sendet.

---

## Features

### Touch Panel (`star_citizen_touch_panel_v4.html`)
* **4 Hersteller-Themes:** Aegis (Blau), Drake (Amber), Anvil (Grün), Origin (Weiß/Blau) – inklusive editierbarem Schiffs-/Profilnamen.
* **5 MFD-Tabs:**
  * **FLUG & SCHIFF:** Energie, Triebwerke, Schilde, Waffen, Landegestell, VTOL, Türen, Licht, Cruise Control, Speed Limiter, SCM/NAV, Quantum-Antrieb, ATC, Aussteigen, Auto-Landung.
  * **KAMPF & SCHUTZ:** Gegenmaßnahmen (Decoy/Noise), Raketen-Modus, Zielerfassung, sicherheitskritische **1,5s Hold-to-Confirm**-Buttons (Schleudersitz, Selbstzerstörung) sowie ein **interaktives 4-Quadranten-Schild-SVG**.
  * **ENERGIE & TOOLS:** Interaktives **Energie-Dreieck** mit Slidern und Presets (Ausgeglichen, Kampf, Schild, Flucht) sowie Scanner-, Mining- & Salvage-Steuerung.
  * **COMMS & SYSTEM:** MobiGlas, Starmap, ATC, Chat, VoIP, Kameras und Makros/Sequenzen.
  * **KONFIG:** WebSocket-Verbindung, Layout Export/Import (JSON), Tastatur- & Haptik-Einstellungen.
* **Editiermodus (EDIT):** Jede Taste (Label, Keybind, Command-ID, Typ: Toggle/Momentary/Hold, Farbe) lässt sich direkt im Browser anpassen und wird im `localStorage` gespeichert.
* **Aktive-Tasten-Leiste & Live-Monitor:** Zeigt dauerhaft alle aktiven Toggles sowie die zuletzt gedrückte/gesendete Taste an.
* **Android-Haptik & Cockpit-SFX:** Integrierte Web Audio API Soundeffekte und kalibrierte Vibration API-Profile (u. a. optimiert für ERM-Motoren wie beim Lenovo Tab M9).
* **Tastatur-Steuerung & QWERTZ-Support:** Unterstützt physische Tastaturen (Modi: *Steuern*, *Nur hervorheben*, *Aus*), Tap-vs-Hold-Erkennung sowie Links-/Rechts-Modifier (`LALT`/`RALT`, `LCTRL`/`RCTRL`, `LSHIFT`/`RSHIFT`).

### Python WebSocket Bridge (`sc_bridge.py`)
* **Echte Scan-Codes (Win32 `SendInput`):** Wandelt Virtual-Key-Codes über `MapVirtualKeyW` layoutgerecht (inkl. QWERTZ `Y`/`Z`) in Hardware-Scan-Codes um, damit Star Citizen die Eingaben zuverlässig erkennt.
* **Konfigurierbare Haltedauer (`hold_ms`):** Verhindert, dass das Spiel zu kurze 0-ms-Tastendrücke ignoriert (Sicherheitslimit über `MAX_HOLD_MS`).
* **Testmodus (`DRY_RUN`):** Ermöglicht das gefahrlose Testen im Terminal ohne echte Tastatureingaben.
* **Optionaler Zugriffsschutz:** Unterstützt ein optionales Token (`?token=...` oder im JSON-Payload).
* **Sauberes Key-Tracking:** Referenzzählung für gehaltene Tasten verhindert hängende Tasten bei Verbindungsabbruch.

---

## Voraussetzungen

* **PC (Windows 10/11)** für `sc_bridge.py` (Win32 API wird für echte Tasteneingaben benötigt; auf anderen Systemen startet das Skript automatisch im `DRY_RUN`-Modus).
* **Python 3.10+**
* Python-Paket `websockets`
* Ein moderner Browser (Chrome/Edge/Firefox) auf dem PC oder einem Tablet im selben lokalen Netzwerk.

---

## Installation & Start

### 1. Repository herunterladen
```bash
git clone https://github.com/DEIN-BENUTZERNAME/DEIN-REPOSITORY.git
cd DEIN-REPOSITORY
```

### 2. Abhängigkeiten installieren
```bash
pip install websockets
```

### 3. Bridge starten (`sc_bridge.py`)
Öffne ein Terminal im Projektordner (**bei Bedarf als Administrator**, falls Star Citizen Eingaben eines normalen Benutzerkontos blockiert):

```bash
python sc_bridge.py
```

Standardmäßig lauscht die Bridge auf:
```text
ws://0.0.0.0:8765
```

> **Tipp:** Setze in `sc_bridge.py` zunächst `DRY_RUN = True`, um zu prüfen, ob die Befehle vom Tablet/Browser sauber ankommen, bevor du auf `DRY_RUN = False` umschaltest.

### 4. Touch Panel öffnen
* **Lokal auf demselben PC:** Öffne `star_citizen_touch_panel_v4.html` direkt im Browser und verbinde dich im Tab **KONFIG** mit `ws://localhost:8765`.
* **Auf einem Tablet (Android/iPad) im WLAN:**
  1. Finde die lokale IP-Adresse deines PCs heraus (z. B. mit `ipconfig` → `192.168.178.XX`).
  2. Starte optional einen einfachen lokalen Webserver im Projektordner (empfohlen für Android-Haptik/Vibration API):
     ```bash
     python -m http.server 8080
     ```
  3. Öffne auf dem Tablet `http://192.168.178.XX:8080/star_citizen_touch_panel_v4.html`.
  4. Stelle im Tab **KONFIG** die WebSocket-URL auf `ws://192.168.178.XX:8765` und tippe auf **VERBINDEN**.
  5. Erlaube ggf. Port `8765` (und `8080`) in der Windows-Firewall für das **private Netzwerk**.

---

## Konfiguration (`sc_bridge.py`)

Die wichtigsten Einstellungen findest du direkt am Anfang der Datei:

| Variable | Standard | Beschreibung |
| :--- | :--- | :--- |
| `HOST` | `"0.0.0.0"` | `"127.0.0.1"`, falls nur lokal auf demselben PC genutzt. |
| `PORT` | `8765` | WebSocket-Port der Bridge. |
| `TOKEN` | `""` | Optionales Passwort-Token (leer = kein Token erforderlich). |
| `DEFAULT_HOLD_MS` | `150` | Standard-Haltedauer in Millisekunden. |
| `MAX_HOLD_MS` | `5000` | Sicherheitslimit gegen hängende Tasten. |
| `DRY_RUN` | `False` | `True` = nur im Terminal loggen, `False` = echte Eingaben senden. |

Über `ACTION_MAP` kannst du Aktionsnamen direkt auf Tastenkombinationen und Haltedauern mappen (z. B. `"quantum": ("b", 600)`).

---

## Hinweis zur Kompatibilität (HTML ↔ Bridge)

Die in `star_citizen_touch_panel_v4.html` integrierte **Demo-Bridge im Tab KONFIG** und die eigenständige `sc_bridge.py` arbeiten mit leicht unterschiedlichen JSON-Schlüsseln:
* `sc_bridge.py` erwartet z. B.:
  ```json
  { "action": "landing_gear", "keys": "n", "hold_ms": 150 }
  ```
* Das Touch Panel sendet standardmäßig u. a.:
  ```json
  { "action": "key", "id": "gear", "label": "Landegestell", "key": "N", "type": "toggle", "state": true }
  ```

Für eine direkte Verbindung zwischen `star_citizen_touch_panel_v4.html` und `sc_bridge.py` kannst du entweder die `ACTION_MAP` bzw. den JSON-Parser in `sc_bridge.py` an die `id`/`key`-Felder des Panels anpassen oder das im Tab **KONFIG** angezeigte Python-Snippet verwenden.

---

## Tastatur-Shortcuts im Panel

* **CTRL + 1–5:** Zwischen den Tabs wechseln
* **NUM 2 / 4 / 6 / 8:** Schild-Quadranten fokussieren
* **NUM 5:** Schilde ausgleichen
* **F5 / F6 / F7:** Energie (Waffen / Antriebe / Schilde) erhöhen
* **F8:** Energie ausgleichen
* **ESC:** Modals oder Editiermodus schließen

---

## Lizenz & Hinweis

Dieses Projekt ist ein unabhängiges Community-Tool und steht in keiner Verbindung zu Cloud Imperium Games (CIG) oder Roberts Space Industries (RSI).  
Die vordefinierten Tastenbelegungen sind Beispiele für die Star Citizen Standardbelegung und können im **EDIT-Modus** frei angepasst werden.
