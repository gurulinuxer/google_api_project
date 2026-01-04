import gspread
from google.oauth2.service_account import Credentials

SCOPES = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']
# Note: gspread.open(title) uses the Drive API to find a spreadsheet by title.
# Either include the Drive scope above, or use `open_by_key('SHEET_ID')` to avoid Drive scopes.
creds = Credentials.from_service_account_file('optical-realm-409316-2b81506e6afb.json', scopes=SCOPES)
client = gspread.authorize(creds)

sheet = client.open('2026_Goals').sheet1  # Or use open_by_key('sheet_id')
data = sheet.get_all_values()  # Returns list of lists
print(data)
print(type(data))  # Should print <class 'list'>
print("Google Sheet access successful.")