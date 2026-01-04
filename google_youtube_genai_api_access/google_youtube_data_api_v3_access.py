# google_youtube_data_api_v3_access.py

import os
import pickle

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import subprocess
import webbrowser
import sys


def _running_in_wsl() -> bool:
    try:
        with open("/proc/version", "r") as f:
            return "microsoft" in f.read().lower()
    except Exception:
        return False

SCOPES = ["https://www.googleapis.com/auth/youtube.readonly"]
CLIENT_SECRET_FILE = "service_acccount_credentials/client_secret_youtube.json"
TOKEN_FILE = "token_youtube_oauth.pickle"


def get_youtube_service():
    creds = None

    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_FILE, SCOPES)

            # Attempt automatic browser-based OAuth. In WSL open the
            # Windows browser via explorer.exe, then run a local server to
            # receive the callback. Fall back to manual copy/paste if needed.
            if _running_in_wsl():
                auth_url, _ = flow.authorization_url(access_type="offline", include_granted_scopes="true", prompt="consent")
                try:
                    subprocess.run(["explorer.exe", auth_url], check=False)
                    print("Opened Windows browser with auth URL. Complete the consent there.")
                except Exception:
                    try:
                        webbrowser.open(auth_url)
                        print("Opened browser with auth URL. Complete the consent there.")
                    except Exception:
                        print("Open this URL in your browser:\n", auth_url)

                try:
                    creds = flow.run_local_server(port=0, open_browser=False)
                except Exception:
                    print("Automatic local callback failed; falling back to manual code paste.")
                    code = input("Paste the authorization code here: ")
                    flow.fetch_token(code=code)
                    creds = flow.credentials
            else:
                # Non-WSL: let the library open the browser and capture callback.
                creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "wb") as f:
            pickle.dump(creds, f)

    return build("youtube", "v3", credentials=creds)


def main():
    youtube = get_youtube_service()

    request = youtube.search().list(
        part="snippet",
        q="genai tutorial",
        type="video",
        maxResults=5,
    )
    response = request.execute()

    for item in response.get("items", []):
        title = item["snippet"]["title"]
        vid = item["id"]["videoId"]
        print(f"{title} -> https://www.youtube.com/watch?v={vid}")


if __name__ == "__main__":
    main()
