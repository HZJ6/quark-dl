#!/usr/bin/env python3
"""Helper script to get Quark Cloud Drive cookie via browser login."""
import os, sys, json

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COOKIE_FILE = os.path.join(SCRIPT_DIR, 'config', 'cookies.txt')

def try_playwright():
    """Use Playwright to open browser and let user login."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False

    print("[*] Opening Firefox browser for Quark login...")
    print("[*] Please login with your Quark account in the browser.")
    print("[*] After login, come back to this terminal and press Enter.")

    with sync_playwright() as p:
        browser = p.firefox.launch_persistent_context(
            os.path.join(SCRIPT_DIR, '.web_browser_data'),
            headless=False,
            no_viewport=True,
        )
        page = browser.pages[0]
        page.goto('https://pan.quark.cn/')
        input(">>> Press Enter after you've logged in... ")

        # Save cookie
        cookies = page.context.cookies()
        with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
            f.write(str(cookies))
        browser.close()

    print(f"[+] Cookie saved to {COOKIE_FILE}")
    return True


def manual_instructions():
    """Print manual cookie extraction instructions."""
    print("""
=== Manual Cookie Setup ===

Option 1: Use Playwright (auto browser login)
  pip install playwright
  playwright install firefox
  python3 quark_login.py

Option 2: Manual cookie extraction
  1. Open Chrome/Edge/Firefox, go to https://pan.quark.cn
  2. Login to your Quark account
  3. Press F12 to open Developer Tools
  4. Go to the Network tab
  5. Refresh the page
  6. Click on any request (e.g., the first one)
  7. Find "Request Headers" section -> "Cookie"
  8. Select the entire cookie value, copy it
  9. Paste into config/cookies.txt

Option 3: Environment variable
  export QUARK_COOKIE="your_cookie_string_here"
""")


def save_cookie_from_input():
    """Let user paste cookie string directly."""
    print("Paste your cookie string below (Ctrl+D to finish):")
    lines = sys.stdin.read().strip()
    if lines:
        with open(COOKIE_FILE, 'w') as f:
            f.write(lines)
        print(f"[+] Cookie saved to {COOKIE_FILE}")
        return True
    return False


if __name__ == '__main__':
    print("=== Quark Cookie Setup ===\n")

    if try_playwright():
        sys.exit(0)

    print("[!] Playwright not installed or failed.\n")
    print("Options:")
    print("  1. Install Playwright and try again")
    print("     pip install playwright && playwright install firefox")
    print("  2. Paste cookie manually")
    print("  3. Show manual instructions")
    choice = input("\nEnter your choice (1/2/3): ").strip()

    if choice == '1':
        print("\nPlease run:")
        print("  pip install playwright")
        print("  playwright install firefox")
        print("  python3 quark_login.py")
    elif choice == '2':
        save_cookie_from_input()
    else:
        manual_instructions()
