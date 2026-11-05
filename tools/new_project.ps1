<#
.SYNOPSIS
    Set up a ShotGrid project from the episodic template without Desktop's
    Advanced Project Setup wizard.

.DESCRIPTION
    Command-line equivalent of Desktop > Advanced Project Setup > "use an
    existing configuration" > git repository
    https://github.com/SleepDeprivedVFX/lpg-episodic-template.git (master),
    centralized, config at S:\Pipeline\<show>, storage "primary" (S:\Projects).

    It drives tk-core's own setup_project command through its API form (the
    tank.bat CLI only offers the interactive form). learntopaintgood's
    localized core is used to run the setup. The new show's core is then
    localized the same way the wizard does it.

    Steps:
      1. A dry run (read-only): it looks up the project, works out the folder
         name, validates storage and template, and checks that the project
         isn't already set up.
      2. It refuses if S:\Pipeline\<show> already exists. With -Force (after
         you type the folder name to confirm) it renames that folder to
         <show>.bak-<timestamp>, never deletes it, and lets the core replace
         the project's PipelineConfiguration record.
      3. Real setup: the core clones the template, writes the identity files,
         creates the PipelineConfiguration, sets Project.tank_name,
         downloads apps and localizes the core.
      4. Runs `tank cache_apps` from the new show as a check.
      5. Prints next steps.

    Lives in learntopaintgood's tools/ folder, outside config/, so it never
    lands in the template.

.PARAMETER Project
    ShotGrid Project id (recommended) or exact Project name.

.PARAMETER FolderName
    Folder name under S:\Pipeline and S:\Projects. Default is what the
    wizard suggests: the ShotGrid project name, lower-cased, with non-word
    characters replaced by "_".

.PARAMETER DryRun
    Run only the read-only checks (step 1) and stop.

.PARAMETER Force
    Allow re-setting up a project that is already set up, or whose folder
    exists. Destructive in ShotGrid: the core deletes the project's existing
    PipelineConfiguration records. Asks you to confirm.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File S:\Pipeline\learntopaintgood\tools\new_project.ps1 -Project 275 -DryRun
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File S:\Pipeline\learntopaintgood\tools\new_project.ps1 -Project 275
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Project,
    [string]$FolderName,
    [switch]$DryRun,
    [switch]$Force,
    [switch]$SkipCacheApps,
    [string]$ConfigUri = 'https://github.com/SleepDeprivedVFX/lpg-episodic-template.git',
    [string]$PipelineRoot = 'S:\Pipeline',
    [string]$CoreRepo = 'S:\Pipeline\learntopaintgood'
)

$ErrorActionPreference = 'Continue'

function Fail([string]$msg) {
    Write-Host ''
    Write-Host "STOPPED: $msg" -ForegroundColor Red
    exit 1
}

$python = (Get-Content (Join-Path $CoreRepo 'config\core\interpreter_Windows.cfg') -TotalCount 1).Trim()
$corePy = Join-Path $CoreRepo 'install\core\python'
$helper = Join-Path $PSScriptRoot 'new_project_setup.py'
foreach ($p in @($python, $corePy, $helper)) { if (-not (Test-Path $p)) { Fail "missing $p" } }

# Git runs inside this process tree (template clone, git_branch engines like
# tk-harmony). The S: share trips git's "dubious ownership" check, so allow it
# for these child processes only. Global git config is not touched.
$env:GIT_CONFIG_COUNT = '1'
$env:GIT_CONFIG_KEY_0 = 'safe.directory'
$env:GIT_CONFIG_VALUE_0 = '*'

$common = @($helper, '--core', $corePy, '--project', $Project, '--config-uri', $ConfigUri, '--pipeline-root', $PipelineRoot)
if ($FolderName) { $common += @('--folder-name', $FolderName) }
if ($Force) { $common += '--force' }

# 1. Dry run (always).
Write-Host "== Checks (read-only)" -ForegroundColor Cyan
$out = & $python @common --dry-run
$code = $LASTEXITCODE
$out | ForEach-Object { Write-Host "   $_" }
if ($code -ne 0) { Fail "pre-flight checks failed (exit $code) - nothing was changed." }
$folderLine = $out | Where-Object { $_ -like 'NEW_PROJECT_FOLDER=*' } | Select-Object -Last 1
if (-not $folderLine) { Fail "could not determine the project folder name." }
$folder = $folderLine.Substring('NEW_PROJECT_FOLDER='.Length)
$configPath = Join-Path $PipelineRoot $folder

# 2. Never overwrite an existing show folder.
if (Test-Path $configPath) {
    if (-not $Force) {
        Fail "$configPath already exists. Refusing to touch an existing show. (If you really mean to rebuild it, re-run with -Force: the folder is renamed aside, never deleted.)"
    }
    Write-Host ''
    Write-Host "-Force: $configPath exists and will be RENAMED to $folder.bak-<timestamp>," -ForegroundColor Yellow
    Write-Host "and the project's PipelineConfiguration record(s) in ShotGrid will be DELETED and recreated." -ForegroundColor Yellow
    $typed = Read-Host "Type the folder name '$folder' to continue"
    if ($typed -ne $folder) { Fail "confirmation did not match - nothing changed." }
}

if ($DryRun) {
    Write-Host ''
    Write-Host "Dry run only - nothing written. Re-run without -DryRun to set up $configPath." -ForegroundColor Green
    exit 0
}

if (Test-Path $configPath) {
    $bak = "$configPath.bak-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
    Write-Host "Renaming $configPath -> $bak"
    Rename-Item -Path $configPath -NewName (Split-Path $bak -Leaf) -ErrorAction Stop
}

# 3. Real setup.
Write-Host ''
Write-Host "== Setting up $configPath (several minutes: clone, app downloads, core localize)" -ForegroundColor Cyan
& $python @common
if ($LASTEXITCODE -ne 0) { Fail "setup failed (exit $LASTEXITCODE). Read the log above; a half-made $configPath may need removing before retrying." }

# 4. cache_apps from the new show (setup already downloads; this confirms nothing is missing).
$tankBat = Join-Path $configPath 'tank.bat'
if (-not $SkipCacheApps) {
    Write-Host ''
    Write-Host "== $tankBat cache_apps" -ForegroundColor Cyan
    & cmd.exe /c "`"$tankBat`" cache_apps"
    if ($LASTEXITCODE -ne 0) { Write-Host "   cache_apps reported a problem (exit $LASTEXITCODE) - re-run it by hand after reading the output." -ForegroundColor Yellow }
}

# 5. Next steps.
Write-Host ''
Write-Host "== Done: $configPath" -ForegroundColor Green
Write-Host @"
Next steps (by hand):
  1. Quit and restart Flow Production Tracking Desktop so it rereads the project list,
     then open the project. It should load this config with no setup prompt.
  2. In ShotGrid, add the show's Episodes/Sequences/Shots/Assets/Scripts, then run
     Create Folders on one of each.
  3. Run through the test checklist in S:\Pipeline\_templates\episodic\README.md
     ("Testing a template change"), at least Maya, Nuke and Create Folders.
  4. The config is a git clone of the template (detached HEAD). To take future
     template updates, follow "How existing projects take template updates" in that README.
"@
exit 0
