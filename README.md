# quark-dl

Fast multi-threaded downloader for Quark Cloud Drive (夸克网盘) using aria2.

Uses multiple concurrent connections to bypass per-connection speed limits for free users.

## Features

- **Multi-threaded download** — splits file into chunks, downloads simultaneously via aria2
- **Bypasses size limit** — uses Quark desktop client User-Agent to bypass web file size restrictions
- **Resume support** — interrupted downloads can be resumed
- **Cookie flexibility** — supports file, env var, or CLI argument

## Prerequisites

- Python 3.8+
- aria2 ([install guide](https://github.com/aria2/aria2))

## Install

```bash
git clone https://github.com/HZJ6/quark-dl.git
cd quark-dl
bash setup.sh
```

Or manually:

```bash
pip install httpx
# Install aria2: https://github.com/aria2/aria2
```

## Cookie Setup

You need your Quark Cloud Drive cookie to authenticate. Choose one method:

### Method 1: Auto login via browser (easiest)

```bash
pip install playwright
playwright install firefox
python3 quark_login.py
```

This opens a browser window — login with your Quark account, then press Enter. Cookie is saved automatically.

### Method 2: Manual extraction

1. Open **Chrome/Edge/Firefox**, login to [pan.quark.cn](https://pan.quark.cn)
2. Press **F12** → **Network** tab → refresh the page
3. Click any request, find **Request Headers** → **Cookie**
4. Copy the entire cookie string

Then save it:

```bash
# Option A: save to file
echo 'your_cookie_here' > config/cookies.txt

# Option B: environment variable
export QUARK_COOKIE="your_cookie_here"

# Option C: pass directly
python3 quark_aria2.py -c "your_cookie_here" https://pan.quark.cn/s/xxxxx
```

## Usage

```bash
# Basic download (16 connections, to ./downloads)
python3 quark_aria2.py https://pan.quark.cn/s/xxxxx

# Specify output directory
python3 quark_aria2.py https://pan.quark.cn/s/xxxxx ~/downloads

# More connections for potentially faster speed
python3 quark_aria2.py -n 32 https://pan.quark.cn/s/xxxxx

# With password-protected link
python3 quark_aria2.py "https://pan.quark.cn/s/xxxxx?pwd=1234"
```

### Install as global command

```bash
ln -s $(pwd)/quark_aria2.py ~/.local/bin/quark-dl
quark-dl https://pan.quark.cn/s/xxxxx
```

## How It Works

```
                    ┌─────────────────────────┐
                    │   Quark Cloud Drive API  │
                    └────────┬────────────────┘
                             │
    ┌────────────────────────┼────────────────────────┐
    │  Step 1: Get stoken   │  Step 2: Get file list │
    │  Step 3: Save to drive│  Step 4: Get download  │
    │  (if not owned)       │         URL            │
    └────────────────────────┼────────────────────────┘
                             │
                             ▼
                    ┌─────────────────────────┐
                    │   Download URL (直链)    │
                    └────────┬────────────────┘
                             │
                    ┌────────▼────────┐
                    │     aria2c      │
                    │  -x 16 -s 16    │
                    │   chunk 1..16   │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │   Output file   │
                    └─────────────────┘
```

The script makes 4 API calls to Quark to obtain a direct download URL, then feeds it to **aria2** which splits the file into multiple chunks and downloads them concurrently.

## Why Multi-threading?

Quark limits download speed **per connection** for free accounts (~hundreds of KB/s per connection). By opening 16 concurrent connections, total throughput = single-connection speed × 16, significantly improving download speed.

## Disclaimer

This tool is for educational purposes only. Users are responsible for complying with Quark's terms of service.

## License

MIT
