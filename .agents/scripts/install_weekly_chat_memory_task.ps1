<#
.SYNOPSIS
Installs run_weekly_chat_memory_rollup.ps1 to ~/.local/bin and registers
the Windows Task Scheduler job Antigravity-Weekly-ChatMemoryRollup.
Pure ASCII only for Windows PowerShell 5.1 UTF-8 (no BOM) compatibility.
#>
[CmdletBinding()]
param(
    [string]$TaskName = "Antigravity-Weekly-ChatMemoryRollup",
    [string]$NotebookId = "notebooks/b99f3886-b878-49b9-af70-bff1c1afa7a5",
    [string]$MinPeriodStart = "2026-12-21",
    [string]$RunAt = "09:00",
    [string]$DayOfWeek = "Monday"
)

$ErrorActionPreference = "Stop"

$src = Join-Path $PSScriptRoot "run_weekly_chat_memory_rollup.ps1"
if (-not (Test-Path $src)) {
    throw "Missing source launcher: $src"
}

$binDir = Join-Path $env:USERPROFILE ".local\bin"
if (-not (Test-Path $binDir)) {
    New-Item -ItemType Directory -Path $binDir -Force | Out-Null
}
$dst = Join-Path $binDir "run_weekly_chat_memory_rollup.ps1"
Copy-Item -Path $src -Destination $dst -Force

$psArgs = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$dst`" -NotebookId `"$NotebookId`" -MinPeriodStart `"$MinPeriodStart`" -Strict"
$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $psArgs
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $DayOfWeek -At $RunAt
$settings = New-ScheduledTaskSettingsSet `
    -MultipleInstances IgnoreNew `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 15)

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Description "Weekly AGY Chat Memory Rollup -> NotebookLM (completed weeks only, Mon-Sun)" `
    -Force | Out-Null

$task = Get-ScheduledTask -TaskName $TaskName
$info = Get-ScheduledTaskInfo -TaskName $TaskName
[ordered]@{
    ok = $true
    task_name = $task.TaskName
    state = [string]$task.State
    installed_launcher = $dst
    next_run_time = [string]$info.NextRunTime
    action = "$($task.Actions[0].Execute) $($task.Actions[0].Arguments)"
    start_when_available = $task.Settings.StartWhenAvailable
    multiple_instances = [string]$task.Settings.MultipleInstances
} | ConvertTo-Json -Depth 3
