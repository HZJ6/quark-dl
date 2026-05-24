#!/bin/bash
# Setup script for quark-dl
set -e

echo "=== quark-dl setup ==="

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "Error: python3 not found. Please install Python 3.8+"
    exit 1
fi
echo "[OK] python3: $(python3 --version)"

# Check aria2
if ! command -v aria2c &>/dev/null; then
    echo "[*] aria2 not found, installing..."
    if command -v apt &>/dev/null; then
        sudo apt install -y aria2
    elif command -v brew &>/dev/null; then
        brew install aria2
    elif command -v pacman &>/dev/null; then
        sudo pacman -S aria2
    else
        echo "Please install aria2 manually: https://github.com/aria2/aria2"
        exit 1
    fi
fi
echo "[OK] aria2c: $(aria2c --version | head -1)"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "[*] Creating virtual environment..."
    python3 -m venv venv
fi

# Install Python dependencies
echo "[*] Installing Python dependencies..."
source venv/bin/activate
pip install -r requirements.txt -q

# Make script executable
chmod +x quark_aria2.py

# Add to PATH
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
echo ""
echo "=== Setup complete ==="
echo ""
echo "Usage:"
echo "  1. Add your cookie:"
echo "     echo 'your_cookie_here' > $SCRIPT_DIR/config/cookies.txt"
echo ""
echo "  2. Download:"
echo "     $SCRIPT_DIR/quark_aria2.py https://pan.quark.cn/s/xxxxx"
echo ""
echo "  Or install to PATH:"
echo "     ln -s $SCRIPT_DIR/quark_aria2.py ~/.local/bin/quark-dl"
echo "     quark-dl https://pan.quark.cn/s/xxxxx"
