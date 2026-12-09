#!/usr/bin/env bash
# Startet tools/mock_untis.py im Hintergrund und wartet, bis er antwortet (für die CI).
#   tools/ci/mock_starten.sh [PORT] [LOGDATEI]      Standard: 8765 und mock.log
# Bricht ab, wenn der Server nach 10 s nicht antwortet; dann steht sein Log im Aufruf.
set -euo pipefail
port=${1:-8765}
log=${2:-mock.log}
if ! python3 "$(dirname "$0")/../mock_untis.py" --port "$port" --warten > "$log" 2>&1; then
  echo "::error title=Mock-Server::antwortet auf Port $port nicht"
  cat "$log"
  exit 1
fi
