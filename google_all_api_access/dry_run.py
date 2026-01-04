import os
import sys
from modules.sheets_client import SheetsClient


def dry_run():
    sa_file = os.path.join("service_acccount_credentials", "optical-realm-409316-2b81506e6afb.json")
    try:
        sheets = SheetsClient(service_account_file=sa_file)
        rows = sheets.get_all_values(title="2026_Goals")
        print(f"Read {len(rows)} rows from the sheet.")
        for i, r in enumerate(rows[:10], start=1):
            print(f"{i}: {r}")
    except Exception as e:
        print("Dry-run failed:", str(e))
        sys.exit(2)


if __name__ == "__main__":
    dry_run()
