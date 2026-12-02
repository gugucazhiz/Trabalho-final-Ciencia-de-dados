#!/bin/sh
cd "$(dirname "$0")/site" || exit 1
echo "Abrindo o Ranking dos Docentes em http://localhost:8000 (Ctrl+C para encerrar)"
( sleep 1; (command -v open >/dev/null && open http://localhost:8000) || (command -v xdg-open >/dev/null && xdg-open http://localhost:8000) ) &
python3 -m http.server 8000 --bind 127.0.0.1
