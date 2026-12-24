#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python=backend/venv/bin/python
if [[ ! -x "$python" ]]; then
    python3 -m venv backend/venv
    "$python" -m pip install -r backend/requirements.txt
fi
if [[ ! -f backend/.env ]]; then
    (umask 077; python3 -c 'import secrets;print("DEBUG=True\nSECRET_KEY="+secrets.token_urlsafe(48))' > backend/.env)
fi
"$python" backend/manage.py migrate
"$python" backend/manage.py seed_services --if-empty
if [[ "${1:-}" == "--demo" ]]; then
    "$python" backend/manage.py demo
fi
"$python" backend/manage.py runserver 127.0.0.1:8000 --noreload &
api=$!
python3 -m http.server 5500 --bind 127.0.0.1 --directory frontend &
web=$!
trap 'kill "$api" "$web" 2>/dev/null || true' EXIT
wait -n "$api" "$web"
