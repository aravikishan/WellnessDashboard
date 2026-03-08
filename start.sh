#!/usr/bin/env bash
# WellnessDashboard -- start script
set -euo pipefail

PORT="${WELLNESS_PORT:-8029}"
HOST="${WELLNESS_HOST:-0.0.0.0}"

echo "========================================================"
echo "  WellnessDashboard - Personalized Wellness Tracking"
echo "  Starting on http://${HOST}:${PORT}"
echo "========================================================"

# Create instance directory for SQLite
mkdir -p instance

# Run with uvicorn
exec uvicorn app:app --host "$HOST" --port "$PORT" --reload
