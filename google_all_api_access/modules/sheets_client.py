import gspread
from google.oauth2.service_account import Credentials
from typing import List

class SheetsClient:
    def __init__(self, service_account_file: str, scopes=None):
        if scopes is None:
            scopes = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive',
            ]
        self.creds = Credentials.from_service_account_file(service_account_file, scopes=scopes)
        self.client = gspread.authorize(self.creds)

    def open_sheet(self, title: str = None, key: str = None):
        if title:
            return self.client.open(title).sheet1
        if key:
            return self.client.open_by_key(key).sheet1
        raise ValueError("Either title or key must be provided to open a sheet.")

    def get_all_values(self, title: str = None, key: str = None) -> List[List[str]]:
        sheet = self.open_sheet(title=title, key=key)
        return sheet.get_all_values()

    def sheet_to_text(self, rows: List[List[str]]) -> str:
        # Convert a list-of-rows into a readable plain-text table for prompts
        lines = []
        for r in rows:
            lines.append(" | ".join(r))
        return "\n".join(lines)
