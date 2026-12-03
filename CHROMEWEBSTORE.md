# Chrome Web Store Listing: Fantasy Football Schedule Luck

> Last Updated: 2026-12-03
>
> **Live:** https://chromewebstore.google.com/detail/fantasy-schedule-luck/aafakedchiniicgoplifmjhenajdkpfe (version 0.2.3, public)

Everything the Chrome Web Store Developer Dashboard asks for, ready to copy and paste, plus the version history and review notes. Keep this file up to date whenever the extension changes. Images are in [`chrome_store/images/`](chrome_store/images/). The upload file is made by:

```
uv run python chrome_store/build_zip.py
```

That writes `dist/fantasy-schedule-luck-<version>.zip`. It checks the manifest against the store's limits and leaves out tests, `package.json` and the README.

---

## Store Listing

**Extension Name** (from the manifest, max 75 characters):
Fantasy Football Schedule Luck

**Short Description** (from the manifest, max 132 characters, currently 110):
> See how much schedule luck shaped your ESPN fantasy football season: playoff odds, luck and what-if schedules.

**Detailed Description** (the store strips Markdown, so this is plain text):
```
Scored a ton of points and still missed the playoffs? Find out how much of your ESPN fantasy football season came down to schedule luck.

Fantasy Football Schedule Luck takes every team's real weekly scores from your ESPN league and replays them against 100,000 random schedules that keep your league's real format: divisions, number of playoff spots and tiebreakers. Then it shows:

• Where each team finishes: each team's spread of final seeds across all those schedules
• Playoff odds: how often each team makes the playoffs, with your league's format spelled out
• Schedule luck: each team's actual win % vs. the win % its scores earned, so you can see who got lucky and who got robbed
• What if you had their schedule?: any team's record with every other team's real schedule, next to its actual record
• A week-by-week view showing how the luck built up over the season
• A table of every team's numbers, which you can download as a spreadsheet (CSV)

Download the full-season report as a PDF and share it in your league chat, or save it as a web page that works offline.

HOW TO USE
1. Log in to ESPN and open your league on fantasy.espn.com.
2. Click the extension's icon. Your league fills in automatically.
3. Click Build report. It takes a few seconds.

Works with public and private ESPN fantasy football leagues.

PRIVACY
Everything runs in your browser. There's no server, no account and no tracking. Your ESPN login is only used to load your league from ESPN, exactly like viewing your league normally, and it never leaves your browser. The code is open source: https://github.com/fajardgb/espn-fantasy-football-schedule-permutations

PERMISSIONS
When you install it, Chrome says the extension can "read and change your data on fantasy.espn.com and lm-api-reads.fantasy.espn.com". That's needed to load your league's schedule and scores from ESPN, using your ESPN login for private leagues. The extension can't see any other website, and it doesn't read or change ESPN pages.

SUPPORT
Found a bug or have an idea? Open an issue at https://github.com/fajardgb/espn-fantasy-football-schedule-permutations/issues

What's new in 0.2.5: reports for past seasons work again (ESPN keeps them at a different address).

Not affiliated with or endorsed by ESPN.
```

**Category:** Sports

**Single Purpose** (Privacy tab):
```
Builds a schedule-luck report for the user's ESPN fantasy football league: it downloads the league's schedule and weekly scores from ESPN and simulates alternative schedules to show playoff odds and how much luck affected each team's record.
```

**Primary Language:** English

---

## Graphics & Assets

| Asset | Dimensions | Status | Filename |
|-------|-----------|--------|----------|
| Store Icon | 128×128 PNG | ✅ Ready (new for 0.2.4) | `chrome_extension/icons/icon128.png` |
| Screenshot 1 | 1280×800 | ✅ Ready (refreshed for 0.2.5) | `chrome_store/images/screenshot-1-playoff-odds.png` |
| Screenshot 2 | 1280×800 | ✅ Ready (refreshed for 0.2.5) | `chrome_store/images/screenshot-2-luck.png` |
| Screenshot 3 | 1280×800 | ✅ Ready (refreshed for 0.2.5) | `chrome_store/images/screenshot-3-what-if.png` |
| Screenshot 4 | 1280×800 | ✅ Ready (refreshed for 0.2.5) | `chrome_store/images/screenshot-4-pdf.png` |
| Screenshot 5 | 1280×800 | ✅ Ready (refreshed for 0.2.5) | `chrome_store/images/screenshot-5-popup.png` |
| Small Promo Tile | 440×280 | ✅ Ready (refreshed for 0.2.5) | `chrome_store/images/promo-small-440x280.png` |
| Marquee Promo Tile | 1400×560 | ⬜ Not created (optional) | |

### Screenshot Notes
Upload them in numbered order. All of them come from the anonymized demo league (team names "Owner 1" to "Owner 12"), with no ESPN logos or real names.
1. Playoff odds, with the league's format listed above the chart
2. The schedule luck scatterplot (actual vs. expected win %)
3. "What if you had their schedule?" for one team, with the note on self-matchups
4. The three PDF pages
5. The popup on a league page, with the three steps to use it

Remake all of them (and the promo tile) with one command whenever the report, popup, name or icon changes. It needs Google Chrome and takes about 15 seconds:
```
uv run chrome_store/make_images.py
```
It runs the real extension pages against the anonymized demo league, so the images always match the current code.

---

## Permissions Justification

Paste these into the Privacy tab's justification fields.

