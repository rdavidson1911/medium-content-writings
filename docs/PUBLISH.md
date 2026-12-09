# Publish Medium posts (git-controlled)

**Account SoT:** R. Davidson 1911 (`rdavidson1911`)  
**Git SoT:** this repo (`rdavidson1911/medium-content-writings`)  
**Medium Publish:** Human + YubiKey only (never automated)

## Why git is the control plane

Every content or number change should be a commit that recovers:

- prose (`posts/.../article.md`)
- ledger (`roi_assumptions.yaml`)
- chart PNG
- import HTML served on GitHub Pages

Use **why-focused** commit messages (learning datapoints), e.g.  
`fix(drill): align 6mo shift cost to $1.08 half-up` — not `update post`.

```mermaid
flowchart TD
  edit[Edit article.md and/or roi_assumptions.yaml]
  build[python scripts/build_post.py]
  check[check_roi_numbers exit 0]
  commit[git commit]
  pages[git push → GitHub Pages]
  human[Human: Medium draft sync + YubiKey Publish]
  log[Commit live URL in docs/publish-log.md]

  edit --> build --> check --> commit --> pages --> human --> log
```

## A. Content update (automated + git)

1. `gh auth switch -u rdavidson1911`
2. Edit `posts/<slug>/article.md` and/or `roi_assumptions.yaml`
3. `python scripts/build_post.py` (must exit 0)
4. Stage post paths + generated `index.html` / `site/` / `assets/`
5. Commit with a why message; `git push origin main`
6. Confirm https://rdavidson1911.github.io/medium-content-writings/ shows the new figures

## B. Medium go-live (Human gate)

1. Brave → https://medium.com/me/stories/drafts → open the draft (or Import from the Pages URL)
2. Sync body from `article.md` (or re-Import if cleaner)
3. Upload chart: `posts/.../assets/cursor-roi-both-tools.png` (also mirrored at `assets/cursor-roi-both-tools.png`)
4. **Pause → enter YubiKey PIN → touch key → Publish**
5. Append the live URL to [publish-log.md](publish-log.md) and commit that log entry

## C. Do not

- Publish from IDE browser automation (app wall; no reliable host FIDO)
- Treat `learn2earnDAO/tools-scripts` as content master (pointer only)
- Change ledger display figures without re-running `build_post.py`
