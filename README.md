# SKY — The Family Edition

A silent, 16:9 family screensaver. No Pixel, paid model or API key is required.

## One-time deployment (dedicated public repository)

1. Create a new **public** repository, for example `sky-screensaver`, with default branch `main`. Do not change an existing Pages repository's publishing source.
2. Extract this ZIP and commit all files, preserving `site/`, `scripts/` and the hidden `.github/workflows/` directory. GitHub's browser upload may omit hidden directories: verify the workflow file is present or create it using Add file > Create new file.
3. Under repository **Settings > Pages > Build and deployment > Source**, select **GitHub Actions**.
4. In **Actions**, open **SKY family wall — update and deploy**, then **Run workflow** on `main`. If the push-triggered run was already successful, no additional run is necessary. Verify both build and deploy jobs are green. Repository policies must allow GitHub Actions and the workflow's contents/pages write permissions.
5. Open the Pages URL shown in the deployment job and append `SKY-ss.html` (for example `https://YOUR-USERNAME.github.io/sky-screensaver/SKY-ss.html`). Use the verified URL in Dashboard Screen Saver on the TV.

The workflow runs at 06:00, 07:00 and 08:00 IST daily (best-effort scheduling). It explicitly deploys Pages, rather than relying on a bot commit to trigger a second build. Standard hosted runners and Pages for public repositories are free under current terms. GitHub may delay or disable schedules under its policies; review Actions if data stops updating.

## What updates

- The clock runs in IST; the page queries Open-Meteo on launch and every 30 minutes. Stale weather is marked; API failures never invent values. Open-Meteo is free for noncommercial use; attribution: https://open-meteo.com/.
- Each day selects a new primary fact, story, destination, quiz, word and wellness tip from 32 editorial entries per category (192 total). Seven recent sets rotate during a session. Primary entries do not repeat in a rolling 30-day span; replay of recent entries is intentional. The editorial bank repeats after 32 days; this is not an unlimited AI-generated 70-item daily feed.
- GitHub Actions tries to enrich the day's primary fact, story and destination with appropriately licensed Wikimedia photos; it adds a family-filtered on-this-day history item if available. The feed is not human-reviewed; a simple allow/deny filter is not a complete content safety guarantee. Photo credits and source/licence links appear when available. The Wikimedia API uses best-effort access; it may change or fail.
- The browser checks `SKY-ss-data.json` on launch and every five minutes and applies new content at the next complete rotation. Local storage is used when permitted. Built-in editorial fallback is always available. Offline fallback applies after the HTML has loaded; an uncached initial page load still requires network access.
- Festival countdowns include fixed-date Indian national holidays and Christmas; movable festivals and multilingual features are not included in V1. Night dimming after 10 PM; no audio.

## Local tests

`python scripts/sky_ss_update.py --offline --date 2026-12-12`

`python scripts/test_sky_ss.py`

Optional Chromium rendering QA: install Playwright and Chromium and run `SKY_PREVIEW_DIR=./previews python scripts/test_browser.py`. This uses simulated responses to test layouts, clock-driven rotation, quiz reveal, weather and fallback, not live endpoints.

Live API requests and GitHub Pages deployment were not verified in the development environment. No existing repositories were changed. The first cloud run and an on-TV test are required to verify end-to-end functionality.

## Sources and attribution

Editorial items include Wikipedia topic links for further reading; they are not represented as independently fact-checked against multiple sources. The optional on-this-day feed includes Wikimedia text, under CC BY-SA 4.0 where applicable (https://creativecommons.org/licenses/by-sa/4.0/); see linked article for attribution and history. Wikimedia photos carry their individual licence and attribution; fallback landscape is an original illustrative SVG, not an actual location photograph.

## V1.1 cloud verification

The workflow now checks real Open-Meteo, MediaWiki image metadata and Wikimedia history JSON responses before publishing. The Actions summary shows individual PASS/FAIL results. Failed external APIs do not block editorial fallback deployment; the live check must still pass before claiming integration is verified. After publishing, a separate step requests the actual HTML and JSON over HTTPS and confirms the daily content date and categories. The Wikimedia history feed uses the wiki-domain REST endpoint to avoid the deprecated API Portal route.

## Repository upload status

The standalone preview is available as `SKY-ss.html` at the repository root. The complete V1.1 deployment package is still required for the scheduled updater, JSON data, and GitHub Actions deployment described above. For an immediate static preview, Pages can serve `main` / `(root)`; for the autonomous version, upload the complete package and switch the Pages source to GitHub Actions. The live Pages URL is not verified until deployment succeeds.
