# 🚀 Star Citizen // Touch Panel (MFD v4.3)

Ein browserbasiertes, touch-optimiertes Multi-Function-Display (MFD) für **Star Citizen** – mit optionaler **bidirektionaler Python-WebSocket-Bridge**, um Befehle vom Tablet/Browser an den Spiel-PC zu senden und physische Tastatureingaben live im Panel zu spiegeln.

---

## ✨ Features

* **4 Hersteller-Themes:** Aegis, Drake, Anvil & Origin (umschaltbar im Header)
* **5 MFD-Bereiche (Tabs):**
  * **FLUG & SCHIFF:** Energie/Systeme, Flugsteuerung, VTOL, Landegestell, Quantum, ATC, Auto-Landung
  * **KAMPF & SCHUTZ:** Gegenmaßnahmen, Raketen, Zielerfassung, sicherheitskritische **1,5s Hold-to-Confirm**-Buttons (Schleudersitz, Selbstzerstörung) sowie ein **interaktives 4-Quadranten-Schild-SVG**
  * **ENERGIE & TOOLS:** Interaktives **Energie-Dreieck (100% Summe)** mit Slidern & Presets (`AUSGEGLICHEN`, `KAMPF`, `SCHILD`, `FLUCHT`), Radar-Ping, Mining & Salvage
  * **COMMS & SYSTEM:** MobiGlas, Starmap, Comms/ATC, Kamera, Chat & Makros
  * **KONFIG:** WebSocket-Bridge, Tastatur-Modus, Haptik-Profil, Layout-Export/-Import (JSON)
* **Aktive-Tasten-Leiste & Live-Input:** Zeigt alle aktiven Toggle-Buttons als klickbare Chips, live gedrückte Tasten und ein Übersichts-Modal zum gezielten Ausschalten.
* **Editierbares Layout:** Im **EDIT**-Modus lassen sich Bezeichnung, Taste (inkl. **„AUFNEHMEN“-Funktion**), Command-ID, Aktionstyp und Farbe jedes Buttons anpassen. Änderungen werden automatisch im `localStorage` gespeichert.
* **Tastatur-Modi:** Umschaltbar zwischen `STEUERN` (Toggles, Tap & Hold), `HERVORHEBEN` (nur live anzeigen) und `AUS` – inkl. QWERTZ (`Y`/`Z`), Links/Rechts-Modifier (`LALT`/`RALT`/`AltGr`) und `CTRL+1–5` Tab-Wechsel.
* **Sound & Haptik:** Taktile Web-Audio-SFX sowie konfigurierbare Android-Vibration (Vibration API, abgestimmt auf u. a. Lenovo Tab M9 ERM-Motor).

---

## 📁 Dateien im Repository

| Datei | Beschreibung |
| :--- | :--- |
| `star_citizen_touch_panel_v4_3.html` | Eigenständige Web-App (HTML, Tailwind CDN, CSS & JS in einer Datei) |
| `sc_bridge_2.py` | Bidirektionale Python-WebSocket-Bridge (`websockets`, `keyboard`, `pydirectinput`) |

---

## 🛠️ Voraussetzungen

* **Python 3.9+** auf dem Spiel-PC
* Abhängigkeiten installieren:
  ```bash
  pip install websockets keyboard pydirectinput
  ```
* **Hinweis für Windows:** Starte die Eingabeaufforderung/PowerShell **als Administrator**, damit globale Tastaturerkennung und Eingaben in Spielen funktionieren.

---

## 🚀 Schnellstart

### 1. Bridge auf dem Spiel-PC starten
```bash
python sc_bridge_2.py
```
Die Bridge lauscht auf `ws://0.0.0.0:8765` (Port `8765`).

### 2. Touch Panel öffnen
* **Lokal auf demselben PC:** `star_citizen_touch_panel_v4_3.html` im Browser öffnen.
* **Auf einem Tablet im WLAN:** Einen kleinen HTTP-Server im Projektordner starten, damit Browser-APIs (wie WebSocket & Android-Vibration) zuverlässig arbeiten:
  ```bash
  python -m http.server 8080
  ```
  Dann auf dem Tablet im Browser `http://<PC-IP>:8080/star_citizen_touch_panel_v4_3.html` öffnen *(IP-Adresse am PC via `ipconfig` ermitteln)*.

