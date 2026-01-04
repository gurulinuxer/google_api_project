import os
import pickle
from email.mime.text import MIMEText
from typing import Optional

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import subprocess


def _running_in_wsl() -> bool:
    try:
        with open("/proc/version", "r") as f:
            return "microsoft" in f.read().lower()
    except Exception:
        return False

GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

class EmailClient:
    def __init__(self, client_secrets_file: str = "service_acccount_credentials/credentials_gmail.json", token_file: str = "token_gmail.pickle"):
        self.client_secrets_file = client_secrets_file
        self.token_file = token_file

    def get_gmail_service(self):
        creds = None
        if os.path.exists(self.token_file):
            with open(self.token_file, "rb") as token:
                creds = pickle.load(token)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(self.client_secrets_file, GMAIL_SCOPES)
                # In WSL the local browser may not open correctly. Try opening
                # the host Windows browser via explorer.exe and fall back to
                # console copy/paste flow.
                if _running_in_wsl():
                    auth_url, _ = flow.authorization_url(prompt="consent")
                    try:
                        subprocess.run(["explorer.exe", auth_url], check=False)
                        print("Opened the auth URL in the Windows default browser.")
                    except Exception:
                        print("Open this URL in your browser to authorize:\n", auth_url)
                    code = input("Enter the authorization code: ")
                    flow.fetch_token(code=code)
                    creds = flow.credentials
                else:
                    creds = flow.run_local_server(port=0)
            with open(self.token_file, "wb") as token:
                pickle.dump(creds, token)

        return build("gmail", "v1", credentials=creds)

    def send_email(self, subject: str, body: str, to_email: str, from_name: Optional[str] = None):
        service = self.get_gmail_service()
        msg = MIMEText(body, "plain", "utf-8")
        msg["to"] = to_email
        msg["subject"] = subject
        if from_name:
            msg["from"] = from_name

        raw = __import__("base64").urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
        message = {"raw": raw}
        sent = service.users().messages().send(userId="me", body=message).execute()
        return sent.get("id")
