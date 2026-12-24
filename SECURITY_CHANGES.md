# Security changes (December 2026)

## Fixed
- Removed hard-coded Flask secret key, Fast2SMS key, Gemini and SerpAPI keys from the code. They now come from environment variables only.
- Demo accounts with a published password are disabled (and neutralised if they already exist). Turn on only locally with ENABLE_DEMO_ACCOUNTS=true.
- Patient files (/uploads, /medical_file), imaging, reports, AI summary, chat rooms and the chatbot are limited to the people involved in a case.
- Only the right specialty can accept a case, and an assigned case cannot be taken over. Only people on a case can delete it; patients cannot.
- OTP: random from `secrets`, stored server-side as a keyed hash, expires after 5 minutes, 5 attempts, 30-second resend gap, never printed to logs, never sent to the browser. SMS failure is reported honestly.
- Login throttling (5 failures per 10 minutes), new session at login, no stack traces shown to users, password minimum 8 characters.
- Session cookie HttpOnly + SameSite=Lax (+ Secure on Render), security headers, HSTS, no-store caching of patient pages, 50 MB upload limit, risky file types (zip, rar, video, office macros) rejected.
- The fake "AI stroke detection" (result chosen by patient-ID parity) is disabled.
- Live chat messages, usernames and AI answers can no longer run as code in someone's browser (XSS): `static/safe_html.js` escapes typed text and cleans AI answers with DOMPurify.
- Account deletion now removes a patient's messages, images and uploaded files too.
- Privacy policy rewritten to match what the app actually does.
- Android: target/compile SDK 36, allowBackup off, storage permissions trimmed, signing passwords read from keystore.properties (git-ignored).

- Uploaded files (scans, reports, chat attachments) now survive redeploys: a private copy is stored in Cloudinary (`storage.py`, type "authenticated", so there is no public link) and is served only through the existing access-checked routes. Needs the `CLOUDINARY_URL` environment variable; uploads are limited to 10 MB per file on the free plan.

## Still true (not fixed by this update)
- No CSRF tokens (SameSite=Lax cookies reduce the risk).
- Login throttle is in memory: it resets on restart and works per server process (the app runs one worker).
- AI assistant sends questions and case details to Google Gemini / OpenAI (disclosed in the privacy policy).
- "Risk level" and "predicted condition" come from simple keyword rules, not machine learning. Do not describe them as AI diagnosis.
- No clinical validation.
