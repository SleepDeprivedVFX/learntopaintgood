<#
.SYNOPSIS
    Refresh the episodic show template from learntopaintgood's config/.

.DESCRIPTION
    learntopaintgood (LPG) is the source of truth for the episodic template.
    The template repo (S:\Pipeline\_templates\episodic, GitHub
    lpg-episodic-template, branch master) is LPG's config/ folder lifted to
    the repo root, which is the layout Advanced Project Setup needs.

    This script, run deliberately by a person:
      1. refuses to run if LPG has uncommitted changes under config/
         (they would silently not reach the template);
      2. refuses if the template repo isn't clean and on master;
      3. runs `git subtree split --prefix=config -b template-export` in LPG;
      4. fetches that branch into the template and merges it into master
         (on a merge conflict it aborts the merge and stops - nothing is
         left half-merged);
      5. checks the root layout the wizard needs (core/, env/, hooks/ at
         the root, branch master);
      6. prints a summary: new commits, files changed, and what is not yet
         on GitHub (origin/master..master);
      7. does NOT push unless you pass -Push.

    Lives in LPG's tools/ folder, outside config/, so it never lands in the
    template itself.

.PARAMETER Push
    Also run `git push origin master` in the template after a successful
    merge. Without it the refresh stays local to this machine.

.PARAMETER LpgRepo
    learntopaintgood repo root. Default S:\Pipeline\learntopaintgood.

.PARAMETER TemplateRepo
    Template repo root. Default S:\Pipeline\_templates\episodic.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File S:\Pipeline\learntopaintgood\tools\refresh_template.ps1
    Refresh locally, review the summary, then re-run with -Push (or push by hand).

.NOTES
    Uses `git -c safe.directory=*` on every call because the repos live on a
    network share with an ownership mismatch; it does not touch global git
    config. Windows PowerShell 5.1 compatible.
#>
[CmdletBinding()]
param(
    [switch]$Push,
    [string]$LpgRepo = 'S:\Pipeline\learntopaintgood',
    [string]$TemplateRepo = 'S:\Pipeline\_templates\episodic',
    [string]$Prefix = 'config',
    [string]$SplitBranch = 'template-export',
    [string]$LpgRemoteName = 'learntopaintgood',
    [string]$TemplateBranch = 'master'
)

# Native git writes progress to stderr; don't let PowerShell treat that as a
# terminating error. Exit codes are checked explicitly instead.
$ErrorActionPreference = 'Continue'

function Fail([string]$msg) {
    Write-Host ''
    Write-Host "REFUSED / STOPPED: $msg" -ForegroundColor Red
    exit 1
}

function Invoke-Git {
    # Run git in $Repo; return stdout lines. Throws on non-zero exit unless -AllowFail.
    param([string]$Repo, [string[]]$GitArgs, [switch]$AllowFail)
    $out = & git.exe -c safe.directory=* -C $Repo @GitArgs
    $code = $LASTEXITCODE
    if ($code -ne 0 -and -not $AllowFail) {
        Fail ("git {0} (in {1}) exited {2}" -f ($GitArgs -join ' '), $Repo, $code)
    }
    return $out
}

Write-Host "== Episodic template refresh" -ForegroundColor Cyan
Write-Host "   source:   $LpgRepo ($Prefix/)"
Write-Host "   template: $TemplateRepo ($TemplateBranch)"
Write-Host "   push:     $([bool]$Push)"

foreach ($r in @($LpgRepo, $TemplateRepo)) {
    if (-not (Test-Path (Join-Path $r '.git'))) { Fail "$r is not a git repo root." }
}

# 1. LPG config/ must be fully committed.
$dirty = Invoke-Git $LpgRepo @('status', '--porcelain', '--', $Prefix)
if ($dirty) {
    Write-Host ($dirty -join "`n")
    Fail "learntopaintgood has uncommitted changes under $Prefix/. Commit (or stash) them first - only committed history reaches the template."
}
$lpgHead = (Invoke-Git $LpgRepo @('rev-parse', '--short', 'HEAD')) | Select-Object -First 1
$lpgBranch = (Invoke-Git $LpgRepo @('rev-parse', '--abbrev-ref', 'HEAD')) | Select-Object -First 1
Write-Host "   LPG at $lpgHead on $lpgBranch - $Prefix/ clean."

# 2. Template must be clean, on master, and know the LPG remote.
$tBranch = (Invoke-Git $TemplateRepo @('rev-parse', '--abbrev-ref', 'HEAD')) | Select-Object -First 1
if ($tBranch -ne $TemplateBranch) { Fail "template is on '$tBranch', expected '$TemplateBranch'." }
$tDirty = Invoke-Git $TemplateRepo @('status', '--porcelain')
if ($tDirty) {
    Write-Host ($tDirty -join "`n")
    Fail "template repo has uncommitted changes."
}
$remotes = Invoke-Git $TemplateRepo @('remote')
if ($remotes -notcontains $LpgRemoteName) {
    Fail "template has no '$LpgRemoteName' remote. Add it: git -C `"$TemplateRepo`" remote add $LpgRemoteName `"$LpgRepo`""
}
$before = (Invoke-Git $TemplateRepo @('rev-parse', 'HEAD')) | Select-Object -First 1

