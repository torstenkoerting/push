#!/usr/bin/env python3
"""
Regie-Alert Client für macOS
=============================
Polling-Client der Supabase auf neue Alerts prüft und
macOS-Notifications via Overlay-Fenster auslöst.

Keine externen Dependencies nötig — nur Python Standard Library.

Starten: Doppelklick auf "Regie-Alert Starten.command"
Beenden: Ctrl+C oder Terminal-Fenster schließen
"""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# ── Konfiguration ──────────────────────────────────────────────

POLL_INTERVAL_SECONDS = 3          # Wie oft prüfen (3 Sek. reicht für Regie)
NOTIFICATION_DISPLAY_SECONDS = 8   # Wie lange Notification sichtbar bleibt
NOTIFICATION_SOUND = True          # macOS Sound abspielen bei Alert

# ── .env laden ─────────────────────────────────────────────────

def load_env():
    """Lade Umgebungsvariablen aus .env Datei (falls vorhanden)."""
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    os.environ.setdefault(key.strip(), value.strip())

load_env()

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "")

# ── Validierung ────────────────────────────────────────────────

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    print("FEHLER: SUPABASE_URL und SUPABASE_ANON_KEY müssen gesetzt sein.")
    print()
    print("Erstelle eine .env Datei im selben Ordner:")
    print("  SUPABASE_URL=https://dein-projekt.supabase.co")
    print("  SUPABASE_ANON_KEY=dein-anon-key")
    sys.exit(1)

# ── Supabase REST API Helper ──────────────────────────────────

