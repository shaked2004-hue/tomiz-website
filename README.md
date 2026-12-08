# tomiz-website

The TomiZ site (tomizs.com). Static HTML, hosted on Netlify.

- Edit content in `src/` (shared header/contact/footer, one file per page in `src/pages/`, articles in `src/articles.json`).
- Run `python3 build.py` for a draft build (draft banner, noindex) or `python3 build.py --live` for production, then commit the generated pages.
- Forms post to the Make webhook in `src/webhook.txt`.
- Webinar campaign pages (`/webinar/`, `/webinar/thanks/`): source in `src/webinar/`, styles/script in `assets/webinar.css` and `assets/webinar.js`. They have no site nav, are always noindex and stay out of the sitemap. Sign-ups go to the same Make webhook as the site's forms (`src/webhook.txt`), marked by `source`; a separate webhook can be set in `src/webinar/webhook.txt` or `TOMIZ_WEBINAR_WEBHOOK`. The build also writes the calendar file `files/tomiz-webinar-2026-12-01.ics`.
- ICX 2027 booth game (26.1.2027): `game.html` (served at `/play`, the roll-up QR code points there) and `leaderboard.html` (served at `/board`, the booth screen). Both are standalone files outside `build.py`, noindex and not in the sitemap; the `/play` and `/board` rewrites are in `netlify.toml`. Each file has one `WEBHOOK_URL` constant at the top (Make scenarios "ICX 2027 – משחק דוכן: submit / leaderboard", data store `icx_booth_game`); leave it empty for demo mode, which keeps scores in localStorage. The print-ready QR code is in `files/icx/`. The prompt bank the game links to is `prompts/index.html` (`/prompts/`), also standalone; its prompts are a `GROUPS` array at the bottom of the file, and its QR code for the gift card is `files/icx/tomiz-prompts-qr.*`.
