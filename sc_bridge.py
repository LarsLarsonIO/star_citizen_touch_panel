import asyncio
import ctypes
from ctypes import wintypes
import json
import logging
import sys
from urllib.parse import parse_qs, urlparse

import websockets

# ================= KONFIGURATION =================
HOST = "0.0.0.0"          # "127.0.0.1", falls nur auf demselben PC genutzt
PORT = 8765
TOKEN = ""                # Optional: z. B. "cockpit42" (als ?token=... oder im JSON senden)
DEFAULT_HOLD_MS = 150     # Star Citizen ignoriert 0-ms-Tastendrücke häufig
MAX_HOLD_MS = 5000        # Sicherheitslimit gegen hängende Tasten
DRY_RUN = False            # Zum Testen True lassen; fürs Spielen auf False stellen!

# Zuordnung für Aktionsnamen (anpassen, falls deine HTML-Datei eigene IDs sendet)
ACTION_MAP = {
    "power_toggle":  ("u", 150),
    "engines":       ("i", 150),
    "shields":       ("o", 150),
    "weapons":       ("p", 150),
    "landing_gear":  ("n", 150),
    "atc_hail":      ("lalt+n", 150),
    "vtol":          ("k", 150),
    "lights":        ("l", 150),
    "quantum":       ("b", 600),
    "exit_seat":     ("y", 800),
    "mobiglas":      ("f1", 150),
    "starmap":       ("f2", 150),
    "comms":         ("f11", 150),
    "camera":        ("f4", 150),
    "chat":          ("f12", 150),
    "scan_ping":     ("tab", 300),
    "decoy":         ("h", 150),
    "noise":         ("j", 150),
    "eject":         ("ralt+y", 800),
    "self_destruct": ("ralt+backspace", 800),
}
# =================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("sc_bridge")

# Windows Virtual-Key-Codes (werden unten per MapVirtualKeyW layoutgerecht umgewandelt)
VK_CODES = {
    "backspace": 0x08, "bs": 0x08,
    "tab": 0x09,
    "enter": 0x0D, "return": 0x0D,
    "shift": 0xA0, "lshift": 0xA0, "rshift": 0xA1,
    "ctrl": 0xA2, "control": 0xA2, "lctrl": 0xA2, "rctrl": 0xA3,
    "alt": 0xA4, "lalt": 0xA4, "ralt": 0xA5,
    "esc": 0x1B, "escape": 0x1B,
    "space": 0x20, "spacebar": 0x20,
    "pageup": 0x21, "pgup": 0x21,
    "pagedown": 0x22, "pgdn": 0x22,
    "end": 0x23, "home": 0x24,
    "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "printscreen": 0x2C, "prtsc": 0x2C, "snapshot": 0x2C,
    "insert": 0x2D, "ins": 0x2D,
    "delete": 0x2E, "del": 0x2E,
    "num_mul": 0x6A, "num_add": 0x6B, "num_sub": 0x6D,
    "num_dec": 0x6E, "num_div": 0x6F,
}
for _c in "abcdefghijklmnopqrstuvwxyz":
    VK_CODES[_c] = ord(_c.upper())
for _d in "0123456789":
    VK_CODES[_d] = ord(_d)
    VK_CODES[f"num{_d}"] = 0x60 + int(_d)
    VK_CODES[f"numpad{_d}"] = 0x60 + int(_d)
for _i in range(1, 13):
    VK_CODES[f"f{_i}"] = 0x6F + _i

EXTENDED_VKS = {
    0xA3, 0xA5,                      # rctrl, ralt
    0x21, 0x22, 0x23, 0x24,          # pgup, pgdn, end, home
    0x25, 0x26, 0x27, 0x28,          # Pfeiltasten
    0x2C, 0x2D, 0x2E,                # prtsc, ins, del
    0x6F,                            # num_div
}

# Win32 SendInput-Strukturen (vollständige Union für korrekte 64-Bit-Größe = 40 Bytes)
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("_u",)
    _fields_ = [("type", wintypes.DWORD), ("_u", _INPUT_UNION)]


if sys.platform == "win32":
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
    user32.SendInput.restype = wintypes.UINT
    user32.MapVirtualKeyW.argtypes = (wintypes.UINT, wintypes.UINT)
    user32.MapVirtualKeyW.restype = wintypes.UINT
else:
    user32 = None
    if not DRY_RUN:
        log.warning("Kein Windows erkannt – schalte auf DRY_RUN um.")
        DRY_RUN = True


def send_scancode_event(key_name: str, key_up: bool) -> bool:
    vk = VK_CODES.get(key_name)
    if vk is None:
        log.warning("Unbekannte Taste ignoriert: %r", key_name)
        return False

    if DRY_RUN or user32 is None:
        log.info("[DRY_RUN] %s %s (vk=0x%02X)", "UP  " if key_up else "DOWN", key_name, vk)
        return True

    scancode = user32.MapVirtualKeyW(vk, 0)  # löst z. B. Y/Z gemäß QWERTZ auf
    if scancode == 0:
        log.warning("Kein Scan-Code für %r (vk=0x%02X)", key_name, vk)
        return False

    flags = KEYEVENTF_SCANCODE
    if vk in EXTENDED_VKS:
        flags |= KEYEVENTF_EXTENDEDKEY
    if key_up:
        flags |= KEYEVENTF_KEYUP

    inp = INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(0, scancode, flags, 0, 0))
    sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
    if sent != 1:
        log.error("SendInput fehlgeschlagen (err=%s) – Admin-Rechte prüfen.", ctypes.get_last_error())
        return False
    return True


