#!/usr/bin/env python3
"""Quark Cloud Drive downloader with aria2 multi-threading."""
import re, os, sys, subprocess, ast, argparse
from urllib.parse import urlparse, parse_qs
import httpx

QUARK_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) quark-cloud-drive/2.5.56 Chrome/100.0.4896.160 "
            "Electron/18.3.5.12-a038f7b798 Safari/537.36 Channel/pckk_other_ch")


def load_cookie(cookie_file=None, cookie_env=None):
    """Load cookie from file or environment variable."""
    if cookie_env:
        return cookie_env

    if not cookie_file:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        cookie_file = os.path.join(script_dir, 'config', 'cookies.txt')

    if not os.path.exists(cookie_file):
        return None

    with open(cookie_file, 'r') as f:
        content = f.read().strip()

    if not content:
        return None

    # Playwright format: list of dicts
    if content.startswith('['):
        cookies = ast.literal_eval(content)
        parts = []
        for c in cookies:
            if 'quark' in c.get('domain', ''):
                parts.append(f"{c['name']}={c['value']}")
        return '; '.join(parts)

    # Plain cookie string format
    return content


def parse_share_url(url):
    """Extract pwd_id and password from share URL."""
    m = re.search(r'/s/([^?#]+)', url)
    pwd_id = m.group(1) if m else url.strip().rstrip('/').split('/')[-1]
    password = ''
    if 'pwd=' in url:
        password = parse_qs(urlparse(url).query).get('pwd', [''])[0]
    return pwd_id, password


def get_download_info(share_url, cookie_str):
    """
    Call Quark API to get download URLs from a share link.
    Returns list of {name, size, url} dicts.
    """
    pwd_id, password = parse_share_url(share_url)
    params = {'pr': 'ucpro', 'fr': 'pc', 'sys': 'win32', 've': '2.5.56'}

    headers = {
        'User-Agent': QUARK_UA,
        'Cookie': cookie_str,
        'Content-Type': 'application/json',
        'Origin': 'https://pan.quark.cn',
        'Referer': 'https://pan.quark.cn/',
    }

    # Step 1: get stoken (share access token)
    print('[*] Getting share token...', file=sys.stderr)
    with httpx.Client() as c:
        r = c.post(
            'https://drive-pc.quark.cn/1/clouddrive/share/sharepage/token',
            json={'pwd_id': pwd_id, 'passcode': password},
            params=params, headers=headers, timeout=30)
        j = r.json()
        if j.get('status') != 200:
            print(f'[-] Failed to get share token: {j.get("message", "unknown")}', file=sys.stderr)
            sys.exit(1)
        stoken_data = j.get('data', {})
        stoken = stoken_data.get('stoken')
        if isinstance(stoken, dict):
            stoken = stoken.get('token', '')

    # Step 2: get file list
    print('[*] Fetching file list...', file=sys.stderr)
    params2 = {**params, 'pwd_id': pwd_id, 'stoken': stoken,
               'force': '0', 'page': '1', 'size': '200'}
    with httpx.Client() as c:
        r = c.get(
            'https://drive-pc.quark.cn/1/clouddrive/share/sharepage/detail',
            params=params2, headers=headers, timeout=30)
        j = r.json()
        if j.get('status') != 200:
            print(f'[-] Failed to get file list: {j.get("message", "unknown")}', file=sys.stderr)
            sys.exit(1)
        data = j.get('data', {})
        flist = data.get('list', []) or data.get('filelist', [])

    if not flist:
        print('[-] No files found in this share link.', file=sys.stderr)
        sys.exit(1)

    for f in flist:
        size_mb = f.get('size', 0) / 1024 / 1024
        print(f'    {f["file_name"]} ({size_mb:.1f} MB)', file=sys.stderr)

    fid_list = [f['fid'] for f in flist]
    is_owner = data.get('is_owner', 0)

    # Step 3: save to own drive if not already owned
    if not is_owner:
        print('[*] Saving to your cloud drive...', file=sys.stderr)
        with httpx.Client() as c:
            c.post(
                'https://drive-pc.quark.cn/1/clouddrive/share/sharepage/save',
                json={'fid_list': fid_list, 'to_pdir_fid': '0',
                      'pwd_id': pwd_id, 'stoken': stoken},
                params=params, headers=headers, timeout=30)

    # Step 4: get download URLs (retry on size limit error)
    for attempt in range(2):
        with httpx.Client() as c:
            r = c.post(
                'https://drive-pc.quark.cn/1/clouddrive/file/download',
                json={'fids': fid_list},
                params=params, headers=headers, timeout=30)
            j = r.json()
            if j.get('code') == 23018 and attempt == 0:
                print('[*] Download size limit hit, retrying...', file=sys.stderr)
                continue
            if j.get('status') != 200:
                print(f'[-] Failed to get download URL: {j.get("message", "unknown")}', file=sys.stderr)
                print('    This may be a free account size limit.', file=sys.stderr)
                sys.exit(1)

            items = j.get('data', [])
            result = []
            for item in items:
                result.append({
                    'name': item['file_name'],
                    'size': item.get('size', 0),
                    'url': item['download_url'],
                })
            return result

    print('[-] Failed to get download URL after retry.', file=sys.stderr)
    sys.exit(1)


