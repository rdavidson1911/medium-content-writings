# medium-content-writings

**Git source of truth** for Robert Davidson (R. Davidson 1911) Medium posts: claim-safe prose, ROI ledgers, charts, and Medium Import HTML.

- **Pages (import host):** https://rdavidson1911.github.io/medium-content-writings/
- **Publish runbook:** [docs/PUBLISH.md](docs/PUBLISH.md)
- **Live URL log:** [docs/publish-log.md](docs/publish-log.md)

## Quick loop

```powershell
gh auth switch -u rdavidson1911
pip install -r requirements.txt
# edit posts/2026-12-02-drill-not-hammer/article.md and/or roi_assumptions.yaml
python scripts/build_post.py
git add posts site index.html assets docs
git commit -m "fix(drill): <why the numbers or prose changed>"
git push origin main
```

Medium.com **Publish** is Human + YubiKey — see PUBLISH.md. Git does not replace that gate.
