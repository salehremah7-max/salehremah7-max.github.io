# Saleh Remah — UI/UX portfolio

Static site served by GitHub Pages.

- `projects.json` — the project list the page renders.
- `scripts/sync_behance.py` + `.github/workflows/sync-behance.yml` — every 6 hours, reads the Behance feed for `salehremah`, adds any new project to `projects.json` and downloads its cover into `img/`. Run it by hand from the **Actions** tab → *Sync Behance projects* → **Run workflow**.
