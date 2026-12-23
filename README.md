# easyMed

A telemedicine web platform that connects **rural doctors**, **specialists** and **patients** around a shared case: the rural doctor opens a case, a specialist of the right specialty accepts it, and both discuss it in real-time chat with scans, reports and files attached. Built with **Flask, Flask-SocketIO and PostgreSQL**, with an Android WebView wrapper.

> Built with AI-assisted development (ChatGPT and Antigravity). The product ideas, workflow and customisation are mine; I reviewed, hardened and deployed the code myself, including a security pass described below.

## Live demo
- Web app: https://easymed-platform.onrender.com
- Runs on Render (free plan) with a Neon PostgreSQL database. The free plan sleeps after inactivity, so the first request can take about a minute.
- Registration and password reset send a one-time code by SMS (Fast2SMS) to the mobile number. For that reason there is **no public demo login**: demo accounts with a published password are deliberately disabled, because the app handles medical data. Run it locally to try every role (see below).

## What it does
- **Roles:** Rural Doctor, Specialist (several specialties), Patient and a CDSS dashboard, each with its own dashboard and permissions
- **Case workflow:** a rural doctor creates a patient case and picks a specialty; a specialist of that specialty accepts it; the case moves through pending, active and completed
- **Real-time chat** per case (Socket.IO) with file attachments
- **Medical imaging upload** (DICOM, EDF, images, PDF) and an image viewer. Files are kept in private Cloudinary storage so they survive redeploys, and are served only to people on the case
- **PDF reports and AI-generated case summaries**
- **AI assistant / chatbot** (Google Gemini) that can look up the cases the logged-in user is allowed to see; voice input in the browser
- **Notifications**, analytics page and case history
- **Mobile app:** an Android WebView wrapper in `MedConnectMobile/`
- A keep-awake background pinger so the free Render instance does not sleep, with a pause from 1 am to 7 am India time to save free hours

## Security work (December 2026)
I audited the project and fixed what I found. The full list is in [SECURITY_CHANGES.md](SECURITY_CHANGES.md). The main points:
- Secrets moved out of the code into environment variables
- **Access control:** patient files, imaging, reports, chat rooms and the chatbot are limited to the people on a case (fixes insecure direct object references)
- OTP: random code from `secrets`, stored only as a keyed hash, 5-minute expiry, attempt limit, resend gap, never logged
- Login throttling, session cookie flags, security headers, upload type allow-list and size limit
- The app now **fails loudly** if PostgreSQL is unreachable instead of silently switching to a temporary database
- A privacy policy that matches what the app really does (`/privacy`)

## Known limitations
These are real and I list them on purpose:
- Uploads are limited to 10 MB per file (Cloudinary free plan). If Cloudinary is not configured the app keeps files on the local disk only, and Render wipes that on every redeploy
- No CSRF tokens (SameSite cookies reduce the risk); the login throttle is in memory
- "Risk level" and "predicted condition" are simple keyword rules, **not** machine learning or clinical advice
- The AI assistant sends the question and case details to Google Gemini
- No clinical validation: this is a portfolio project, not a medical device
- Not published on Google Play: Google requires an organisation account for health apps

## Tech stack
Python 3, Flask 3, Flask-SocketIO (Eventlet), gunicorn, PostgreSQL (psycopg2), Cloudinary (private file storage), SQLite for local development, ReportLab (PDF), Google Gemini, Fast2SMS, HTML/CSS/JavaScript, Android (Java WebView).

## Run the tests
The tests cover login, OTP, case access and the case flow. They use a temporary database and never contact the live site, SMS, Cloudinary or AI services.
```
pip install -r requirements-dev.txt
python -m pytest tests
```
To run them on PostgreSQL, set `TEST_DATABASE_URL` to an empty test database first.

## Run locally
Requires Python 3.11+.
```
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```
The app reads its settings from environment variables (it does not load a `.env` file). For local mode with demo accounts, a temporary SQLite database and the OTP printed to the console (never use this on a public server), set these in the same terminal and start it (Windows `cmd` syntax):
```
set SECRET_KEY=any-long-random-text
set ENABLE_DEMO_ACCOUNTS=true
set ALLOW_SQLITE_FALLBACK=true
set ALLOW_OTP_CONSOLE_FALLBACK=true
python app.py
```
Open http://localhost:5000

Production start command (as on Render): `gunicorn --worker-class eventlet -w 1 app:app`

### Environment variables
See `.env.example` for the full list. Main ones: `SECRET_KEY`, `DATABASE_URL` (PostgreSQL), `CLOUDINARY_URL` (private file storage), `FAST2SMS_API_KEY`, `GEMINI_API_KEY`, `ALLOWED_ORIGINS`.

## Project layout
```
app.py                 routes, Socket.IO events, database, OTP, access control
storage.py             durable private file storage (Cloudinary) with a local cache
backend/chatbot_logic.py   AI assistant logic
templates/ static/     pages and front-end assets
MedConnectMobile/      Android WebView app
SECURITY_CHANGES.md    what was fixed and what is still open
```

## Disclaimer
easyMed is a demonstration project. It does not give medical advice and must not be used for real diagnosis or treatment decisions.
