#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${VENV_DIR:-$ROOT_DIR/.venv}"
MODE="${1:-cli}"

if [[ ! -d "$VENV_DIR" ]]; then
  echo "Hata: sanal ortam bulunamadi: $VENV_DIR" >&2
  echo "Once kurulum yap: ./scripts/install.sh" >&2
  exit 1
fi

source "$VENV_DIR/bin/activate"
export PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

usage() {
  echo "Kullanim:" >&2
  echo "  ./scripts/run.sh cli <proje_yolu> [--output-dir DIR] [--format json|txt|md|all] [--severity low|medium|high|critical]" >&2
  echo "  ./scripts/run.sh gui" >&2
}

case "$MODE" in
  cli)
    if [[ $# -lt 2 ]]; then
      usage
      exit 1
    fi
    PROJECT_PATH="$2"
    shift 2
    python "$ROOT_DIR/src/main.py" "$PROJECT_PATH" "$@"
    ;;
  gui)
    python -c "from gui.app import run_gui; raise SystemExit(run_gui())"
    ;;
  *)
    usage
    exit 1
    ;;
esac
