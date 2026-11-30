# sync.ps1 — skills-hub의 스킬을 Claude Code / Codex / Antigravity 스킬 폴더로 복사한다.
# 스킬마다 폴더 단위로만 미러링한다. 허브 루트를 통째로 미러링하면 각 프로바이더의 기본 스킬
# (~/.claude/skills/synced, ~/.codex/skills/.system)이 지워지므로 절대 그렇게 하지 않는다.
# 사용: powershell -ExecutionPolicy Bypass -File "$HOME\skills-hub\sync.ps1"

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
            Write-Output "구버전 제거: $old -> $t"
        }
    }
    foreach ($s in $skills) {
        $src = Join-Path $hub $s
        $dst = Join-Path $t $s
        # .env(키), __pycache__, 작업 산출물은 복사하지 않는다.
        robocopy $src $dst /MIR /XF .env *.pyc /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) { throw "robocopy 실패: $src -> $dst (code $LASTEXITCODE)" }
        Write-Output "동기화: $s -> $t"
    }
}

$global:LASTEXITCODE = 0