| Permission | Type | Justification |
|------------|------|---------------|
| `cookies` | permissions | Private ESPN fantasy leagues only share their data with logged-in members. The extension reads the user's ESPN login cookies (espn_s2 and SWID) on fantasy.espn.com so it can request the user's own league data from ESPN, and so the popup can show whether the user is logged in. The cookies are only sent to ESPN and are never stored or sent anywhere else. |
| `activeTab` | permissions | When the user clicks the extension's icon on their ESPN league page, the extension reads that tab's address to fill in the league ID and season automatically. It does not read page content and has no access to other tabs. |
| `https://fantasy.espn.com/*` | host_permissions | Needed to read the ESPN login cookies for that site (see the cookies justification). The extension does not read or change ESPN pages. |
| `https://lm-api-reads.fantasy.espn.com/*` | host_permissions | ESPN's fantasy data service. The extension downloads the user's league settings, schedule and weekly scores from it to build the report. No other sites are accessed. |

The dashboard has one field for all host permissions. Paste the two host_permissions rows together:
```
fantasy.espn.com: needed to read the ESPN login cookies for that site (see the cookies justification); the extension does not read or change ESPN pages. lm-api-reads.fantasy.espn.com: ESPN's fantasy data service, from which the extension downloads the user's league settings, schedule and weekly scores to build the report. No other sites are accessed.
```

**Are you using remote code?** No, I am not using remote code.
(Explanation, if asked: all code, including the Plotly and jsPDF libraries, ships inside the extension package. The saved web page also carries its own copy of Plotly instead of loading it from the internet.)

---

## Privacy & Data Use

### Data Collection

**Does the extension collect user data?** Only authentication information, and only to send it to ESPN. The developer never receives any data.

| Data Type | Collected? | Transmitted Off-Device? | Purpose | Shared with Third Parties? |
|-----------|-----------|------------------------|---------|---------------------------|
| Personally identifiable info | No | | | |
| Health info | No | | | |
| Financial info | No | | | |
| Authentication info | Yes (ESPN login cookies) | Only to ESPN, with the request for the user's league data | Loading private leagues | No |
| Personal communications | No | | | |
| Location | No | | | |
| Web history | No (it reads the active tab's address only when the icon is clicked, to fill in the league ID, and keeps nothing) | | | |
| User activity | No | | | |
| Website content | No | | | |

In the dashboard, check **Authentication information** only.

### Data Use Certification
- [x] I do not sell or transfer user data to third parties, outside of the approved use cases
- [x] I do not use or transfer user data for purposes that are unrelated to my item's single purpose
- [x] I do not use or transfer user data to determine creditworthiness or for lending purposes

---

## Privacy Policy

**Privacy Policy URL:**
```
https://github.com/fajardgb/espn-fantasy-football-schedule-permutations/blob/main/PRIVACY.md
```
Source: [`PRIVACY.md`](PRIVACY.md). It's live once pushed (checked 2026-11-17: loads). Keep it consistent with the data table above.

---

## Distribution

**Visibility:** start with **Unlisted** (installable only by people with the link) to try the published version, then switch to **Public**.
**Regions:** All regions

## Developer Info

**Publisher Name:** the name on your Chrome Web Store developer account
**Contact Email:** the email on your developer account. It's shown publicly on the listing, and Google sends review and policy notices to it, so use one you check.
**Support URL:** https://github.com/fajardgb/espn-fantasy-football-schedule-permutations/issues
**Homepage URL:** https://github.com/fajardgb/espn-fantasy-football-schedule-permutations

---

## Version History

| Version | Date | Changes | Status |
|---------|------|---------|--------|
| 0.2.5 | 2026-12-03 | Past seasons: when ESPN refuses a past season at the usual address, the report and the popup's league check read it from the league's history (same ESPN host, no new permissions). Screenshots now show teams Owner 1 to Owner 12. | Not yet submitted |
| 0.2.4 | 2026-12-03 | Renamed from Fantasy Schedule Luck to Fantasy Football Schedule Luck. New icon: a football arcing up the three bars. No changes to permissions or features. | Submitted 2026-12-03 |
| 0.2.3 | 2026-11-17 | Sections reordered (where each team finishes, playoff odds, schedule luck, what if, table). The league's playoff format is spelled out under Playoff odds. Table downloads as CSV. The "what if" view explains self-matchups. Saved web pages carry their own Plotly (work offline, nothing loaded from other sites). The developer README is left out of the package. | Published 2026-11-18 (unlisted, then public) |
| 0.2.2 | 2026-11-11 | First store submission. Permissions narrowed to `cookies` + `activeTab` and the two ESPN hosts. Manifest description shortened to fit the 132-character limit. | Approved; replaced by 0.2.3 |

## Publishing an update
1. Raise `version` in `chrome_extension/manifest.json`. Every upload needs a higher version than the last.
2. Run `uv run python chrome_store/build_zip.py`.
3. Add a Version History row above. If features, the name or the icon changed, update the detailed description and run `uv run chrome_store/make_images.py`.
4. Upload the new zip on the Package tab and submit for review.

---

## Review Notes

### Known Issues / Limitations
- **ESPN name:** "ESPN" appears in the description only to say which site the extension works with, and the listing says it isn't affiliated with ESPN. The extension's name, icon and screenshots don't use ESPN's name or logos. If a reviewer flags a trademark issue anyway, reword the summary to "for ESPN fantasy football leagues" or similar.
- **Login cookies:** the cookie values are visible in the popup (masked unless the user clicks Show values) and can be copied with **Copy as .env** for the optional Python tool. This is a user action, and the privacy policy tells users to treat the copied text like a password.
- **Football only:** basketball, baseball and hockey leagues get a message saying only football is supported.

### Rejection History
None so far.
