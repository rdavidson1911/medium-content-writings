# Signing gate — Definition of Done evidence

## Proven in automation (2026-12-09)

| Check | Result |
|-------|--------|
| History rewritten; all `main` commits author → `rdavidson1911` | Pass (`bfe6995` tip) |
| Local `user.name` / `user.email` = Robert Davidson noreply | Pass (repo-local only) |
| `core.hooksPath=.githooks` | Pass |
| `git -c commit.gpgsign=false commit` blocked by pre-commit | Pass (exit 1: effective commit.gpgsign is not true) |
| Live `ssh-keygen -Y sign` without touch | Fail-closed timeout (8–90s) — by design |
| Gate files on `main` | `e8222a3` (authored `rdavidson1911`; bootstrap via Git Data API — not SK-signed; subsequent local commits must be SK-signed) |

## Human (required once per session before content commits)

Interactive FIDO PIN/touch cannot complete inside a non-interactive agent session (sign times out fail-closed).

On your desktop with YubiKey inserted:

```powershell
cd S:\containers\medium-content-writings
pwsh -File .\scripts\require_yubikey_sign.ps1
# Enter FIDO PIN / touch when prompted → expect: YubiKey sign gate OK
git commit -m "chore: verify signed commit after YubiKey gate"
# touch again for git SSH commit signature
```

Until that Human signed commit succeeds, treat Medium publish security workflow as **blocked at the commit gate** (by design).
