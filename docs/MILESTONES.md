# Milestones

- [x] M0 Project scaffold: git init, venv, requirements, .gitignore, model/ artifacts, README skeleton
- [x] M1 Analyzer: analyzer.py with reasons + tests
- [x] M2 Storage layer: store.py (LocalStore + FirestoreStore) + tests
- [x] M3 Accounts: sign up / log in with scrypt hashing + tests
- [x] M4 Messaging UI: conversation view, send, auto-refresh
- [x] M5 Link warning: link buttons + st.dialog with risk score and reasons
- [x] M6 Polish and docs: README complete, AppTest smoke test, final test run

## Restructure

Django-style layout: config package plus small apps (models / services / views / tests).

- [x] R1 Config and core: config/settings.py, core/db.py, core/backends/
- [x] R2 Accounts app: models, services, views, tests
- [x] R3 Phishing app: services, reasons, views, artifacts, tests
- [x] R4 Chat app: models, services, utils, views, tests
- [x] R5 Thin app.py, pytest.ini, README structure section, final full test run

## Profile fields

- [x] P1 Name and email on user accounts: validation, unique email, both stores
- [x] P2 Display names in the UI and name and email fields on the signup form

## UI polish

- [x] U1 Sidebar chat list: your chats, newest first, open chat highlighted
- [x] U2 User search: username, name or exact email, no emails shown

## UI polish 2

- [x] U3 Speed: cached profiles and chats, one rerun per click, model preloaded, call-count test
- [x] U4 List layout and avatars: search above chats, tertiary list rows, initials avatars for everyone

## Link detection and UI polish 3

- [x] L1 Links typed without a scheme are scored and opened as https:// (www.google.com no longer scores 100)
- [x] L2 Bare domains (login.paypal.com.account-check.example) and bare IP links (192.168.1.1/login.php) are detected
- [x] U5 Theme that follows light or dark mode, logo, centered login card
- [x] U6 Sidebar user card, chat header, welcome screen, "How link checks work" guide
- [x] U7 Message times in the viewer's time zone, scores on link badges, coloured card edges
- [x] U8 Warning dialog: large score, coloured risk meter, real destination host, advice per level

## UI polish 4

- [x] U9 Brand look: navy and cyan theme for light and dark, Inter and Plus Jakarta Sans (self-hosted), gradient login, glowing logo
- [x] U10 Try a link on the login page: any link or one of five examples, no account needed
- [x] U11 Ring gauges on link cards and in the pop-up, verdict banner, pulsing Likely phishing cards
- [x] U12 What moved the score: per-feature contributions from the Random Forest, drawn as diverging bars
- [x] U13 Warning before sending a message with a risky link ("Don't send" or "Send anyway")
- [x] U14 Messenger layout: grouped messages, day dividers, chat previews with time and risky-link counts
- [x] U15 Safety summary page: link counts, split bar, riskiest links table, model results

## Model: Configuration D

- [x] D1 Found the cause of false alarms: only 4.0% of legitimate PhiUSIIL URLs have a subdomain besides www. (phishing: 54.4%)
- [x] D2 Second dataset (Sahingoz et al., 2019), cleaned and merged; outside-test domains removed from training
- [x] D3 Feature extractor version 2: fixed has_risky_extension and num_at, subdomain-shape and brand-in-host features
- [x] D4 Feature set and hyperparameters chosen on a validation set by false alarms on real HTTPS sites
- [x] D5 Config D deployed: real HTTPS sites flagged 29.5% -> 5.1%, outside real sites flagged 53 -> 15 of 116
- [x] D6 App: warning signs and score-bar labels for the new features; cards skip the slow factor calculation
