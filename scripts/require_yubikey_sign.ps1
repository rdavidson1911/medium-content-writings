#requires -Version 5.1
<#
.SYNOPSIS
  Fail-closed preflight: Medium SoT commits require reachable YubiKey SSH signing key.
.DESCRIPTION
  Exit 0 only when commit.gpgsign=true, gpg.format=ssh, SK pub/private handle exist,
  and ssh-keygen can produce a throwaway signature with that key (PIN/touch may be required).
  Live sign has a timeout so non-interactive agent sessions fail closed instead of hanging.
#>
param(
    [int]$SignTimeoutSec = 90
)

$ErrorActionPreference = "Stop"

function Fail([string]$Message) {
    Write-Host "YubiKey sign gate FAIL: $Message" -ForegroundColor Red
    exit 1
}

$repoRoot = git rev-parse --show-toplevel 2>$null
if (-not $repoRoot) { Fail "not inside a git repository" }

$gpgsign = (git config --get commit.gpgsign 2>$null)
if ($gpgsign -ne "true") {
    Fail "commit.gpgsign must be true (got '$gpgsign'). Unsigned commits are forbidden in this repo."
}

$fmt = (git config --get gpg.format 2>$null)
if ($fmt -ne "ssh") {
    Fail "gpg.format must be ssh (got '$fmt')"
}

$signingKey = (git config --get user.signingkey 2>$null)
if (-not $signingKey) { Fail "user.signingkey is not set" }
if (-not (Test-Path -LiteralPath $signingKey)) {
    Fail "signing key pub file not found: $signingKey"
}

if ($signingKey -notmatch '_sk') {
    Fail "signing key does not look like a FIDO/SK key (*_sk.pub): $signingKey"
}

$privateCandidate = $signingKey -replace '\.pub$', ''
if (-not (Test-Path -LiteralPath $privateCandidate)) {
    Fail "SK private key handle not found beside pub: $privateCandidate"
}

$tmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("mcw-sk-sign-" + [guid]::NewGuid().ToString("n"))
New-Item -ItemType Directory -Path $tmpDir | Out-Null
try {
    $allowed = Join-Path $tmpDir "allowed_signers"
    $payload = Join-Path $tmpDir "payload.txt"
    $sig = Join-Path $tmpDir "payload.txt.sig"
    $pubText = (Get-Content -LiteralPath $signingKey -Raw).Trim()
    "git $pubText" | Set-Content -LiteralPath $allowed -Encoding ascii
    "medium-content-writings yubikey preflight $(Get-Date -Format o)" | Set-Content -LiteralPath $payload -Encoding ascii

    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = "ssh-keygen"
    $psi.Arguments = "-Y sign -f `"$privateCandidate`" -n git `"$payload`""
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.CreateNoWindow = $true
    $proc = New-Object System.Diagnostics.Process
    $proc.StartInfo = $psi
    [void]$proc.Start()
    if (-not $proc.WaitForExit($SignTimeoutSec * 1000)) {
        try { $proc.Kill() } catch {}
        Fail "ssh-keygen -Y sign timed out after ${SignTimeoutSec}s. Insert YubiKey, enter FIDO PIN, touch when it blinks, then re-run."
    }
    $stdout = $proc.StandardOutput.ReadToEnd()
    $stderr = $proc.StandardError.ReadToEnd()
    if ($proc.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $sig)) {
        Fail "ssh-keygen -Y sign failed (exit $($proc.ExitCode)). Insert/touch YubiKey. Detail: $stdout $stderr"
    }

    $verify = & ssh-keygen -Y verify -f $allowed -I git -n git -s $sig 2>&1
    if ($LASTEXITCODE -ne 0) {
        Fail "ssh-keygen -Y verify failed after sign. Detail: $verify"
    }
}
finally {
    Remove-Item -LiteralPath $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
}

Write-Host "YubiKey sign gate OK: SK signing key reachable." -ForegroundColor Green
exit 0
