# PhishLens Chat

A small Streamlit messaging demo. It shows where the PhishLens phishing-URL model can be used.
When a user clicks a suspicious link in a message, a pop-up shows a risk score and warns about phishing. Links rated Low open directly, with no pop-up.

This is a showcase for a class defense. It is not a product.

## What PhishLens is

PhishLens is a URL-only phishing detector. It comes from the CST 9/L Machine Learning project (University of Mindanao, December 2026). It reads only the text of a URL. It never opens the page.

This Streamlit app is how PhishLens is delivered: a messenger that checks every link before the user opens it. It is deployed on Streamlit Community Cloud.

The model was trained in a notebook (Google Colab, fixed random seed 42). This repository only loads the exported model. It does not train anything.

## The model

The app runs **Config D**, built after the Lab 2 presentation to cut false alarms on real websites. Configs A, B and C (Lab 2) are kept in the notebook for comparison.

**Data.**
- The PhiUSIIL Phishing URL dataset (UCI id 967): 235,370 URLs after cleaning (134,850 legitimate, 100,520 phishing).
- The phishing URL dataset of Sahingoz et al. (2019), from the authors' GitHub repository `ebubekirbbr/pdd`: 54,763 URLs after cleaning (29,910 legitimate, 24,853 phishing). Its real URLs have subdomains and paths, which PhiUSIIL's do not. The repository has no license file; it is used for this academic project with citation.
- Rows whose domain appears in an outside test link were removed (4,279 rows), so those checks stay truly outside.
- Split, stratified by dataset and class (seed 42): 182,946 training, 45,737 validation, 57,171 test URLs. The label is 1 for phishing. All features are computed from the raw URL text.

