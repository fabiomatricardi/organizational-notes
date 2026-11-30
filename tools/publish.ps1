# publish.ps1 -- publish the encrypted log to GitHub Pages.
#
# One command for the whole pipeline:
#   1. checkpoint the SQLite WAL, so the copy is complete
#   2. encrypt data/personal_log.db -> viewer/data/log.enc (AES-256-GCM)
#   3. verify the blob opens with the viewer's own algorithm
#   4. commit and push that one file; the Pages workflow redeploys the site
#
# The plaintext database is never copied anywhere and never committed.
# The password is prompted for, twice, and is never stored.
#
# Usage:
#   .\tools\publish.ps1
#   .\tools\publish.ps1 -DbPath "D:\backup\personal_log.db"
#   .\tools\publish.ps1 -ViewerDir "C:\somewhere\viewer"
#   .\tools\publish.ps1 -DryRun                      # encrypt, do not commit
#
# Normally run through the wrapper at the repository root: publish.bat

param(
    [string]$DbPath = (Join-Path (Split-Path $PSScriptRoot -Parent) "data\personal_log.db"),
    [string]$ViewerDir = (Join-Path (Split-Path $PSScriptRoot -Parent) "viewer"),
    [switch]$DryRun,
    [string]$Password
)

$ErrorActionPreference = "Stop"

function Fail([string]$message) {
    Write-Host "error: $message" -ForegroundColor Red
    exit 1
}

function Show-Password([Security.SecureString]$secure) {
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}

# --- the interpreter must be able to import `cryptography` ------------------
# The application venv does not ship it, the system Python does. Rather than
# guess, try the candidates and keep the first that works.
function Resolve-Python {
    $repo = Split-Path $PSScriptRoot -Parent
    $candidates = @()
    if ($env:PYTHON) { $candidates += $env:PYTHON }
    $candidates += (Join-Path $repo ".venv\Scripts\python.exe")
    $candidates += "python"

    # A failed import writes a traceback to stderr, and PowerShell 5.1 turns a
    # native command's stderr into a terminating error while Stop is in force.
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "SilentlyContinue"
    try {
        foreach ($candidate in $candidates) {
            if (-not $candidate) { continue }
            if ($candidate -ne "python" -and -not (Test-Path $candidate)) { continue }
            & $candidate -c "import cryptography" 2>&1 | Out-Null
            if ($LASTEXITCODE -eq 0) { return $candidate }
        }
    } finally {
        $ErrorActionPreference = $previous
    }
    return $null
}

# --- preconditions ----------------------------------------------------------

if (-not (Test-Path $DbPath)) {
    Fail "database not found: $DbPath"
}

if (-not (Test-Path $ViewerDir)) {
    Fail "viewer folder not found: $ViewerDir"
}

if (-not (Test-Path (Join-Path $ViewerDir "data"))) {
    Fail "viewer folder has no data\ directory: $ViewerDir"
}

$python = Resolve-Python
if (-not $python) {
    Fail "no Python interpreter with the 'cryptography' package. Install it with: python -m pip install cryptography"
}

$encryptScript = Join-Path $PSScriptRoot "encrypt.py"
if (-not (Test-Path $encryptScript)) {
    Fail "encrypt.py not found next to publish.ps1: $encryptScript"
}

# --- the repository that holds the viewer -----------------------------------
# Found with git rather than assumed, so the script also works against a copy.

$gitRoot = & git -C $ViewerDir rev-parse --show-toplevel 2>$null
if ($LASTEXITCODE -ne 0 -or -not $gitRoot) {
    Fail "viewer folder is not inside a git repository: $ViewerDir"
}
$gitRoot = "$gitRoot".Trim()

# --- password, twice --------------------------------------------------------
# A typo here produces a blob nobody can open, and the published copy is
# unrecoverable without the password, so it is worth three extra seconds.

