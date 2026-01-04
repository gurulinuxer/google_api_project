import base64
import os
import pickle
from email.mime.text import MIMEText

from google import genai
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from google.genai.errors import ClientError
import json
import re

GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def get_gmail_service():
    """Return an authorized Gmail API service."""
    creds = None

    if os.path.exists("token_gmail.pickle"):
        with open("token_gmail.pickle", "rb") as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "service_acccount_credentials/credentials_gmail.json",
                GMAIL_SCOPES,
            )
            # Opens a browser once, you click Allow
            creds = flow.run_local_server(port=0)

        with open("token_gmail.pickle", "wb") as token:
            pickle.dump(creds, token)

    return build("gmail", "v1", credentials=creds)


def send_email(subject: str, body: str, to_email: str):
    """Send a simple text email using Gmail API."""
    service = get_gmail_service()

    msg = MIMEText(body, "plain", "utf-8")
    msg["to"] = to_email
    msg["subject"] = subject

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")

    message = {"raw": raw}
    sent = service.users().messages().send(userId="me", body=message).execute()
    print("Email sent, ID:", sent.get("id"))

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def get_daily_plan_text(sheet_summary: str) -> str:
    prompt = (
        "You are a productivity coach.\n"
        "Using this summary of my goals, create a concise daily to-do list.\n"
        "Return in plain text, suitable for an email body.\n\n"
        f"{sheet_summary}"
    )
    try:
        resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        return getattr(resp, "text", str(resp))
    except ClientError as e:
        status = getattr(e, "status_code", None)
        resp_json = getattr(e, "response_json", None)
        print(f"GenAI ClientError (status={status}):")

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
            for u in sorted(set(help_links)):
                print("  help:", u)
        if status == 429 or status_flag == "RESOURCE_EXHAUSTED":
            if retry_seconds:
                print(f"Quota exceeded — retry after ~{retry_seconds} seconds.")
            else:
                print("Quota exceeded — check your API quota.")
            return f"[GenAI unavailable: quota exceeded, retry after ~{retry_seconds or 'unknown'}s]"
        print("GenAI ClientError:", e)
        return "[GenAI request failed: see logs]"



if __name__ == "__main__":
    # Example: you already computed this from your sheet
    sheet_summary = "Short summary or list of today's goals from Google Sheets."

    plan_text = get_daily_plan_text(sheet_summary)

    subject = "Today's AI-generated to-do list"
    body = plan_text
    to_email = "gr.moorthi@gmail.com"  # must be the account you authorized

    send_email(subject, body, to_email)
