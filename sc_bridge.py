# pip install websockets keyboard pydirectinput
# Windows Hinweis: Für globale Tastaturerkennung in Spielen ggf. als Administrator ausführen.
import asyncio, json, time, websockets
import keyboard
# import pydirectinput  # Optional für echte Tasteneingaben ins Spiel

SEND_TO_GAME = False      # Auf True setzen, wenn pydirectinput aktiv genutzt werden soll
CLIENTS = set()           # Alle verbundenen Tablets / Browser-Panels
suppressed_keys = {}      # Anti-Echo-Sperre: { norm_key: Ablaufzeitpunkt }
held_mods = set()         # Links/Rechts-Modifier Tracking

MOD_MAP = {
    "left alt": "LALT", "right alt": "RALT", "alt gr": "RALT", "alt": "LALT",
    "left ctrl": "LCTRL", "right ctrl": "RCTRL", "ctrl": "LCTRL",
    "left shift": "LSHIFT", "right shift": "RSHIFT", "shift": "LSHIFT",
}
SPECIAL_MAP = {
    "space": "SPACE", "print screen": "PRINT", "backspace": "BACKSPACE",
    "enter": "ENTER", "tab": "TAB", "esc": "ESC", "delete": "DEL",
    "insert": "INS", "home": "HOME", "end": "END",
    "page up": "PGUP", "page down": "PGDN",
    "up": "UP", "down": "DOWN", "left": "LEFT", "right": "RIGHT",
}

def normalize_key(name: str, is_keypad: bool = False) -> str:
    n = (name or "").lower().strip()
    if n in MOD_MAP:
        return MOD_MAP[n]
    if n in SPECIAL_MAP:
        return SPECIAL_MAP[n]
    if is_keypad:
        if n in "0123456789+-*/.":
            return f"NUM{n}"
    return n.upper()

def build_combo(base: str) -> str:
    parts = []
    for m in ("LCTRL", "RCTRL", "LALT", "RALT", "LSHIFT", "RSHIFT"):
        if m in held_mods and m != base:
            parts.append(m)
    parts.append(base)
    return "+".join(parts)

def is_suppressed(key_combo: str) -> bool:
    now = time.monotonic()
    exp = suppressed_keys.get(key_combo, 0.0)
    if exp > now:
        return True
    base = key_combo.split("+")[-1]
    return suppressed_keys.get(base, 0.0) > now

def suppress_key(key_str: str, duration: float = 0.15):
    k = (key_str or "").upper().replace(" (HOLD)", "").strip()
    if not k:
        return
    until = time.monotonic() + duration
    suppressed_keys[k] = until
    suppressed_keys[k.split("+")[-1]] = until

async def broadcast(payload: dict):
    if not CLIENTS:
        return
    raw = json.dumps(payload)
    await asyncio.gather(*(c.send(raw) for c in list(CLIENTS)), return_exceptions=True)

def start_keyboard_listener(loop: asyncio.AbstractEventLoop):
    def on_event(ev: keyboard.KeyboardEvent):
        name = normalize_key(ev.name, getattr(ev, "is_keypad", False))
        if not name:
            return
        if name in ("LALT", "RALT", "LCTRL", "RCTRL", "LSHIFT", "RSHIFT"):
            if ev.event_type == "down":
                held_mods.add(name)
            else:
                held_mods.discard(name)
            return

        combo = build_combo(name)
        if is_suppressed(combo):
            return  # Vom Touch Panel ausgelöstes Echo ignorieren

        pressed = (ev.event_type == "down")
        payload = {"action": "key_event", "key": combo, "pressed": pressed}
        # Optionaler direkter Status-Sync:
        # {"action": "state", "id": "gear", "state": True}
        # {"action": "states", "states": {"gear": True, "vtol": False}}
        asyncio.run_coroutine_threadsafe(broadcast(payload), loop)

    keyboard.hook(on_event)

async def handler(ws):
    CLIENTS.add(ws)
    print(f"Touch Panel verbunden! (Clients: {len(CLIENTS)})")
    try:
        async for msg in ws:
            data = json.loads(msg)
            print("VOM PANEL:", data)
            key = data.get("key", "")
            if key and SEND_TO_GAME:
                suppress_key(key, 0.15)  # Echo für 150ms blockieren
                # pydirectinput.press(key.lower())
    finally:
        CLIENTS.discard(ws)
        print(f"Touch Panel getrennt. (Clients: {len(CLIENTS)})")

async def main():
    loop = asyncio.get_running_loop()
    start_keyboard_listener(loop)
    async with websockets.serve(handler, "0.0.0.0", 8765):
        print("Bidirektionale Bridge läuft auf ws://localhost:8765")
        await asyncio.Future()

asyncio.run(main())
