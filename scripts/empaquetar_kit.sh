#!/usr/bin/env sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_DIR=$(dirname "$SCRIPT_DIR")
PYTHON=${PYTHON:-python3}

if [ "$#" -gt 1 ]; then
    echo "Uso: $0 [ruta-del-zip]" >&2
    exit 2
fi

if [ "$#" -eq 1 ]; then
    exec "$PYTHON" "$SCRIPT_DIR/empaquetar_kit.py" "$1"
fi

exec "$PYTHON" "$SCRIPT_DIR/empaquetar_kit.py" "$PROJECT_DIR/../horisoft-kit-entrega.zip"