# 3. Subtree split (deterministic: re-running extends the same branch).
Write-Host ''
Write-Host "== git subtree split --prefix=$Prefix -b $SplitBranch (can take a minute)" -ForegroundColor Cyan
$split = Invoke-Git $LpgRepo @('subtree', 'split', "--prefix=$Prefix", '-b', $SplitBranch)
$splitSha = ($split | Select-Object -Last 1)
Write-Host "   split tip: $splitSha"

# 4. Fetch + merge into template master.
Write-Host ''
Write-Host "== fetch $LpgRemoteName $SplitBranch; merge into $TemplateBranch" -ForegroundColor Cyan
# The LPG remote is a local path, so git spawns upload-pack in a separate
# process that drops our -c settings and trips the share's "dubious
# ownership" check. Pass safe.directory to that process explicitly.
Invoke-Git $TemplateRepo @('fetch', '--upload-pack=git -c safe.directory=* upload-pack', $LpgRemoteName, $SplitBranch) | Out-Null
$incoming = Invoke-Git $TemplateRepo @('log', '--oneline', "HEAD..$LpgRemoteName/$SplitBranch")
if (-not $incoming) {
    Write-Host "   Template already contains everything from LPG $Prefix/ - nothing to merge."
} else {
    Write-Host "   Incoming LPG commits:"
    $incoming | ForEach-Object { Write-Host "     $_" }
    $msg = "Refresh from learntopaintgood $lpgHead ($Prefix/ via subtree split)"
    & git.exe -c safe.directory=* -C $TemplateRepo merge --no-ff --no-edit -m $msg "$LpgRemoteName/$SplitBranch"
    if ($LASTEXITCODE -ne 0) {
        $conflicts = Invoke-Git $TemplateRepo @('diff', '--name-only', '--diff-filter=U') -AllowFail
        & git.exe -c safe.directory=* -C $TemplateRepo merge --abort
        Write-Host "   Conflicting files:" -ForegroundColor Yellow
        $conflicts | ForEach-Object { Write-Host "     $_" }
        Fail "merge conflict - merge aborted, template unchanged. Resolve by hand in $TemplateRepo (git merge $LpgRemoteName/$SplitBranch)."
    }
}

# 5. Layout check for Advanced Project Setup.
$problems = @()
foreach ($d in @('core', 'env', 'hooks')) {
    if (-not (Test-Path (Join-Path $TemplateRepo $d) -PathType Container)) { $problems += "missing $d/ at repo root" }
}
foreach ($f in @('core\templates.yml', 'core\schema', 'env\includes')) {
    if (-not (Test-Path (Join-Path $TemplateRepo $f))) { $problems += "missing $f" }
}
if (Test-Path (Join-Path $TemplateRepo $Prefix)) { $problems += "unexpected nested $Prefix/ folder at root" }
$tBranch = (Invoke-Git $TemplateRepo @('rev-parse', '--abbrev-ref', 'HEAD')) | Select-Object -First 1
if ($tBranch -ne $TemplateBranch) { $problems += "branch is '$tBranch', wizard needs '$TemplateBranch'" }

# 6. Summary.
$after = (Invoke-Git $TemplateRepo @('rev-parse', 'HEAD')) | Select-Object -First 1
Write-Host ''
Write-Host "== Summary" -ForegroundColor Cyan
if ($before -ne $after) {
    Write-Host "   Template master: $($before.Substring(0,7)) -> $($after.Substring(0,7))"
    Write-Host "   Files changed by this refresh:"
    Invoke-Git $TemplateRepo @('diff', '--stat', $before, $after) | ForEach-Object { Write-Host "     $_" }
} else {
    Write-Host "   Template master unchanged ($($after.Substring(0,7)))."
}
if ($problems.Count -gt 0) {
    $problems | ForEach-Object { Write-Host "   LAYOUT PROBLEM: $_" -ForegroundColor Red }
    Fail "template layout check failed - not pushing."
}
Write-Host "   Layout OK: core/, env/, hooks/ at root; branch $TemplateBranch."

& git.exe -c safe.directory=* -C $TemplateRepo fetch origin --quiet
if ($LASTEXITCODE -ne 0) { Write-Host "   (could not fetch origin - the list below may be stale)" -ForegroundColor Yellow }
$unpushed = Invoke-Git $TemplateRepo @('log', '--oneline', "origin/$TemplateBranch..$TemplateBranch") -AllowFail
Write-Host "   Not yet on GitHub (origin/$TemplateBranch..$TemplateBranch):"
if ($unpushed) { $unpushed | ForEach-Object { Write-Host "     $_" } } else { Write-Host "     (nothing)" }

# 7. Push only on request.
if ($Push) {
    Write-Host ''
    Write-Host "== git push origin $TemplateBranch" -ForegroundColor Cyan
    Invoke-Git $TemplateRepo @('push', 'origin', $TemplateBranch) | Out-Null
    Write-Host "   Pushed. New projects made from the GitHub URL now get this state."
} else {
    Write-Host ''
    Write-Host "Stopped before pushing. Review the above, then re-run with -Push" -ForegroundColor Yellow
    Write-Host "(or: git -c safe.directory=* -C `"$TemplateRepo`" push origin $TemplateBranch)."
}
exit 0
