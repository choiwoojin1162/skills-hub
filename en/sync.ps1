# sync.ps1 — copies the skills in skills-hub (English edition) into the Claude Code / Codex / Antigravity skill folders.
# Mirror one folder per skill only. Mirroring the whole hub root would delete each provider's built-in skills
# (~/.claude/skills/synced, ~/.codex/skills/.system), so never do that.
# Usage: powershell -ExecutionPolicy Bypass -File "$HOME\skills-hub\en\sync.ps1"

$ErrorActionPreference = 'Stop'
$hub = Split-Path -Parent $MyInvocation.MyCommand.Path
$skills = @('deep-grill', 'system-design', 'sub-agent', 'deep-research', 'brief-me')
$retired = @('agent-flow', 'show-me')
$targets = @(
    (Join-Path $HOME '.claude\skills'),
    (Join-Path $HOME '.codex\skills'),
    (Join-Path $HOME '.gemini\config\skills')
)

foreach ($t in $targets) {
    if (-not (Test-Path $t)) { New-Item -ItemType Directory -Force $t | Out-Null }
    foreach ($old in $retired) {
        $oldPath = Join-Path $t $old
        if (Test-Path $oldPath) {
            Remove-Item -Recurse -Force $oldPath
            Write-Output "Removed retired skill: $old -> $t"
        }
    }
    foreach ($s in $skills) {
        $src = Join-Path $hub $s
        $dst = Join-Path $t $s
        # Do not copy .env (keys), __pycache__, or work artifacts.
        robocopy $src $dst /MIR /XF .env *.pyc /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "robocopy failed: $src -> $dst (code $LASTEXITCODE)" }
        Write-Output "Synced: $s -> $t"
    }
}

$global:LASTEXITCODE = 0
