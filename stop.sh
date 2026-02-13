#!/bin/bash
# ============================================================
# Regie-Alert Client stoppen
# ============================================================
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PID_FILE="$SCRIPT_DIR/.regie-alert.pid"

if [ ! -f "$PID_FILE" ]; then
    echo "Kein laufender Client gefunden."
    exit 0
fi

PID=$(cat "$PID_FILE")
if kill -0 "$PID" 2>/dev/null; then
    kill "$PID"
    rm -f "$PID_FILE"
    echo "Regie-Alert Client gestoppt (PID: $PID)"
else
    rm -f "$PID_FILE"
    echo "Client war nicht mehr aktiv. PID-Datei aufgeräumt."
fi
