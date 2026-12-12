# Google Sheets sync

Copies the team's numbers (not personal tasks) into the "Daily tasks data (live)" spreadsheet every hour.
Tabs: Data (one row per person per day, coloured green/gold, with filters), People, Daily (with chart), Tasks.

Setup (on a computer, once):
1. Open the spreadsheet > Extensions > Apps Script.
2. Project Settings (gear) > tick "Show appsscript.json manifest file in editor".
3. Editor: replace appsscript.json with appsscript.json here, and Code.gs with Code.gs here. Save.
4. Choose the function `setup` and press Run. Allow the permissions.
Hourly sync + Sunday 03:00 full rebuild are installed by setup. Menu "Daily tasks" appears in the sheet.
