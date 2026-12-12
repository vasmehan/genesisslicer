# GenesisSlicer progress site

A static site: plain HTML, CSS and a little JavaScript. No build step, no server code.

## Files

| File | What it is |
| --- | --- |
| `../index.html` | The page and its fixed text (live results, goal, architecture, measurement, testers, risks). It sits at the top of the project so genesisslicer.com opens it |
| `index.html` | Only sends old links to the page above |
| `assets/data.js` | **Everything you update**: phase status and progress, funding, budget, links, testers, updates log |
| `docs/plan.html` | The full project plan as a web page, linked from the site footer as "Full plan" |
| `docs/GenesisSlicer-project-plan.pdf` | The same plan as a PDF, with a table of contents and each chapter on a new page |
| `docs/GenesisSlicer-campaign-text.pdf` / `.md` | The crowdfunding campaign text, to paste into the platform you pick |
| `assets/app.js` | Draws the tracker, funding bar, budget table and updates from `data.js`. No need to edit |
| `assets/styles.css` | Look and feel; follows the visitor's light or dark mode |
| `assets/favicon.svg` | Browser tab icon |

## Updating progress

Open `assets/data.js` in any text editor and change the values:

- **Phase status**: set `status` to `planned`, `next`, `in-progress`, `passed` or `failed`, and `progress` to 0–100.
- **When a gate is met or missed**: change the status and write one line in that phase's `note`.
- **New update**: add an entry at the top of `updates` with `date`, `title` and `text`.
- **Campaign launched**: put its URL in `links.campaign`, and set `funding.goal`. Update `raised` and `backers` now and then.
- **Costs**: `estimate` holds the headline totals, `budget` the per-phase table, `team` the people.
- **Testers**: set `community.open` to `true` and `community.signup` to your form link when applications open.
- **First 30 days**: `nextSteps` lists the steps with `when`, `title`, `cost` and `status` (`done`, `now` or `next`). Move each one forward as it happens.
- **Spending**: add one line per expense to `ledger`, newest first, e.g. `{ date: "2027-01-05", item: "Digital scale", category: "Equipment", amount: 32 }`. The site adds up "Spent so far" by itself. Only enter real expenses with a receipt.
- **Open project**: `openProject` lists how the project runs in public. Switch an item from `planned` to `live` only once it really exists (for example when the repository is public or the first vote is held).
- `startDate` drives the "Day N" counter at the top. Set it to the day the project really starts in public.
- Change `lastUpdated` each time.

Anything in `[square brackets]` is a placeholder for you to fill in.

## Free hosting options

Upload the whole folder (keep the `assets` folder next to `index.html`):

- **Netlify Drop**: drag the folder onto app.netlify.com/drop.
- **Cloudflare Pages**: create a project and upload the folder directly.
- **GitHub Pages**: put the files in a repository and turn on Pages in its settings.

To preview locally, open `index.html` in a browser.

## Before you publish

- The site is a proposal: nothing has been printed or measured yet, and it says so. Keep it that way until real results exist.
- The patent note at the bottom is not legal advice. A patent attorney should look at IBM's US 12,623,410 before launch.
- If you ever want funders to own a share of the project or its profits, talk to a lawyer first: that is an investment under US securities rules, not a donation.