def supabase_request(method: str, path: str, body: dict | None = None) -> dict | list:
    """Einfacher HTTP-Request an Supabase REST API."""
    url = f"{SUPABASE_URL}/rest/v1/{path}"
    headers = {
        "apikey": SUPABASE_ANON_KEY,
        "Authorization": f"Bearer {SUPABASE_ANON_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            response_body = resp.read().decode()
            if response_body:
                return json.loads(response_body)
            return {}
    except urllib.error.HTTPError as e:
        error_body = e.read().decode() if e.readable() else ""
        print(f"  API Fehler {e.code}: {error_body}")
        return []
    except urllib.error.URLError as e:
        print(f"  Verbindungsfehler: {e.reason}")
        return []


def fetch_unread_alerts() -> list:
    """Hole alle ungelesenen Alerts, älteste zuerst."""
    return supabase_request(
        "GET",
        "regie_alerts?read=eq.false&order=created_at.asc"
    )


def mark_as_read(alert_id: int) -> None:
    """Markiere einen Alert als gelesen."""
    supabase_request(
        "PATCH",
        f"regie_alerts?id=eq.{alert_id}",
        {"read": True}
    )

# ── Notification-Modus ─────────────────────────────────────────
# "overlay" = eigenes Fenster (am zuverlässigsten)
# "osascript" = macOS display notification (kann blockiert sein)
# "alert" = modaler Dialog (muss weggeklickt werden)

NOTIFICATION_MODE = "overlay"  # Standard: Overlay-Fenster

# ── macOS Notification ─────────────────────────────────────────

def esc_applescript(s: str) -> str:
    """Escape für AppleScript Strings."""
    return s.replace("\\", "\\\\").replace('"', '\\"')


def send_notification(title: str, message: str, subtitle: str = "", sound: bool = True) -> None:
    """Zeige eine Notification — wählt automatisch die beste Methode."""
    if NOTIFICATION_MODE == "overlay":
        _send_overlay(title, message, subtitle, sound)
    elif NOTIFICATION_MODE == "alert":
        _send_alert_dialog(title, message, subtitle, sound)
    else:
        _send_osascript_notification(title, message, subtitle, sound)


def _send_osascript_notification(title: str, message: str, subtitle: str = "", sound: bool = True) -> None:
    """macOS display notification via osascript."""
    script_parts = [
        f'display notification "{esc_applescript(message)}"',
        f'with title "{esc_applescript(title)}"',
    ]
    if subtitle:
        script_parts.append(f'subtitle "{esc_applescript(subtitle)}"')
    if sound:
        script_parts.append('sound name "Blow"')

    script = " ".join(script_parts)
    try:
        subprocess.run(["osascript", "-e", script], capture_output=True, timeout=5)
    except Exception as e:
        print(f"  Notification Fehler: {e}")


def _send_alert_dialog(title: str, message: str, subtitle: str = "", sound: bool = True) -> None:
    """Modaler Dialog via osascript (muss weggeklickt werden)."""
    full_message = message
    if subtitle:
        full_message = f"{subtitle}\n\n{message}"
    script = f'display alert "{esc_applescript(title)}" message "{esc_applescript(full_message)}"'
    try:
        subprocess.Popen(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        print(f"  Alert Fehler: {e}")


def _send_overlay(title: str, message: str, subtitle: str = "", sound: bool = True) -> None:
    """Eigenes Overlay-Fenster oben rechts — unabhängig von Notification-Settings."""
    # Klingelton abspielen
    if sound:
        ring_path = Path(__file__).parent / "ring.wav"
        try:
            subprocess.Popen(
                ["afplay", str(ring_path)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    # Overlay als eigenen Prozess starten (blockiert nicht den Hauptloop)
    # CI Koerting Institute: #151A1D (dark bg), #c4d600 (lime accent), #E7017F (pink/urgent)
    overlay_code = f'''
import tkinter as tk
import sys

BG = "#151A1D"
ACCENT = "#c4d600"
URGENT = "#E7017F"
TEXT = "#f8f9f9"
SUBTLE = "#abaeb0"

root = tk.Tk()
root.title("")
root.attributes("-topmost", True)
root.overrideredirect(True)

# Größe und Position: oben rechts
screen_w = root.winfo_screenwidth()
w, h = 420, 100
x = screen_w - w - 20
y = 50
root.geometry(f"{{w}}x{{h}}+{{x}}+{{y}}")

root.configure(bg=BG)

try:
    root.attributes("-alpha", 0.95)
except Exception:
    pass

# Akzent-Streifen links (wie CI-Element)
is_urgent = "DRINGEND" in "{title}"
stripe_color = URGENT if is_urgent else ACCENT
stripe = tk.Frame(root, bg=stripe_color, width=4)
stripe.pack(side="left", fill="y")

frame = tk.Frame(root, bg=BG, padx=16, pady=12)
frame.pack(fill="both", expand=True)

# Titel
title_color = URGENT if is_urgent else ACCENT
lbl_title = tk.Label(frame, text="{title}", font=("Helvetica", 11, "bold"), fg=title_color, bg=BG, anchor="w")
lbl_title.pack(fill="x")

# Subtitle
if "{subtitle}":
    lbl_sub = tk.Label(frame, text="{subtitle}", font=("Helvetica", 10), fg=SUBTLE, bg=BG, anchor="w")
    lbl_sub.pack(fill="x")

# Message
lbl_msg = tk.Label(frame, text="{message}", font=("Helvetica", 15), fg=TEXT, bg=BG, anchor="w", wraplength=370)
lbl_msg.pack(fill="x", pady=(6, 0))

# Klick zum Schließen
root.bind("<Button-1>", lambda e: root.destroy())

# Auto-close nach 8 Sekunden
root.after(8000, root.destroy)
root.mainloop()
'''
    try:
        subprocess.Popen(
            [sys.executable, "-c", overlay_code],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception as e:
        print(f"  Overlay Fehler: {e}")
        # Fallback: osascript
        _send_osascript_notification(title, message, subtitle, sound)


# ── Hauptloop ──────────────────────────────────────────────────

def main():
    print("=" * 50)
    print("  REGIE-ALERT CLIENT")
    print("  Warte auf Team-Nachrichten...")
    print(f"  Polling alle {POLL_INTERVAL_SECONDS} Sekunden")
    print(f"  Supabase: {SUPABASE_URL[:40]}...")
    print("=" * 50)
    print()
    print("  Ctrl+C zum Beenden")
    print()

    # Startup-Test
    send_notification(
        title="Regie-Alert",
        message="Client gestartet — bereit für Alerts",
        sound=False,
    )

    error_count = 0

    while True:
        try:
            alerts = fetch_unread_alerts()

            if isinstance(alerts, list) and alerts:
                for alert in alerts:
                    alert_id = alert.get("id")
                    message = alert.get("message", "")
                    sender = alert.get("sender_name", "Team")
                    priority = alert.get("priority", "normal")

                    # Notification anzeigen
                    title = "REGIE-ALERT"
                    if priority == "urgent":
                        title = "⚡ REGIE — DRINGEND"

                    send_notification(
                        title=title,
                        message=message,
                        subtitle=f"Von: {sender}",
                        sound=NOTIFICATION_SOUND,
                    )

                    # Log in Terminal
                    timestamp = alert.get("created_at", "")[:19]
                    print(f"  [{timestamp}] {sender}: {message}")

                    # Als gelesen markieren
                    if alert_id:
                        mark_as_read(alert_id)

                error_count = 0
            elif not isinstance(alerts, list):
                error_count += 1
                if error_count >= 5:
                    print("  Warnung: Mehrere Fehler hintereinander. Prüfe Verbindung.")
                    error_count = 0
            else:
                error_count = 0

        except KeyboardInterrupt:
            raise
        except Exception as e:
            print(f"  Unerwarteter Fehler: {e}")
            error_count += 1

        try:
            time.sleep(POLL_INTERVAL_SECONDS)
        except KeyboardInterrupt:
            break

    print()
    print("  Client beendet.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n  Client beendet.")
        sys.exit(0)
