# 定期実行のうち、その日の本番として動くのを1回だけにする。
#   GitHub の定期実行は数十分〜数時間遅れることがあるため、update.yml では夜中から30分おきに起動を予約している。
#   StartAt（日本時間）より前に始まった回と、その日の定期実行がもう成功している回は何もしない。失敗した日は次の回がやり直す。
# 手動実行は必ず動かす。結果は GITHUB_OUTPUT に go=true / go=false で書く。
param(
    [string]$Event = $env:GITHUB_EVENT_NAME,
    [long]$RunId = $env:GITHUB_RUN_ID,
    [string]$Repo = $env:GITHUB_REPOSITORY,
    [string]$StartAt = '05:50',
    $Runs = $null
)
$ErrorActionPreference = 'Stop'

function Get-Jst($t) { return ([datetime]$t).ToUniversalTime().AddHours(9) }

function Test-ShouldRun($runs, [long]$id) {
    $me = @($runs | Where-Object { $_.id -eq $id })[0]
    if (-not $me) { throw "この実行（$id）が実行一覧に見つかりません" }
    $mine = Get-Jst $me.created_at
    $from = $mine.Date.Add([TimeSpan]::Parse($StartAt))
    if ($mine -lt $from) { Write-Host "まだ早いので何もしません（$($mine.ToString('HH:mm'))）"; return $false }
    $done = @($runs | Where-Object {
        $t = Get-Jst $_.created_at
        $_.id -ne $id -and $_.event -eq 'schedule' -and $t -ge $from -and $t -le $mine -and ($_.conclusion -eq 'success' -or $_.status -eq 'in_progress')
    })
    if ($done.Count -gt 0) { Write-Host '今日の定期実行は済んでいるので何もしません'; return $false }
    Write-Host "今日の更新を始めます（$($mine.ToString('HH:mm'))）"
    return $true
}

$go = $true
if ($Event -eq 'schedule') {
    if ($null -eq $Runs) {
        $h = @{ Accept = 'application/vnd.github+json' }
        if ($env:GH_TOKEN) { $h.Authorization = "Bearer $env:GH_TOKEN" }
        $Runs = @((Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/actions/workflows/update.yml/runs?event=schedule&per_page=50" -Headers $h -TimeoutSec 30).workflow_runs)
    }
    $go = Test-ShouldRun $Runs $RunId
}
$line = 'go=' + ([string][bool]$go).ToLower()
Write-Host $line
if ($env:GITHUB_OUTPUT) { Add-Content -Path $env:GITHUB_OUTPUT -Value $line -Encoding ascii }