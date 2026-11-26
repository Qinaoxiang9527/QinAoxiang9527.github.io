# Google Scholar citation updates

## What is configured

- Public profile: <https://scholar.google.com/citations?user=CDYED3wAAAAJ>.
- `_data/scholar.json` supplies the profile ID to both the collector and frontend.
- The homepage shows total citations, each matched paper's citations, and the UTC
  date of the last successful collection. Totals cover the whole Scholar profile,
  not just the papers featured on the homepage.
- Existing papers are matched by their verified Scholar publication IDs. A new
  card without an ID is matched by its full title (case, whitespace and dash
  variants normalized). Ambiguous or absent matches display **—**, not zero.
- The ICLR manuscript is currently absent from the public profile. Its full title
  is already configured, so it can start displaying a count after it appears on
  Scholar. Do not manually fabricate a count or treat an unlisted paper as uncited.
- A dated, genuine initial snapshot is bundled in `assets/data/scholar.json`.
  The browser also requests the newest snapshot from `google-scholar-stats` and
  displays whichever valid snapshot is newer. No Google request is made by visitors.

## GitHub Actions

`.github/workflows/google_scholar_crawler.yaml` runs:

- on a push to `main` changing the workflow, collector, Scholar config, paper
  content or frontend script (including the initial deployment);
- daily at **08:17 UTC / 16:17 Asia/Shanghai**;
- manually from **Actions → Update Google Scholar citations → Run workflow**.

It uses only the built-in `GITHUB_TOKEN` with job-scoped `contents: write`. No
Google password, personal access token or `GOOGLE_SCHOLAR_ID` secret is required.
After testing and successful collection, it creates/updates a data-only
`google-scholar-stats` branch with a normal, non-force push. It does not alter
`main`, the user's source files, or the GitHub Pages publishing branch.

**Failure behavior:** Google rate limits, CAPTCHA, network errors, incomplete pages
or changed markup fail the run before publication. The last successful remote
snapshot remains available. If the browser cannot reach that snapshot, the
bundled fallback is shown with its original date. This is a daily sync attempt,
not guaranteed real-time data. No CAPTCHA bypass or proxy rotation is used.

Scheduled runs can be delayed. GitHub can also disable scheduled workflows in a
public repository after 60 days without activity; re-enable it in Actions if
necessary. See [GitHub's schedule documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

## Publish the pending cards and citation feature

Run from this checkout, after reviewing `git diff`:

```sh
cd ~/Desktop/homepage/acad-homepage.github.io
git add .gitignore README.md .github/workflows/google_scholar_crawler.yaml \
  _data/scholar.json _includes/fetch_google_scholar_stats.html \
  _includes/scripts.html _pages/about.md assets/css/main.scss \
  assets/js/scholar-stats.js assets/data/scholar.json \
  google_scholar_crawler docs/publication-thumbnails.md \
  docs/citation-updates.md images/publications
git diff --cached --stat
git commit -m "Add publication thumbnails and automatic citation updates"
git push origin main
```

Wait for both **pages-build-deployment** and **Update Google Scholar citations**
to succeed in Actions. The latter creates the data branch on its first successful
run. The existing Pages configuration stays **main / (root)**; do not switch
Pages to `google-scholar-stats`. The computer does not need to stay running.

If Actions reports a write-permission error, inspect repository/organization
policy under Settings → Actions → General → Workflow permissions. Do not add a
personal token as a workaround. If Scholar collection fails, the website can
still deploy and display the bundled dated snapshot.

## Local verification and maintenance

In an isolated Python 3.12 environment:

```sh
python -m pip install -r google_scholar_crawler/requirements.txt
python -B -m unittest discover -s google_scholar_crawler -v
node --test google_scholar_crawler/test_frontend.cjs
python -B google_scholar_crawler/main.py --output /tmp/gs_data.json
RUBYOPT="-r$(pwd)/_plugins/ruby_compat" bundle exec jekyll build --trace
```

Tests use synthetic HTML and a disposable **local** bare Git repository; they
never push to GitHub. Only the collection command reads the public Scholar page.
`publish.sh` is intended for the Actions checkout, not manual use in this worktree.
Review a newly collected JSON before replacing the bundled fallback. Keep its
actual collection timestamp; do not relabel old counts as newly collected.
