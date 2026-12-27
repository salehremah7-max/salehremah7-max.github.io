# Saleh Remah — UI/UX portfolio

Static site served by GitHub Pages.

- `projects.json` — the project list the page renders. A case study has `"featured": true` and a `"layout"`: `stage` (the turning tee and its `parts`), `half` (one `image`) or `phones` (a row of `screens`). Every other project is a card under "Other work". A project's Arabic texts sit under its `"ar"`; the rest of the Arabic is `AR` inside `index.html`. To take a project off the site give it `"hidden": true`: if you delete it, the sync adds it again.
- `motion.css` + `motion.js` — the motion layer (headlines, the English/Arabic line in the hero, nav dot, the turning RAWY tee). Off for visitors who ask for reduced motion.
- `scripts/sync_behance.py` + `.github/workflows/sync-behance.yml` — every 6 hours, runs `scripts/test_sync.py`, then reads the Behance feed for `salehremah`, adds any new project to `projects.json` and downloads its cover into `img/`. Run it by hand from the **Actions** tab → *Sync Behance projects* → **Run workflow**.
- A new Behance project does not show up? Open **Actions** → *Sync Behance projects*. GitHub turns the schedule off after 60 days without a commit: press **Enable workflow**. If the log says "title unreadable", Behance hid an Arabic title: add the project to `projects.json` by hand.