if (-not $Password) {
    $first = Read-Host "Encryption password" -AsSecureString
    $Password = Show-Password $first
    if (-not $Password) { Fail "empty password" }

    $second = Read-Host "Again, to be sure" -AsSecureString
    if ($Password -ne (Show-Password $second)) { Fail "the two passwords differ" }
}

# --- 1. checkpoint ----------------------------------------------------------
# In WAL mode the newest rows can still be sitting in personal_log.db-wal.
# Copied without checkpointing, the published blob silently misses them.

Write-Host "Checkpointing database..." -ForegroundColor Cyan
$checkpoint = @"
import sqlite3, sys
c = sqlite3.connect(sys.argv[1], timeout=5)
c.execute('PRAGMA busy_timeout=5000')
busy, log, done = c.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()
c.close()
print('%d %d %d' % (busy, log, done))
"@
$result = & $python -c $checkpoint $DbPath
if ($LASTEXITCODE -ne 0) {
    Fail "database checkpoint failed (is the app writing?)"
}

$parts = "$result".Trim().Split(" ")
$busy = $parts[0]
if ($busy -ne "0") {
    Write-Host "warning: the database was busy -- some readers were still open." -ForegroundColor Yellow
    Write-Host "         The main file is checkpointed, but close the app for a clean run." -ForegroundColor Yellow
}

# --- 2. encrypt -------------------------------------------------------------

$encPath = Join-Path $ViewerDir "data\log.enc"
Write-Host "Encrypting to $encPath ..." -ForegroundColor Cyan
$Password | & $python $encryptScript $DbPath $encPath
if ($LASTEXITCODE -ne 0) { Fail "encryption failed" }

$size = [math]::Round((Get-Item $encPath).Length / 1KB, 1)
Write-Host "  blob: $size KB" -ForegroundColor Gray

# --- 3. verify --------------------------------------------------------------
# The encryptor is here and the decryptor is in viewer/js/crypto.js. They agree
# by hand, so prove it now rather than discover it in a browser.

$verify = Join-Path $PSScriptRoot "verify_blob.js"
$node = Get-Command node -ErrorAction SilentlyContinue
if ($node -and (Test-Path $verify)) {
    Write-Host "Verifying the blob with the viewer's algorithm..." -ForegroundColor Cyan
    & node $verify $encPath $Password | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Fail "the blob does not decrypt -- do not publish this. Check tools/encrypt.py against viewer/js/crypto.js"
    }
    Write-Host "  verifies: opens with the viewer's crypto.js" -ForegroundColor Gray
} else {
    Write-Host "note: node not found, skipped the blob verification" -ForegroundColor Yellow
}

if ($DryRun) {
    Write-Host ""
    Write-Host "Dry run -- nothing committed." -ForegroundColor Yellow
    exit 0
}

# --- 4. commit and push -----------------------------------------------------

# git resolves pathspecs relative to its own working directory, so point it at
# the viewer folder and let it build the repo-relative path. Computing that path
# by hand breaks on short names (FMATRI~1) and other drives.
$blobSpec = "data/log.enc"

git -C $ViewerDir add -- $blobSpec
if ($LASTEXITCODE -ne 0) { Fail "git add failed: $blobSpec" }

$staged = git -C $ViewerDir diff --cached --name-only -- $blobSpec
if (-not ($staged | Where-Object { $_ })) {
    Write-Host ""
    Write-Host "Nothing changed -- no commit needed." -ForegroundColor Yellow
    exit 0
}

$stamp = Get-Date -Format "yyyy-MM-dd HH:mm"
# The pathspec keeps unrelated staged work out of the publish commit.
git -C $ViewerDir commit -m "daily update $stamp" -- $blobSpec | Out-Null
if ($LASTEXITCODE -ne 0) { Fail "git commit failed" }

git -C $gitRoot push
if ($LASTEXITCODE -ne 0) {
    Fail "push failed -- check your GitHub credentials, then retry: git push"
}

Write-Host ""
Write-Host "Published. GitHub Pages redeploys in a minute or two." -ForegroundColor Green
Write-Host "https://fabiomatricardi.github.io/organizational-notes/"
