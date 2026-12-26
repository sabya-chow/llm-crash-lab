#!/bin/bash
# Double-click on a Mac, or run:  bash start.command
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then
  command -v uv >/dev/null || { echo "Install uv first: https://docs.astral.sh/uv/"; exit 1; }
  echo "First start: installing (about 1.5 GB)..."
  uv sync --no-dev || exit 1
fi
(sleep 4; command -v open >/dev/null && open "http://127.0.0.1:8997") &
exec .venv/bin/python -m streamlit run app.py --server.port 8997
