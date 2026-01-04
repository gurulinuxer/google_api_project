from google import genai
from google.genai.errors import ClientError
import os
import json
import sys
import re

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

chat = client.chats.create(model="gemini-2.5-flash")


def safe_send(message: str):
	try:
		resp = chat.send_message(message)
		return resp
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
				# try parsing from exception args or string
				s = " ".join(str(a) for a in getattr(e, 'args', []) if a)
				if not s:
					s = str(e)
				# try json blob
				try:
					js = json.loads(s)
					if isinstance(js, dict):
						err = js.get("error", js)
						message = err.get("message") if isinstance(err, dict) else None
				except Exception:
					pass
				# regex search for retry seconds
				m = re.search(r"retry in ([0-9]+(?:\.[0-9]+)?)s", s)
				if not m:
					m = re.search(r"retryDelay['\"]?:\s*['\"]?([0-9]+(?:\.[0-9]+)?)s", s)
				if m:
					try:
						retry_seconds = float(m.group(1))
					except Exception:
						retry_seconds = None
				# gather any urls
				help_links.extend(re.findall(r"https?://[\w\-./?=&%]+", s))

			return message, retry_seconds, help_links, status_flag

		message, retry_seconds, help_links, status_flag = _extract_info(e, resp_json)
		if message:
			print("  message:", message)
		if help_links:
			for u in help_links:
				print("  help:", u)
		if status == 429 or status_flag == "RESOURCE_EXHAUSTED":
			print("Quota exceeded for GenAI model.")
			if retry_seconds:
				print(f"You can retry after ~{retry_seconds} seconds.")
			else:
				print("Retry later or check your quota in the Cloud Console.")
			sys.exit(2)
		# Non-quota client error
		print("  exception:", e)
		sys.exit(3)


if __name__ == "__main__":
	r1 = safe_send("2 + 2 = ?")
	print("Bot:", getattr(r1, "text", r1))

	r2 = safe_send("Now square that result.")
	print("Bot:", getattr(r2, "text", r2))

	r3 = safe_send("Explain how you got that answer.")
	print("Bot:", getattr(r3, "text", r3))