### 3. Verbinden
1. Im Panel unten auf **KONFIG** wechseln.
2. WebSocket-URL eintragen:
   * Lokal: `ws://localhost:8765`
   * Tablet im WLAN: `ws://<PC-IP>:8765`
3. Auf **VERBINDEN** tippen. Das Status-Badge oben links wechselt von `DEMO` auf **`WS CONNECTED`**.
4. *(Nur bei Tablet-Nutzung)* In der Windows Defender Firewall ggf. **TCP-Port `8765` (eingehend)** im privaten Netzwerk freigeben.

---

## ⌨️ Eingebaute Tastatur-Shortcuts

| Taste(n) | Funktion |
| :--- | :--- |
| `CTRL + 1` bis `5` | Tab wechseln (`FLUG`, `KAMPF`, `ENERGIE`, `COMMS`, `KONFIG`) |
| `ESC` | Modals oder Bearbeitungsmodus schließen |
| `NUM 2 / 4 / 6 / 8` | Schild-Fokus auf Heck / Backbord / Steuerbord / Bug |
| `NUM 5` | Schilde ausgleichen / Reset |
| `F5 / F6 / F7` | Energie erhöhen: Waffen / Antriebe / Schilde |
| `F8` | Energie-Preset „Ausgeglichen“ |

---

## ⚠️ Wichtige Hinweise zur aktuellen Bridge (`sc_bridge_2.py`)

* **`SEND_TO_GAME = True`** ist in `sc_bridge_2.py` bereits aktiviert.
* Die einfache Weiterleitung `pydirectinput.press(key.lower())` funktioniert zuverlässig für **Einzeltasten** (z. B. `U`, `I`, `N`, `K`, `L`, `H`, `J`).
* **Kombinationen & Spezialwerte** wie `RALT+N`, `B (HOLD)`, `NUM 8`, Maustasten (`LMB`/`RMB`/`MMB`), `MACRO:...` oder der Sammelwert `F5/F6/F7` erfordern ein Mapping/Parsing in Python, da `pydirectinput.press()` sie nicht als einzelne Taste kennt.
* **Anti-Loop-Schutz:** Die Bridge blockiert Echos über `suppressed_keys` (150 ms). Im Panel sollte die Option *„Lokale Tastatur auch an WebSocket senden“* auf dem Spiel-PC **ausgeschaltet** bleiben.
* **Keybindings:** Alle Tasten-Labels im Panel sind editierbare Beispiele für die Standardbelegung von Star Citizen und können im **EDIT**-Modus frei angepasst werden.

---

## 📲 Haptik-Tipp (Android / Lenovo Tab M9)

* Über `http://<PC-IP>:8080` im **Chrome-Browser** öffnen (nicht über Dateimanager-Vorschauen).
* In Android unter *Töne & Vibration* sicherstellen, dass Berührungsvibration aktiv ist und weder Energiesparmodus noch *Bitte nicht stören* blockieren.
* In **KONFIG → HAPTIK & ANDROID** ist das Profil **`Standard (ERM · Lenovo Tab M9)`** voreingestellt und kann direkt über die Test-Buttons geprüft werden.

---

## 📤 Layout sichern & teilen

Unter **KONFIG → LAYOUT EXPORT / IMPORT** lässt sich die komplette Konfiguration (Buttons, Schiffsname, Theme, Energie/Schilde, Haptik- & Tastatur-Einstellungen) als `.json` exportieren, kopieren und wieder importieren.

---

## Lizenz & Hinweis

Dieses Projekt ist ein unabhängiges Community-Tool und steht in keiner Verbindung zu Cloud Imperium Games (CIG) oder Roberts Space Industries (RSI).  
Die vordefinierten Tastenbelegungen sind Beispiele für die Star Citizen Standardbelegung und können im **EDIT-Modus** frei angepasst werden.
