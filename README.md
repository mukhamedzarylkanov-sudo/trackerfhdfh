# Daily tasks – team task tracker (Firebase)

Live app: https://task-tracker-66ef0.web.app
Firebase project ID: task-tracker-66ef0 (owner: the school Google account)
Admin (hard-coded): in public/index.html (const ADMINS) and firestore.rules (admin()).

## What's here
- public/index.html – the whole app (UI + Firebase code), single file
- public/sw.js, public/manifest.webmanifest, public/icons/ – installable app + offline
- public/fb/ – Firebase JS SDK 13.5.0 compat builds (app, auth, firestore)
- firestore.rules – security rules (each person only their data; admin sees all)
- firestore.indexes.json, firebase.json, .firebaserc – Firebase config

## Data model (Firestore)
- allowed/{email} – team list (admin edits)
- users/{email} – name, task order, firstSeen, lastSeen
- allowed/{email} – role ('admin' = level 2, 'leader' = level 3; older entries may have admin:true), group (name)
- config/tasks – list of fixed and suggested tasks [{k, n, min, b (1 = tick), lv ('fixed'|'suggested')}]; missing = the 8 defaults
- users/{email}/days/{YYYY-MM-DD} – numbers for fixed and suggested tasks by key, email, date, updated (admins and the group leader can read)
- users/{email}/private/tasks – the person's personal tasks {list:[{k:'p_…', n, min, b}]} (only they can read)
- users/{email}/pdays/{YYYY-MM-DD} – numbers for personal tasks (only they can read)
- requests/{email} – access requests from people not on the list (email, name, created); head/admins approve (adds allowed/{email}) or decline
- messages/{id} – created, to ('all', 'group:<name>' or email), type (message/task), text, until, from
- status/{msgId_email} – seen / done marks, plus from (the message's sender, so a group leader can see them)

## Levels
- Head (hard-coded owner): everything.
- Admin (level 2): like the head (edits tasks in Team → Tasks, messages everyone, sees everyone's data, sets group leaders and groups in Team → Admins); only the head makes admins.
- Group leader (level 3): sees and messages only their own group (set by an admin).
- Score = fixed tasks only. Suggested tasks are optional; personal tasks are private and don't count.

## Publish changes
npm i -g firebase-tools
firebase login --no-localhost        (sign in with the school account)
firebase deploy --only hosting,firestore --project task-tracker-66ef0

## Notes
- Google sign-in redirect URI https://task-tracker-66ef0.web.app/__/auth/handler is added in Google Cloud console > Credentials.
- The old Google Sheets / Apps Script version still exists (script ID 1pnGzUY7RnVmi_CJDCAZqV4w3Oh-00kpWFyjm365aVYAfGaLrdY2eZX0c).

## Features added (Dec 2026)
Streak badge, Next up card, celebration at 8/8 (finished tasks stay in place), done-for-today fold,
Sunday weekly recap, full-screen counter (tap a counter's name), swipe right to finish / left to reset with Undo,
tap a number to type, pull down to refresh, History year view, Team "Not started today" with Send reminder,
Home Screen shortcuts (?focus=<task>, ?open=history; Android/desktop only). Daily reminder notifications: not built yet.
Later (11 Dec): Next up and swipe finish/reset removed; swipe the page left/right to change the day; folder tabs in History and Team;
Team panes swipe (Progress, Messages, People, Admins, Tasks); sign-in screen blurs the app; solid pop-ups in dark mode; folded bars stay solid indigo.
