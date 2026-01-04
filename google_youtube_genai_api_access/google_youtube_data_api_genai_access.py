"""
youtube_subs_genai.py

Features:
- OAuth login to YouTube Data API v3 (viewer account, no channel needed).
- Get your subscription list.
- Get a few latest videos per subscribed channel.
- Send a compact summary to Gemini and print an AI-generated overview.

Prerequisites:
- Google Cloud project with OAuth client (Desktop app) for YouTube.
- client_secret_youtube.json downloaded into this folder.
- GEMINI_API_KEY environment variable set.
"""

import os
import pickle
from collections import defaultdict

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

from google import genai
from google.genai.errors import ClientError
import re
import json


# ---------- CONFIG ----------

YOUTUBE_SCOPES = ["https://www.googleapis.com/auth/youtube.readonly"]
YOUTUBE_CLIENT_SECRET = "service_acccount_credentials/client_secret_youtube.json"
YOUTUBE_TOKEN_FILE = "token_youtube.pickle"

# Limit how much we pull to keep prompt small
MAX_SUBSCRIPTIONS = 30          # top N subscriptions to analyze
VIDEOS_PER_CHANNEL = 5          # latest videos per channel

GEMINI_MODEL = "gemini-2.5-flash"


# ---------- YOUTUBE AUTH ----------

def get_youtube_service():
    """Return an authorized YouTube Data API client (OAuth, viewer account)."""
    creds = None

    if os.path.exists(YOUTUBE_TOKEN_FILE):
        with open(YOUTUBE_TOKEN_FILE, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(YOUTUBE_CLIENT_SECRET, YOUTUBE_SCOPES)

            # Try to open the browser automatically. In WSL use explorer.exe
            # to open the Windows default browser, then attempt a local server
            # flow to capture the callback. Fall back to console copy/paste.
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

        with open(YOUTUBE_TOKEN_FILE, "wb") as f:
            pickle.dump(creds, f)

    return build("youtube", "v3", credentials=creds)


# ---------- YOUTUBE DATA HELPERS ----------

def list_my_subscriptions(youtube, limit=MAX_SUBSCRIPTIONS):
    """Return list of subscribed channels: [{channel_id, channel_title}, ...]."""
    subs = []
    request = youtube.subscriptions().list(
        part="snippet",
        mine=True,
        maxResults=50,
        order="relevance",
    )
    while request and len(subs) < limit:
        response = request.execute()
        for item in response.get("items", []):
            subs.append({
                "channel_id": item["snippet"]["resourceId"]["channelId"],
                "channel_title": item["snippet"]["title"],
            })
            if len(subs) >= limit:
                break
        request = youtube.subscriptions().list_next(request, response)
    return subs


def list_channel_latest_videos(youtube, channel_id, limit=VIDEOS_PER_CHANNEL):
    """Return latest 'limit' video IDs for a given channel."""
    # 1) Get uploads playlist ID
    ch_resp = youtube.channels().list(
        part="contentDetails",
        id=channel_id,
    ).execute()
    items = ch_resp.get("items", [])
    if not items:
        return []

    uploads_pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    # 2) Fetch playlist items
    videos = []
    req = youtube.playlistItems().list(
        part="contentDetails",
        playlistId=uploads_pl,
        maxResults=min(limit, 50),
    )
    resp = req.execute()
    for it in resp.get("items", []):
        videos.append(it["contentDetails"]["videoId"])
    return videos


def get_videos_metadata(youtube, video_ids):
    """Return basic metadata for given video IDs: {id: {title, duration}}."""
    if not video_ids:
        return {}

    result = {}
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i+50]
        resp = youtube.videos().list(
            part="snippet,contentDetails",
            id=",".join(batch),
        ).execute()
        for item in resp.get("items", []):
            vid = item["id"]
            title = item["snippet"]["title"]
            duration = item["contentDetails"]["duration"]  # ISO-8601, e.g. PT12M34S
            result[vid] = {"title": title, "duration": duration}
    return result


# ---------- GEMINI ----------

def get_gemini_client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set")
    return genai.Client(api_key=api_key)


def build_summary_payload(subscriptions, channel_videos, video_meta):
    """Prepare a compact dict for GenAI."""
    data = []
    for sub in subscriptions:
        cid = sub["channel_id"]
        vids = channel_videos.get(cid, [])
        items = []
        for vid in vids:
            m = video_meta.get(vid)
            if not m:
                continue
            items.append(
                {
                    "video_id": vid,
                    "title": m["title"],
                    "duration": m["duration"],
                }
            )
        data.append(
            {
                "channel_id": cid,
                "channel_title": sub["channel_title"],
                "latest_videos": items,
            }
        )
    return data