def download_with_aria2(file_info, out_dir, connections, cookie_str):
    """Download a single file using aria2."""
    name = file_info['name']
    dl_url = file_info['url']
    size_mb = round(file_info['size'] / 1024 / 1024, 1) if file_info['size'] else 0
    print(f'\n[+] Downloading: {name} ({size_mb} MB)', file=sys.stderr)

    cmd = [
        'aria2c',
        '-x', str(connections),
        '-s', str(connections),
        '--max-tries=5',
        '--retry-wait=3',
        '--continue=true',
        '--header', f'User-Agent: {QUARK_UA}',
        '--header', f'Cookie: {cookie_str}',
        '--header', 'Referer: https://pan.quark.cn/',
        '-d', out_dir,
        '-o', name,
        dl_url,
    ]
    subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser(
        description='Download files from Quark Cloud Drive with aria2 multi-threading',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s https://pan.quark.cn/s/xxxxx
  %(prog)s https://pan.quark.cn/s/xxxxx ~/downloads
  %(prog)s -n 32 https://pan.quark.cn/s/xxxxx ~/downloads
  QUARK_COOKIE="xxx" %(prog)s https://pan.quark.cn/s/xxxxx

Cookie setup:
  Method 1 - Put cookie in config/cookies.txt (same dir as this script)
  Method 2 - Set QUARK_COOKIE environment variable
  Get cookie from browser: F12 -> Network -> Copy request Cookie header
        """)
    parser.add_argument('url', help='Quark share URL')
    parser.add_argument('out_dir', nargs='?', default='downloads',
                        help='Output directory (default: downloads)')
    parser.add_argument('-n', '--connections', type=int, default=16,
                        help='Number of aria2 connections (default: 16)')
    parser.add_argument('-c', '--cookie', help='Cookie string (overrides file)')
    args = parser.parse_args()

    # Load cookie
    cookie = load_cookie(cookie_env=args.cookie or os.environ.get('QUARK_COOKIE'))
    if not cookie:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        print('[-] No cookie found. Please set up cookie:', file=sys.stderr)
        print(f'    Option 1: Edit {script_dir}/config/cookies.txt', file=sys.stderr)
        print('    Option 2: export QUARK_COOKIE="your_cookie_string"', file=sys.stderr)
        print('', file=sys.stderr)
        print('    How to get cookie:', file=sys.stderr)
        print('    1. Open browser, login to pan.quark.cn', file=sys.stderr)
        print('    2. F12 -> Network -> refresh -> click any request', file=sys.stderr)
        print('    3. Copy the entire Cookie header value', file=sys.stderr)
        sys.exit(1)

    # Get download info
    print('[*] Fetching download info...', file=sys.stderr)
    files = get_download_info(args.url, cookie)
    print(f'[*] Found {len(files)} file(s)', file=sys.stderr)

    os.makedirs(args.out_dir, exist_ok=True)

    # Download each file
    for f in files:
        download_with_aria2(f, args.out_dir, args.connections, cookie)

    print(f'\n[+] All done! Files saved to {os.path.abspath(args.out_dir)}', file=sys.stderr)


if __name__ == '__main__':
    main()
