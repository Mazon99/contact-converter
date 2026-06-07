#!/bin/bash
# Double-click this file in Finder to start Contact Converter (opens in your browser).
cd "$(dirname "$0")"

PYTHON=""
if command -v python3 >/dev/null 2>&1; then
  PYTHON="python3"
elif [ -x /usr/bin/python3 ]; then
  PYTHON="/usr/bin/python3"
fi

if [ -z "$PYTHON" ]; then
  osascript -e 'display alert "Contact Converter needs Python 3" message "Install Python 3.10 or newer."'
  exit 1
fi

exec "$PYTHON" run.py