def ask_gemini_for_summary(client, structured_data):
    """Send structured subscription/video data to Gemini and get a narrative."""
    import json

    prompt = (
        "You are an analyst looking at my personal YouTube subscriptions.\n"
        "I will give you, for each channel I subscribe to, a few of its latest "
        "videos (title and ISO-8601 duration).\n"
        "Tasks:\n"
        "1) Group channels by topic / genre.\n"
        "2) Describe what this says about my interests.\n"
        "3) Comment on video length patterns (short/long form mix).\n"
        "4) Suggest how I might better structure my watching time.\n"
        "Keep it under 700 words.\n\n"
        "Here is the data as JSON:\n"
        f"{json.dumps(structured_data, ensure_ascii=False)[:12000]}\n"
    )

    try:
        resp = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        return resp.text
    except ClientError as e:
        status = getattr(e, "status_code", None)
        resp_json = getattr(e, "response_json", None)
        print(f"GenAI ClientError (status={status}):")

        # extract readable info
        def _extract(e, resp_json):
            message = None
            retry_seconds = None
            help_links = []
            status_flag = None
            if resp_json:
                try:
                    err = resp_json.get("error", {})
                    message = err.get("message")
                    status_flag = err.get("status")
                    for d in err.get("details", []):
                        t = d.get("@type", "")
                        if t.endswith("RetryInfo"):
                            retry = d.get("retryDelay")
                            if retry:
                                m = re.search(r"([0-9]+(?:\.[0-9]+)?)s", retry)
                                if m:
                                    retry_seconds = float(m.group(1))
                        if t.endswith("Help"):
                            for l in d.get("links", []):
                                help_links.append(l.get("url"))
                except Exception:
                    pass
            else:
                s = " ".join(str(a) for a in getattr(e, 'args', []) if a)
                if not s:
                    s = str(e)
                try:
                    js = json.loads(s)
                    if isinstance(js, dict):
                        err = js.get("error", js)
                        message = err.get("message") if isinstance(err, dict) else None
                except Exception:
                    pass
                m = re.search(r"retry in ([0-9]+(?:\.[0-9]+)?)s", s)
                if not m:
                    m = re.search(r"retryDelay['\"]?:\s*['\"]?([0-9]+(?:\.[0-9]+)?)s", s)
                if m:
                    try:
                        retry_seconds = float(m.group(1))
                    except Exception:
                        retry_seconds = None
                help_links.extend(re.findall(r"https?://[\w\-./?=&%]+", s))

            return message, retry_seconds, help_links, status_flag

        message, retry_seconds, help_links, status_flag = _extract(e, resp_json)
        if message:
            print("  message:", message)
        if help_links:
            # deduplicate
            for u in sorted(set(help_links)):
                print("  help:", u)
        if status == 429 or status_flag == "RESOURCE_EXHAUSTED":
            if retry_seconds:
                print(f"Quota exceeded — retry after ~{retry_seconds} seconds.")
            else:
                print("Quota exceeded — check your API quota.")
            # return graceful fallback text instead of raising
            return f"GenAI request failed: quota exceeded (retry after ~{retry_seconds or 'unknown'}s)."
        print("GenAI ClientError:", e)
        return "GenAI request failed: see logs."


# ---------- MAIN ----------

def main():
    # 1) YouTube data
    youtube = get_youtube_service()
    print("Fetching subscriptions...")
    subs = list_my_subscriptions(youtube)
    print(f"Got {len(subs)} subscriptions (limited to {MAX_SUBSCRIPTIONS}).")

    channel_videos = defaultdict(list)
    all_video_ids = []

    for sub in subs:
        cid = sub["channel_id"]
        vids = list_channel_latest_videos(youtube, cid)
        channel_videos[cid] = vids
        all_video_ids.extend(vids)

    print(f"Collected {len(all_video_ids)} recent video IDs.")

    video_meta = get_videos_metadata(youtube, all_video_ids)
    print(f"Got metadata for {len(video_meta)} videos.")

    structured = build_summary_payload(subs, channel_videos, video_meta)

    # 2) GenAI summary
    client = get_gemini_client()
    summary = ask_gemini_for_summary(client, structured)

    print("\n===== GEMINI SUMMARY =====\n")
    print(summary)


if __name__ == "__main__":
    main()
