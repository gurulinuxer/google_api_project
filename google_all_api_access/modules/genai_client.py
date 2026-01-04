import os
import sys
import json
import re
from typing import List
from google import genai
from google.genai.errors import ClientError

class GenAIClient:
    def __init__(self, api_key: str | None = None, model: str = "gemini-2.5-flash"):
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY must be set in environment or passed to GenAIClient.")
        self.client = genai.Client(api_key=self.api_key)
        self.model = model

    def build_prompt_from_sheet(self, sheet_text: str) -> str:
        prompt = (
            "You are a productivity coach.\n"
            "Given this goal table from Google Sheets, create a concise, realistic "
            "daily to-do list for today.\n"
            "Return output in this format:\n"
            "TITLE: <short title>\n"
            "DATE: <yyyy-mm-dd>\n"
            "TASKS:\n"
            "- [HH:MM] <task 1>\n"
            "- [HH:MM] <task 2>\n"
            "Here is the table (rows are lists):\n"
        )
        prompt += sheet_text
        return prompt

    def generate_todo(self, sheet_text: str) -> str:
        prompt = self.build_prompt_from_sheet(sheet_text)
        try:
            resp = self.client.models.generate_content(model=self.model, contents=prompt)
            return getattr(resp, "text", str(resp))
        except ClientError as e:
            status = getattr(e, "status_code", None)
            resp_json = getattr(e, "response_json", None)
            print(f"GenAI ClientError (status={status}):")

            def _extract_info(e, resp_json):
                retry_seconds = None
                help_links = []
                message = None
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
                                links = d.get("links", [])
                                for l in links:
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

            message, retry_seconds, help_links, status_flag = _extract_info(e, resp_json)
            if message:
                print("  message:", message)
            if help_links:
                for u in help_links:
                    print("  help:", u)
            if status == 429 or status_flag == "RESOURCE_EXHAUSTED":
                print("Quota exceeded for GenAI model. Exiting.")
                if retry_seconds:
                    print(f"You can retry after ~{retry_seconds} seconds.")
                else:
                    print("Retry later or check your quota in the Cloud Console.")
                sys.exit(2)
            # Non-quota client error
            print("  exception:", e)
            sys.exit(3)