**Features (17, extractor version 2).**
- Domain features: `hostname_length`, `tld_length`, `is_ip`, `has_port`, `hostname_hyphens`, `hostname_digits`, `has_punycode`, `is_shortener`, `hostname_entropy`, `is_https`.
- Subdomain shape (new): `deep_subdomains` (two or more subdomains besides `www.`) and `tld_in_subdomain` (a subdomain that looks like another site's address, as in `paypal.com.secure-login.top`). These replace the plain subdomain count, which flagged every `mail.`, `docs.` or `portal.` address.
- Content flags: `suspicious_word_count`, `brand_in_host_outside_domain` (new: a brand name in a subdomain of another domain), `num_at`, `double_slash_in_path`, `has_risky_extension`.
- Fixed in version 2: `num_at` counts only an `@` before the domain (`medium.com/@author` is normal), and `has_risky_extension` counts only files that install or run something (`.exe`, `.apk`, `.zip`, ...), not normal pages such as `.html`, `.php` or `.aspx`.
- No path or query length features. Adding them raised F1 but brought back the "a path means phishing" shortcut.

**Model.** Random Forest, Config D: 300 trees, `max_depth` 20, `min_samples_split` 2, `min_samples_leaf` 2, `max_features` 0.5, no class weights. Chosen on the validation set by the lowest false-alarm rate on real HTTPS websites, while catching at least 85% of phishing in each dataset. The decision threshold is 0.5; the app warns from a score of 30.

**Results.** A, B and C keep their Lab 2 settings and are retrained on the PhiUSIIL training rows. All four configurations are scored on the same test rows and on links outside both datasets.

| | A | B | C | **D** |
|---|---|---|---|---|
| PhiUSIIL test F1 | 0.951 | 0.948 | 0.952 | 0.909 |
| Second dataset ROC-AUC | 0.621 | 0.672 | 0.681 | **0.836** |
| Real HTTPS sites flagged (test set) | 28.2% | 28.7% | 29.5% | **5.1%** |
| ...of those with a subdomain | 69.3% | 74.6% | 74.9% | **15.5%** |
| Outside real websites flagged (of 116) | 49 | 50 | 53 | **15** |
| Outside phishing links caught (of 40) | 36 | 36 | 36 | **37** |

On the whole combined test set Config D scores accuracy 0.878, F1 0.863, ROC-AUC 0.936, precision 0.843 and recall 0.884.

**The trade-off.** D catches less PhiUSIIL phishing (recall 0.86 against 0.93 for C at a score of 50; 89% against 94% at the app's warning score of 30). Many of those misses have a single subdomain, which C caught only through the rule "any subdomain means phishing", the same rule that flagged `mail.google.com`. In exchange, warnings on real HTTPS websites fall from 34% to 12% at a score of 30.

**How we got here.**
- **Lab 1:** the 34-feature model reached a test F1 of 0.9974 but scored every outside legitimate link as phishing. Every legitimate URL in PhiUSIIL is a bare homepage, so it learned "a URL with a path is phishing".
- **Lab 2:** the 16 bias-robust features fixed that, but every PhiUSIIL legitimate URL is also a `www.` homepage, so the model learned "a subdomain means phishing". Our professor noticed the false alarms.
- **Config D:** fixes the features and adds the second dataset. The full story is in Sections 17-19 of the notebook.

The model files are in `phishing/artifacts/`: `phishlens_model.joblib`, `phishlens_features.py` and `phishlens_metadata.json`.

## App features

- Sign up and log in with a username and password. Sign up also takes a name and an email.
- Search for people by username, name or exact email. Type at least 2 characters.
- Send and read messages. The open conversation refreshes every 3 seconds.
- Each chat has its own URL, `?chat=<uuid>`. A reload asks for login, then opens that chat.
- Links in the message text are clickable. The app finds links that start with `http://`, `https://` or `www.`, bare domains such as `login.paypal.com.account-check.example` or `shopee.ph`, and bare IP addresses with a path such as `192.168.1.1/login.php`. A bare domain counts as a link only if it ends in a known ending (`.com`, `.ph`, `.xyz`, `.top` and others in `chat/utils.py`), so `app.py`, `Hello.World` or an email address are not treated as links.
- Under the text, each unique link gets a preview card with a small ring gauge showing the 0-100 score, the host, the path (left out when it is just `/`), a border coloured by level and a badge ("Looks safe", "Suspicious", "Likely phishing"). A Likely phishing card pulses softly (turned off for people who set "reduce motion"). The model scores each link. It never fetches the link.
- Messages are grouped like a messenger app. Messages from one person sent within 5 minutes share one avatar and one time. A divider ("Today", "Yesterday", "Thu, Dec 10") marks each new day. Times use the viewer's own time zone (read from the browser).
- A Low link (badge "Looks safe") opens directly in a new tab, with no pop-up. A phishing link that the model rates Low will therefore open without a warning.
- A Medium or High link (badge "Suspicious" or "Likely phishing") has no address in the page. Clicking it opens the pop-up. The same rule applies if scoring fails.
- The pop-up opens with a coloured banner for the verdict and one line of advice. It then shows a ring gauge with the score, a risk level badge (Low, Medium, High), the real destination host (for `http://paypal.com@evil.example` it is `evil.example`), the full URL, plain-language warning signs, and **What moved the score**.
- **What moved the score** shows the five features that changed this link's score the most, as bars that go right (red, raises risk) or left (green, lowers risk), with the points each one added or took away. The numbers come from the Random Forest itself (`phishing/explain.py`): each tree's prediction is split into a starting value plus one change per split on the URL's path, and the changes are averaged over the trees. They add up exactly to the model's probability. The code reads the feature list from the metadata, so a retrained tree model still works; a model that is not a tree ensemble shows no bars.
- The user can choose "Go back" or "Open anyway".
- A link typed without a scheme, such as `www.google.com`, is scored and opened as `https://`. Browsers open typed addresses over HTTPS. Scoring it as `http://` made the model flag it, because "no HTTPS" is its strongest phishing signal (`www.google.com` scored 100 before this change; it now scores 8).
- **Warning before sending.** If a message you type has a Suspicious or Likely phishing link, it is not sent straight away. A pop-up shows the risky links and your message, with "Don't send" (the default) and "Send anyway". Messages without risky links send at once.
- **Try a link** on the login page checks any link without an account. Type or paste a link, or tap one of five examples (two safe, three phishing-like). It shows the same verdict, gauge, warning signs and score bars as the pop-up. Useful for testing links that are not in the dataset.
- **Safety summary** (sidebar button) counts the links other people sent you: received, looked safe, suspicious, likely phishing, with a bar split by level, a table of the riskiest links (score, verdict, real host, sender, day), and the deployed model's test results.
- The other person's messages show a round initials avatar on the left, outside a grey bubble. Your messages show on the right in a cyan-to-blue bubble with white text.
- The sidebar shows the PhishLens logo, a card with your avatar and name, the **Safety summary** button, **Find someone**, then **Your chats**, then **How link checks work** (the three badges and the model's test results), then Log out. Each chat shows the name, the time of the last message, a one-line preview (links shown as "[link]", "You:" for your own) and, once the model is loaded, a red count of risky links in that chat. The newest chat is first. The open chat is highlighted.
- The chat header shows the other person's avatar, name and username, with a "Links checked by PhishLens" pill (hidden on phones).
- With no chat open, a welcome screen greets you by first name and explains how link checks work.
- The theme (`.streamlit/config.toml`) is a deep navy with a cyan accent. It follows each viewer's light or dark system setting. Text uses Inter and headings use Plus Jakarta Sans. Both fonts are in `static/fonts/` under the SIL Open Font License and are served by Streamlit's static file serving, so no outside font service is used.
- The app never shows emails. Email search is exact match only.

### Demo links

These links are made up. Paste them into a message to try the pop-up.

| Link | Expected level |
|---|---|
| `http://gcash-verify.account-update-secure.xyz/login.php` | High |
| `http://192.168.1.1/login.php` | High |
| `https://bit.ly/abc` | High |
| `login.paypal.com.account-check.example` | High (bare domain, no `http://`) |
| `https://www.google.com` | Low |
| `www.google.com` | Low (scored as `https://`) |
| `https://en.wikipedia.org/wiki/Phishing` | Low (5; Config C gave 44) |
| `https://mail.google.com/mail/u/0/` | Low (5; Config C gave 48) |
| `https://dfa-passport-appointment.com/schedule` | Medium (69; Config C gave 14) |
| `https://elearning.umindanao.edu.ph/login/index.php` | High (82): a real login page the model still flags, see Limitations |

### Performance notes

- Profiles are cached for 30 seconds. The cache clears after a signup.
- The chat list and its previews are cached for about 3 seconds. The cache clears after you send a message.
- Link scores are cached per URL, so the chat, the chat list, the send warning and the summary share them.
- The risky-link counts in the chat list appear only once the model is loaded, so the list never waits for it.
- The phishing model loads in a background thread when the server starts. Sign in never waits for it. A chat with links waits for that load, because each link is scored before it shows.
- The app shows no loading text.
- The conversation refresh reads only the messages.

## Status

**Done.** All milestones in `docs/MILESTONES.md` are checked:

- M0 to M6: scaffold, analyzer, storage layer, accounts, messaging UI, link warning, polish and docs.
- R1 to R5: restructure into a config package plus small apps.
- P1, P2: name and email on accounts.
- U1 to U4: chat list, user search, speed, list layout and avatars.

**Automated tests.** 132 tests pass. They run against `LocalStore` and `streamlit.testing.v1.AppTest`. A guard in `conftest.py` makes any test fail if it tries to create a `FirestoreStore`.

**Not covered or not done:**

- No automated tests run against a real Firestore database.
- CSS and screen rendering (bubbles, avatars, list rows) are not tested automatically.

## Architecture

1. `app.py` sets up the page and picks the login screen or the chat screen.
2. `chat/utils.py` finds URLs in message text with a regex and builds the avatars.
3. `phishing/services.py` loads the model from `phishing/artifacts/` once and scores a URL. It never fetches the URL. `phishing/explain.py` splits one score into per-feature contributions. `phishing/visuals.py` draws the gauge, banner and bars.
4. `core/backends/` has two backends with one interface (`create_user`, `verify_user`, `list_users`, `list_profiles`, `search_users`, `list_conversations`, `list_my_messages`, `send_message`, `get_conversation`): `FirestoreStore` and `LocalStore`. `core/db.py` picks one.
5. `accounts/services.py` hashes passwords with `hashlib.scrypt` and a random salt.

## Project structure

```
phishlens-chat/
  app.py              entry point
  config/settings.py  constants
  core/               db.py, backends/, tests/
  accounts/           models.py, services.py, views.py, tests/
  chat/               models.py, services.py, utils.py, views.py, checks.py, summary.py,
                      links.py, message_ui.py, cache.py, tests/
  phishing/           services.py, explain.py, visuals.py, reasons.py, views.py, artifacts/, tests/
  assets/logo.svg     PhishLens logo (sidebar, login and welcome screens)
  static/fonts/       Inter and Plus Jakarta Sans (SIL Open Font License)
  .streamlit/         config.toml (theme, fonts, static serving), secrets.toml.example
  tests/              whole-app tests (test_app.py, test_new_ui.py) and link tests
  pytest.ini
```

The layout follows the Django idea. It does not use Django.

- `config/` is like `settings.py`.
- `app.py` is like `urls.py` and `wsgi.py`.
- Each app has models, services, views and tests.
- Views call services. Only the view files (`views.py`, `summary.py`, `message_ui.py`), the cache files (`cache.py`, `checks.py`), `core/db.py` and `app.py` import Streamlit.

## Run locally (no setup needed)

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py --server.address 127.0.0.1 --server.port 3000
```

Open `http://127.0.0.1:3000`. Without secrets, the app uses a local file `.local_store.json`.

## Demo accounts (no database needed)

Without a `[firebase]` table, the app stores accounts and messages in `.local_store.json`. On Streamlit Community Cloud that file is lost whenever the app restarts, for example after it sleeps. To keep demo accounts available, list them in the secrets as `[[demo_accounts]]` entries (see `.streamlit/secrets.toml.example`). The app creates any that are missing each time it starts and never changes existing ones. Messages sent during a session are still lost on a restart.

On Streamlit Community Cloud, paste the TOML into App settings > Secrets. Locally, put it in `.streamlit/secrets.toml`.

## Firebase setup (Cloud Firestore)

1. Create a project in the Firebase console.
2. Open Build > Firestore Database. Create a database in production mode.
3. Open Project settings > Service accounts. Click "Generate new private key". A JSON file downloads.
4. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`. Uncomment the `[firebase]` table and paste the values from the JSON file into it. Never leave placeholder values in that table: with a `[firebase]` table the app connects to Firestore.
5. Run the same `streamlit run` command as above.

Never commit `.streamlit/secrets.toml`. It is in `.gitignore`.

## Data model

- `users/{username}`: `name`, `email`, `salt`, `pw_hash`, `created_at`. Old users have no `name` or `email`. The app shows their username.
- `messages/{auto-id}`: `conversation_id`, `sender`, `recipient`, `text`, `created_at`.

`conversation_id` is the two usernames sorted and joined with `__`.
The app queries with one `where('conversation_id','==',...)` and sorts by `created_at` in Python. No composite index is needed.

## Why Firestore and not Realtime Database

- Messages and users are natural documents with simple queries.
- The free tier is enough for a demo.
- Firestore has per-document security rules. This app does not use them: the Admin SDK bypasses rules. Production mode blocks direct client access.
- Realtime Database is simpler for live sync. That benefit is lost here, because Streamlit polls every 3 seconds anyway.
- Streamlit runs on the server, so the Admin SDK with a service account is used. No Firebase client JavaScript is needed.

## Accounts

Firebase Auth is not used. The Admin SDK cannot verify passwords. Sign-in needs the Web API key plus REST or browser JS, which Streamlit does not use. It would also need email verification and reset, so moving to Firebase Auth is the next step for a real product.
Email is only a stored contact field. The app sends and verifies nothing.

## Tests

```
.venv/bin/python -m pytest -q
```

`pytest.ini` sets the test folders (each app's `tests/` plus `tests/`) and puts the project root on the import path.
Tests use `LocalStore` and `streamlit.testing.v1.AppTest`. They need no network and no secrets.

## Limitations

**Model**

- It uses the URL text only. It does not fetch the page. Phishing on a hacked legitimate site, or behind a short clean-looking URL, can be missed.
- Real login pages on subdomains still score High, for example `accounts.google.com/signin` (88), `elearning.umindanao.edu.ph/login/index.php` (82) and `online.bdo.com.ph/sso/login` (83). A subdomain plus a word like "login" looks like phishing to a model that reads only the URL. A list of known, trusted domains would fix these; tuning would not.
- It still leans on HTTPS. Any `http://` link looks risky to it, and HTTPS phishing without a subdomain can pass (3 of 40 outside phishing links scored Low).
- The second dataset is from about 2017, so its phishing is older than PhiUSIIL's.
- Config D catches less PhiUSIIL phishing than Config C (see the trade-off above).
- The model file is 44 MB (300 trees) and takes about 2 seconds to load. It loads in the background when the server starts.
- The dataset was published in 2024. Newer attacker techniques can be missed.
- The dataset is about 57% legitimate and 43% phishing. Real browsing has far fewer phishing links, so real precision can differ from the test results.
- Many test URLs share a registered domain with a training URL (13,244 of 47,074). Grouping the folds by domain lowers F1 from 0.9491 to 0.9397. About 0.01 of F1 comes from known hosting sites.
- A URL-only model has a ceiling. On the format-matched subset, ROC-AUC is 0.7707.
- The outside-URL check is small and hand-written. The model checks no blocklists, domain age or WHOIS data.
- The score is decision support. It is not a verdict.

**App**

- Auth is demo-grade: username and password, scrypt hash, no Firebase Auth, no rate limit, no password reset.
- The warning signs are rule-based from the feature values. They explain the URL, not the model's internal decision. The **What moved the score** bars do come from the model, but they show how this forest splits the score, not what causes phishing.
- The app polls every 3 seconds and reads the whole conversation each time.
- `LocalStore` is for one server process only.
- There is no automated test against real Firestore.
- Link detection for bare domains uses a fixed list of endings. A bare domain with an ending not on the list (for example `.store` is on it, `.bank` is not) is not detected unless it starts with `http://`, `https://` or `www.`.
