param(
    [ValidatePattern("^([01]\d|2[0-3]):[0-5]\d$")]
    [string]$DailyAt = "06:30",
    [switch]$Uninstall,
    [switch]$WhatIf
)

# ASCII-only source for Windows PowerShell 5.1 compatibility.
$ErrorActionPreference = "Stop"
$taskName = "DividendOS Data Update"
$projectRoot = [System.IO.Path]::GetFullPath($PSScriptRoot)
$runner = Join-Path $projectRoot "run_data_update.ps1"

try {
    if ($Uninstall) {
        if ($WhatIf) {
            Write-Host "Would remove scheduled task: $taskName"
            exit 0
        }
        Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
        Write-Host "Removed scheduled task: $taskName"
        exit 0
    }
    if (-not (Test-Path -LiteralPath $runner -PathType Leaf)) {
        throw "run_data_update.ps1 was not found."
    }
    $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    $actionArguments = (
        '-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' +
        $runner +
        '"'
    )
    if ($WhatIf) {
        Write-Host "Would register scheduled task: $taskName"
        Write-Host "Daily time: $DailyAt"
        Write-Host "Run as current interactive user: $identity"
        exit 0
    }
    $action = New-ScheduledTaskAction `
        -Execute "powershell.exe" `
        -Argument $actionArguments `
        -WorkingDirectory $projectRoot
    $trigger = New-ScheduledTaskTrigger -Daily -At $DailyAt
    $settings = New-ScheduledTaskSettingsSet `
        -StartWhenAvailable `
        -ExecutionTimeLimit (New-TimeSpan -Hours 2) `
        -MultipleInstances IgnoreNew
    $principal = New-ScheduledTaskPrincipal `
        -UserId $identity `
        -LogonType Interactive `
        -RunLevel Limited
    Register-ScheduledTask `
        -TaskName $taskName `
        -Action $action `
        -Trigger $trigger `
        -Settings $settings `
        -Principal $principal `
        -Description "Update private DividendOS data and regenerate the formal ranking." `
        -Force | Out-Null
    Write-Host "Registered scheduled task: $taskName"
    Write-Host "Daily time: $DailyAt"
    Write-Host "The task runs only while this Windows user is logged on."
    exit 0
}
catch {
    Write-Error "Automatic update setup failed: $($_.Exception.Message)"
    exit 1
}
