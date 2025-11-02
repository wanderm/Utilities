import os
import json
import lz4.block

def get_firefox_urls():
    # Locate the Firefox profile folder
    #base_path = os.path.expanduser("~/.mozilla/firefox") 
    base_path = os.path.expanduser("/home/ubuntu/snap/firefox/common/.mozilla/firefox/") #/home/ubuntu/snap/firefox/common/.mozilla/firefox/2o7e8d9c.default/sessionstore-backups/recovery.jsonlz4
    if not os.path.exists(base_path):
        raise FileNotFoundError("Firefox profile folder not found.")

    # Find the default profile folder
    #profiles = [p for p in os.listdir(base_path) if p.endswith(".default-release")]
    profiles = [p for p in os.listdir(base_path) if p.endswith(".default")]
    if not profiles:
        raise FileNotFoundError("No Firefox profile found.")
    profile_path = os.path.join(base_path, profiles[0])

    # Path to the session file that stores open tabs
    recovery_file = os.path.join(profile_path, "sessionstore-backups", "recovery.jsonlz4")
    if not os.path.exists(recovery_file):
        raise FileNotFoundError("recovery.jsonlz4 file not found. Make sure Firefox is running.")

    # Read and decompress the file
    with open(recovery_file, "rb") as f:
        magic = f.read(8)  # Skip the magic number
        data = lz4.block.decompress(f.read())
        session = json.loads(data)

    # Extract URLs from all windows and tabs
    urls = []
    for window in session.get("windows", []):
        for tab in window.get("tabs", []):
            i = tab["index"] - 1
            urls.append(tab["entries"][i]["url"])

    return urls


if __name__ == "__main__":
    try:
        urls = get_firefox_urls()
        print(f"Found {len(urls)} open tabs:\n")
        for u in urls:
            print(u)
    except Exception as e:
        print(f"Error: {e}")

