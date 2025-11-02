import os
import json
import csv
import lz4.block
import platform
import requests
from bs4 import BeautifulSoup
from datetime import datetime

def get_firefox_profile_path():
    """
    Detect the user's OS and return the path to the default Firefox profile.
    """
    system = platform.system()
    if system == "Linux":
        base_path = os.path.expanduser("/home/ubuntu/snap/firefox/common/.mozilla/firefox/")
    elif system == "Darwin":  # macOS
        base_path = os.path.expanduser("~/Library/Application Support/Firefox/Profiles")
    elif system == "Windows":
        base_path = os.path.expandvars(r"%APPDATA%\\Mozilla\\Firefox\\Profiles")
    else:
        raise OSError(f"Unsupported OS: {system}")

    if not os.path.exists(base_path):
        raise FileNotFoundError("Firefox profile folder not found.")

    profiles = [p for p in os.listdir(base_path) if p.endswith(".default")]
    if not profiles:
        profiles = [p for p in os.listdir(base_path) if os.path.isdir(os.path.join(base_path, p))]
    if not profiles:
        raise FileNotFoundError("No Firefox profile found.")

    return os.path.join(base_path, profiles[0])

def get_firefox_tabs():
    """
    Extract open tabs (URLs + titles) from Firefox's session data.
    """
    profile_path = get_firefox_profile_path()
    recovery_file = os.path.join(profile_path, "sessionstore-backups", "recovery.jsonlz4")

    if not os.path.exists(recovery_file):
        raise FileNotFoundError("recovery.jsonlz4 file not found. Make sure Firefox is running.")

    with open(recovery_file, "rb") as f:
        f.read(8)  # skip magic number
        data = lz4.block.decompress(f.read())
        session = json.loads(data)

    tabs = []
    for window in session.get("windows", []):
        for tab in window.get("tabs", []):
            i = tab["index"] - 1
            entry = tab["entries"][i]
            url = entry.get("url", "")
            title = entry.get("title", "").strip() if entry.get("title") else None
            tabs.append((url, title))

    return tabs

def fetch_title_from_url(url):
    """
    Try to fetch the page <title> if it's missing in the session file.
    """
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, timeout=5, headers=headers)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            title_tag = soup.find("title")
            if title_tag and title_tag.text.strip():
                return title_tag.text.strip()
    except Exception:
        pass
    return "No title available"

def export_to_csv(tabs, filename="firefox_tabs.csv"):
    """
    Save the tab list to a CSV file.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(filename, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["#", "Title", "URL", "Exported at", now])
        for idx, (url, title) in enumerate(tabs, 1):
            writer.writerow([idx, title or "No title", url])

    print(f"\n✅ CSV file saved as: {os.path.abspath(filename)}")

if __name__ == "__main__":
    try:
        print("Reading open Firefox tabs...\n")
        tabs = get_firefox_tabs()

        # Fill missing titles by fetching them online
        filled_tabs = []
        for url, title in tabs:
            if not title:
                title = fetch_title_from_url(url)
            filled_tabs.append((url, title))

        export_to_csv(filled_tabs)

        print(f"Found {len(filled_tabs)} tabs.")
    except Exception as e:
        print(f"Error: {e}")

