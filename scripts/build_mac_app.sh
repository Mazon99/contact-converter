#!/bin/bash
# Build a standalone Contact Converter.app — recipients do not need Python installed.
set -euo pipefail

cd "$(dirname "$0")/.."

# Use a project venv so PyInstaller does not touch system Python (PEP 668 safe).
VENV=".venv-build"
if [[ ! -d "$VENV" ]]; then
  echo "==> Creating build virtual environment..."
  python3 -m venv "$VENV"
fi
# shellcheck disable=SC1091
source "$VENV/bin/activate"

echo "==> Checking for PyInstaller..."
if ! python -c "import PyInstaller" 2>/dev/null; then
  echo "    Installing PyInstaller (one-time, in $VENV)..."
  pip install pyinstaller
fi

echo "==> Building Contact Converter.app..."
python -m PyInstaller contact-converter.spec --noconfirm

APP="dist/Contact Converter.app"
if [[ ! -d "$APP" ]]; then
  echo "Build failed — $APP not found."
  exit 1
fi

ZIP="dist/Contact-Converter-mac.zip"
echo "==> Creating shareable zip: $ZIP"
ditto -c -k --sequesterRsrc --keepParent "$APP" "$ZIP"

echo ""
echo "Done!"
echo "  App:  $APP"
echo "  Zip:  $ZIP"
echo ""
echo "Share Contact-Converter-mac.zip with others."
echo "They unzip, double-click the app, and use Right-click → Open the first time if macOS blocks it."
