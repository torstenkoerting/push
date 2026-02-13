#!/bin/bash
# ============================================================
# Regie-Alert Client starten (Hintergrund)
# ============================================================
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CLIENT="$SCRIPT_DIR/client/regie_alert_client.py"
PID_FILE="$SCRIPT_DIR/.regie-alert.pid"

if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if kill -0 "$OLD_PID" 2>/dev/null; then
        echo "Regie-Alert Client läuft bereits (PID: $OLD_PID)"
        exit 1
    fi
    rm -f "$PID_FILE"
fi

if [ ! -f "$SCRIPT_DIR/client/.env" ]; then
    echo "FEHLER: client/.env nicht gefunden!"
    exit 1
fi

echo "Starte Regie-Alert Client..."
python3 "$CLIENT" &
CLIENT_PID=$!
echo "$CLIENT_PID" > "$PID_FILE"
echo "Client gestartet (PID: $CLIENT_PID)"
echo "Beenden mit: ./stop.sh"
