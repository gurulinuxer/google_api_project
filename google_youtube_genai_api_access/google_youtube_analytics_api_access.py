import os
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
import subprocess
import webbrowser
import sys


def _running_in_wsl() -> bool:
    try:
        with open("/proc/version", "r") as f:
            return "microsoft" in f.read().lower()
    except Exception:
        return False

SCOPES = ["https://www.googleapis.com/auth/yt-analytics.readonly"]
CLIENT_SECRETS_FILE = "service_acccount_credentials/client_secret_youtube.json"

def get_yt_analytics_service():
    flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)

    # Prefer a local server flow which opens the browser and captures the
    # callback automatically. In WSL the browser runs on Windows; try to open
    # the Windows browser via explorer.exe and still run the local server to
    # accept the callback. If that fails, fall back to manual code copy/paste.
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
        # Normal environment: let the flow open the browser and receive the callback.
        creds = flow.run_local_server(port=0)

    return build("youtubeAnalytics", "v2", credentials=creds)

yt_analytics = get_yt_analytics_service()

from datetime import datetime
import calendar


# Helper: align dates to the requested date dimension
def align_dates_for_dimension(start: str, end: str, dimension: str) -> tuple[str, str]:
    s = datetime.fromisoformat(start)
    e = datetime.fromisoformat(end)
    if dimension == "month":
        s_aligned = s.replace(day=1)
        e_aligned = e.replace(day=1)
        return s_aligned.date().isoformat(), e_aligned.date().isoformat()
    if dimension == "year":
        s_aligned = s.replace(month=1, day=1)
        e_aligned = e.replace(month=1, day=1)
        return s_aligned.date().isoformat(), e_aligned.date().isoformat()
    # default: day-level granularity needs no alignment
    return s.date().isoformat(), e.date().isoformat()


# Example: monthly views & estimated minutes watched for the year 2025
dim = "month"
start_raw = "2025-01-01"
end_raw = "2025-12-31"
start_aligned, end_aligned = align_dates_for_dimension(start_raw, end_raw, dim)

try:
    request = yt_analytics.reports().query(
        ids="channel==MINE",
        startDate=start_aligned,
        endDate=end_aligned,
        metrics="views,estimatedMinutesWatched",
        dimensions=dim,
        sort=dim,
    )
    response = request.execute()
    print(response)
except Exception as exc:
    print("YT Analytics query failed:", exc)
    raise
