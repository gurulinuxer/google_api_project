import os
from modules.sheets_client import SheetsClient
from modules.genai_client import GenAIClient
from modules.email_client import EmailClient


def main():
    # Paths in this repo
    sa_file = os.path.join("service_acccount_credentials", "optical-realm-409316-2b81506e6afb.json")
    gmail_secrets = os.path.join("service_acccount_credentials", "credentials_gmail.json")

    # 1) Read sheet
    sheets = SheetsClient(service_account_file=sa_file)
    rows = sheets.get_all_values(title="2026_Goals")
    sheet_text = sheets.sheet_to_text(rows)

    # 2) Generate plan using GenAI
    gen = GenAIClient()
    todo_text = gen.generate_todo(sheet_text)
    print("--- Generated To-Do ---")
    print(todo_text)

    # 3) Send email
    email_client = EmailClient(client_secrets_file=gmail_secrets)
    to_address = os.environ.get("TARGET_EMAIL", "gr.moorthi@gmail.com")
    subject = "Today's AI-generated to-do list"
    msg_id = email_client.send_email(subject=subject, body=todo_text, to_email=to_address)
    print("Email sent, message id:", msg_id)


if __name__ == "__main__":
    main()
import os
import gspread
from google import genai
from google.oauth2.service_account import Credentials

#function to access google api 
def build_todo_from_sheet(sheet_data):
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
        f"{sheet_data}"
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return response.text  # formatted plandef build_todo_from_sheet(sheet_data):
    

SCOPES = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
# Note: gspread.open(title) uses the Drive API to find a spreadsheet by title.
# Either include the Drive scope above, or use `open_by_key('SHEET_ID')` to avoid Drive scopes.
creds = Credentials.from_service_account_file('service_acccount_credentials/optical-realm-409316-2b81506e6afb.json', scopes=SCOPES)
client = gspread.authorize(creds)

sheet = client.open('2026_Goals').sheet1  # Or use open_by_key('sheet_id')
data = sheet.get_all_values()  # Returns list of lists
print(data)
print(type(data))  # Should print <class 'list'>
print("Google Sheet access successful.")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
todo_list = build_todo_from_sheet(data)
print("Generated To-Do List:\n", todo_list)   
