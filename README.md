# Family Movie Night

Open the Netlify site to use family sharing. Static copies, including GitHub Pages, support browser-local ratings only.

## Enable family sharing

1. In the Netlify project, open **Project configuration → Environment variables**. Add **FAMILY_PASSWORD** with one shared, unique password of at least 8 characters. Make it available to Functions in the production context only. Mark it as secret if available. Keep it out of Git, HTML, screenshots and chat.
2. Deploy the updated main branch. Netlify installs the locked dependencies, copies the page to dist and bundles the family function. The function uses the site's Netlify Blobs storage. No separate database token is required.
3. On the Netlify URL, select **Family sign-in**. Optionally rename the five profiles through **Watched → Individual → Rename family members**. Use **Rate as** to set a default on each device. Whole family is the initial default.
4. On each device with existing scores, use **Family settings → Import local ratings** in the original browser on the original Netlify URL. Check the profile order first. Cancel if the positions differ. The import fills missing scores by profile position and movie, keeps existing shared scores and leaves local copies intact. It also adds custom movies. Reimporting can restore deliberately cleared scores.
5. Verify with two browsers. Rate a movie on one, then use **Family settings → Refresh** on the other and check **Already Rated**. Signed-in devices refresh on page load, after saving and when returning to the tab after five minutes without a sync request (with dialogs closed). There is no periodic polling. Changes to different ratings merge. The last successful edit to the same score wins.

## Privacy and recovery

One password grants full household editing access. Profiles are labels, not separate accounts. The 95 imported scores and their attribution to Aidan are included in the website source. Only the additional shared records are behind sign-in. The site uses external poster providers that may receive movie titles or IDs. Sign out on shared devices. Sessions expire after seven days. Change the password and redeploy to invalidate old sessions. This preserves the site's Blobs store. Signing out returns to the browser's original separate local library.

If access fails, confirm the production deployment includes the family function and password. Refresh to verify uncertain writes before retrying. Local edits while signed out require explicit import. A different browser or hostname cannot read the original browser's local storage.

## Local checks

Use Node 22.12 or newer. Run `npm ci` then `npm test`. Tests use temporary data with the local Netlify Blobs server. For the local-only UI, run `python3 -m http.server 8000 --bind 127.0.0.1` in the repository root.

## Movie catalog

The app includes 405 recommendation candidates, 95 movies rated by Aidan before browser or household edits. The 325 additional films use curated summaries, genres and mood tags. Movie IDs, runtimes, directors and IMDb score snapshots were matched using the [IMDb Top 5000 CSV](https://github.com/TiagoAdriaNunes/imdb_top_5000/tree/main/app/data). Missing Rotten Tomatoes scores link to a search. Posters use external image providers with a title fallback.

To refresh the additional films locally, run `python3 scripts/refresh_movies.py` with Python 3.9+ or supply a local copy of results_with_crew.csv as the argument. Review the diff and run `npm test`. This refresh keeps the existing title and year keys for saved ratings. It never runs on a visitor’s device or during a Netlify build.

## Quick Rate

Under Already Rated, choose a name in Quick Rate. Tap a number from 1 to 5 to save an individual score. Choose Only movies I haven’t rated to resume later. Select Off to view all scores or edit and clear ratings. The Quick Rate name is independent of Who’s watching and the profile used in the regular rating dialog. Sign in before rating to share scores across devices. Each changed shared score sends one edit request.

Watched movies without scores are excluded from recommendations and contribute no ratings. Use `python3 tests/quick.py` to check the workflow on mobile and desktop with Playwright and Chromium.

## Tonight’s 5

The home screen shows five unwatched movies for the selected viewers. Predicted fit comes first. Among close matches, the app favors different themes and avoids filling the lineup with one genre. There is no genre quota.

Use **Show 5 More** for a new set, or mark **Interested** on up to four movies to keep them and find similar options for the remaining spots. **Pick one for us** chooses from marked movies, or from all five if none are marked. Marking all five also offers the picker. **Previous picks** restores the previous lineup. **Start over** resets the shortlist and skipped movies.

The shortlist stays in this browser for each viewer combination until 4 a.m. local time. Interested selections do not change family ratings or trigger sync. Use **Watched** and choose a rating to move a movie to **Already Rated**. **Browse All** offers the full searchable catalog.

Run `python3 tests/tonight.py` with Python Playwright and Chromium for local browser tests.

## Personalized recommendations

Choose who is watching by toggling names. Everyone restores all five viewers. This selection applies to the current page and is independent of the profile used to save a rating. Changing viewers returns the sort to Best fit.

The 95 imported scores belong to the first profile (Aidan). Editing one replaces that score and restoring it removes the override. For each movie a viewer’s own rating takes priority, followed by an explicit family rating and then Aidan’s imported rating, including edits. Other viewers see the fallback without receiving personal ratings. An individual score removes that movie from the viewer’s fallback data. Profiles with no ratings share one fallback prediction, omitted when Aidan is already watching. The displayed score averages the resulting predictions. Ranking also favors agreement and mixes genres among close matches on the first page. The Browse All picker randomly chooses from the ten best unwatched matches after filtering. Predictions never write ratings or make network requests.

With Python Playwright and Chromium installed, run `python3 tests/viewers.py` for mobile and desktop checks with simulated profile data.