_held_counts: dict[str, int] = {}


def key_down_ref(k: str) -> bool:
    cnt = _held_counts.get(k, 0)
    if cnt == 0 and not send_scancode_event(k, key_up=False):
        return False
    _held_counts[k] = cnt + 1
    return True


def key_up_ref(k: str) -> None:
    cnt = _held_counts.get(k, 0)
    if cnt <= 0:
        return
    if cnt == 1:
        _held_counts.pop(k, None)
        send_scancode_event(k, key_up=True)
    else:
        _held_counts[k] = cnt - 1


KEY_ALIASES = {
    "control": "ctrl",
    "arrowleft": "left", "arrowright": "right",
    "arrowup": "up", "arrowdown": "down",
    " ": "space",
}


def normalize_combo(raw) -> list[str]:
    if isinstance(raw, list):
        parts = [str(x).strip().lower() for x in raw if str(x).strip()]
    elif isinstance(raw, str):
        parts = [p.strip().lower() for p in raw.replace(" ", "").split("+") if p.strip()]
    else:
        return []
    return [KEY_ALIASES.get(p, p) for p in parts]


def clamp_hold(val) -> int:
    try:
        ms = int(val)
    except (TypeError, ValueError):
        return DEFAULT_HOLD_MS
    return max(20, min(ms, MAX_HOLD_MS))


async def press_combo(keys: list[str], hold_ms: int) -> None:
    pressed: list[str] = []
    try:
        for k in keys:
            if not key_down_ref(k):
                return
            pressed.append(k)
            if len(keys) > 1:
                await asyncio.sleep(0.025)
        await asyncio.sleep(hold_ms / 1000.0)
    finally:
        for k in reversed(pressed):
            key_up_ref(k)


def check_token(websocket, msg: dict) -> bool:
    if not TOKEN:
        return True
    req = getattr(websocket, "request", None)
    if req is not None:
        qs = parse_qs(urlparse(req.path).query)
        if qs.get("token", [""])[0] == TOKEN:
            return True
    return msg.get("token") == TOKEN


async def handler(websocket):
    peer = websocket.remote_address
    log.info("Client verbunden: %s", peer)
    conn_held: set[str] = set()
    active_tasks: set[asyncio.Task] = set()

    try:
        async for raw in websocket:
            log.info("Empfangen von %s: %s", peer, raw)
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send(json.dumps({"ok": False, "error": "invalid_json"}))
                continue

            if not isinstance(msg, dict):
                await websocket.send(json.dumps({"ok": False, "error": "expected_object"}))
                continue

            if not check_token(websocket, msg):
                await websocket.send(json.dumps({"ok": False, "error": "unauthorized"}))
                continue

            msg_type = str(msg.get("type", "press")).lower()
            if msg_type == "ping":
                await websocket.send(json.dumps({"ok": True, "type": "pong"}))
                continue

            action_name = msg.get("action") or msg.get("id") or msg.get("cmd")
            hold_val = msg.get("hold_ms", msg.get("duration", msg.get("hold")))
            raw_keys = msg.get("keys") or msg.get("combo") or msg.get("key")

            if raw_keys is None and isinstance(action_name, str) and action_name in ACTION_MAP:
                mapped_combo, mapped_hold = ACTION_MAP[action_name]
                raw_keys = mapped_combo
                if hold_val is None:
                    hold_val = mapped_hold

            keys = normalize_combo(raw_keys)
            if not keys:
                await websocket.send(json.dumps({
                    "ok": False,
                    "error": "unknown_key_or_action",
                    "received": msg,
                }))
                continue

            hold_ms = clamp_hold(hold_val if hold_val is not None else DEFAULT_HOLD_MS)

            if msg_type == "keydown":
                ok = True
                for k in keys:
                    if k not in conn_held:
                        if key_down_ref(k):
                            conn_held.add(k)
                        else:
                            ok = False
                await websocket.send(json.dumps({"ok": ok, "type": "keydown", "keys": keys}))
            elif msg_type == "keyup":
                for k in keys:
                    if k in conn_held:
                        conn_held.discard(k)
                        key_up_ref(k)
                await websocket.send(json.dumps({"ok": True, "type": "keyup", "keys": keys}))
            else:
                task = asyncio.create_task(press_combo(keys, hold_ms))
                active_tasks.add(task)
                task.add_done_callback(active_tasks.discard)
                await websocket.send(json.dumps({
                    "ok": True,
                    "type": "press",
                    "keys": keys,
                    "hold_ms": hold_ms,
                    "dry_run": DRY_RUN,
                }))
    except websockets.ConnectionClosed:
        pass
    finally:
        if active_tasks:
            await asyncio.gather(*active_tasks, return_exceptions=True)
        for k in list(conn_held):
            key_up_ref(k)
        log.info("Client getrennt: %s", peer)


async def main():
    mode = "DRY_RUN (nur Log)" if DRY_RUN else "LIVE (echte Eingaben)"
    log.info("Starte Star Citizen WebSocket Bridge auf ws://%s:%d [%s]", HOST, PORT, mode)
    async with websockets.serve(handler, HOST, PORT, ping_interval=20, ping_timeout=20):
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Bridge beendet.")