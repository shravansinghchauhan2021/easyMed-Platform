# easyMed Telemedicine Platform - Project Report

**Student Name:** Shravan Singh Chauhan  
**GitHub:** [easyMed-Platform](https://github.com/shravansinghchauhan2021/easyMed-Platform)  
**Deployment:** [easymed-platform.onrender.com](https://easymed-platform.onrender.com)

> easyMed is a demonstration / portfolio project. It does not give medical advice, has not been clinically validated and must not be used for real diagnosis or treatment decisions. Parts of it were built with AI-assisted development tools (ChatGPT, Antigravity).

---

## 1. Project Overview
easyMed is a multi-role telemedicine web platform that connects rural doctors, specialists and patients around a shared case. A rural doctor opens a case and chooses a specialty, a specialist of that specialty accepts it, and both discuss it in real-time chat with scans, reports and files attached.

## 2. Key Features
- **Roles and dashboards:** Rural Doctor, Specialist (several specialties), Patient and a CDSS dashboard, each with its own permissions.
- **Case management:** cases move from Pending to Accepted to Completed; a specialist can only accept cases of their own specialty.
- **Real-time chat:** per-case chat over Socket.IO with file attachments.
- **Medical file upload and imaging viewer:** DICOM, EDF, images and PDF files can be attached to a case and viewed in the browser.
- **Reports and summaries:** PDF case reports; AI-generated summaries of a case conversation.
- **AI assistant:** a chatbot (Google Gemini) that can answer questions about the cases the logged-in user is allowed to see. Questions and case details are sent to the AI provider.
- **URD Symptom tool:** a rule-based wizard (branching questions) for urinary, respiratory and diarrhoeal symptoms. It is a teaching aid built from fixed rules, not a validated clinical tool and not machine learning.
- **Registration and password reset by SMS OTP** (Fast2SMS).

## 3. Technology Stack
- **Backend:** Python, Flask, Flask-SocketIO (Eventlet), gunicorn
- **Database:** PostgreSQL on Neon (production), SQLite (local development)
- **File storage:** private Cloudinary storage (files are served only to people on the case)
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5
- **Mobile:** Android WebView wrapper
- **Hosting:** Render (free plan); Android build tested through Google Play closed testing

## 4. Security Work (December 2026)
A security review was carried out and the findings were fixed. Highlights:

- Secrets moved from the code into environment variables.
- Access control: patient files, imaging, reports, chat rooms and the AI assistant are limited to the people involved in a case.
- OTP codes are random, stored only as keyed hashes, expire after 5 minutes, have an attempt limit and are never logged.
- Login throttling, secure session cookies, security headers, an upload type allow-list and size limit.
- Demo accounts are removed from the production server.
- The app fails loudly if the database is unreachable instead of silently switching to a temporary database.

The full list, including what is still open, is in `SECURITY_CHANGES.md`.

## 5. Deployment Status
- **Web platform:** live on Render with a Neon PostgreSQL database and Cloudinary file storage.
- **Android app:** a WebView wrapper (in `MedConnectMobile/`) that completed Google Play's mandatory 14-day closed testing, installed by more than 20 testers. It is **not released to production**: Google requires medical and health apps to be published from an organisation account, and the developer account used is an individual account.

## 6. Known Limitations
- The free hosting plan sleeps when idle, so the first request can take about a minute.
- SMS OTP delivery depends on the SMS provider route and can be delayed.
- Uploads are limited to 10 MB per file.
- No CSRF tokens (SameSite cookies reduce the risk); the login throttle is kept in memory.
- Risk level and predicted condition shown on cases come from simple keyword rules.
- No automated tests for the application itself and no clinical validation.

---
*Updated on December 7, 2026*
