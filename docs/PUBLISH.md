# Publish Medium posts (git-controlled)

**Account SoT:** R. Davidson 1911 (`rdavidson1911`)  
**Git SoT:** this repo (`rdavidson1911/medium-content-writings`)  
**Commit author (required):** `Robert Davidson` `<49086819+rdavidson1911@users.noreply.github.com>`  
**Commit signing (required):** YubiKey SSH SK (`id_ed25519_sk`) — fail-closed  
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
  yubi[require_yubikey_sign.ps1 / pre-commit]
  commit[git commit signed with YubiKey]
  pages[git push to GitHub Pages]
  human[Human: Medium draft sync + YubiKey Publish]
  log[Commit live URL in docs/publish-log.md]

  edit --> build --> check --> yubi --> commit --> pages --> human --> log
```

## A. Content update (automated + git)

1. `gh auth switch -u rdavidson1911`
2. Confirm local identity (this clone only):
   - `git config user.name` → `Robert Davidson`
   - `git config user.email` → `49086819+rdavidson1911@users.noreply.github.com`
   - `git config commit.gpgsign` → `true`
   - `git config core.hooksPath` → `.githooks`
3. Edit `posts/<slug>/article.md` and/or `roi_assumptions.yaml`
4. `python scripts/build_post.py` (must exit 0)
5. Stage post paths + generated `index.html` / `site/` / `assets/`
6. Insert YubiKey; run `pwsh -File scripts/require_yubikey_sign.ps1` (or rely on pre-commit)
7. `git commit -m "fix(drill): <why>"` — **must** prompt for FIDO PIN/touch; unsigned commits are blocked
8. `git push origin main`
9. Confirm https://rdavidson1911.github.io/medium-content-writings/ shows the new figures

## B. Medium go-live (Human gate)

1. Brave → https://medium.com/me/stories/drafts → open the draft (or Import from the Pages URL)
2. Sync body from `article.md` (or re-Import if cleaner)
3. Upload chart: `posts/.../assets/cursor-roi-both-tools.png` (also mirrored at `assets/cursor-roi-both-tools.png`)
4. **Pause → enter YubiKey PIN → touch key → Publish**
5. Append the live URL to [publish-log.md](publish-log.md) and **signed** commit that log entry

## C. Forbidden (gate will refuse or policy bans)

- `git -c commit.gpgsign=false commit ...`
- `git commit --no-gpg-sign`
- Agent/automation unsigned commits on this repo
- Author identity `FireZombieCoder` / `firezombify@gmail.com` on this repo
- Publishing from IDE browser automation (app wall; no reliable host FIDO)
- Treating `learn2earnDAO/tools-scripts` as content master (pointer only)
- Changing ledger display figures without re-running `build_post.py`

## D. Gate files

- [`scripts/require_yubikey_sign.ps1`](../scripts/require_yubikey_sign.ps1) — SK reachability preflight  
- [`.githooks/pre-commit`](../.githooks/pre-commit) — blocks commit if gate fails  
- [`.githooks/commit-msg`](../.githooks/commit-msg) — blocks messages that document unsigned bypass  
