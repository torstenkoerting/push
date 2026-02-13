#!/bin/bash
# ============================================================
# Regie-Alert Client — Per Doppelklick starten
# ============================================================
cd "$(dirname "$0")"
echo "========================================="
echo "  REGIE-ALERT CLIENT"
echo "  Dieses Fenster offen lassen!"
echo "  Beenden: Ctrl+C oder Fenster schließen"
echo "========================================="
echo ""
python3 client/regie_alert_client.py
