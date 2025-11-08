param(
    [switch]$SkipNetworkProviders
)

# ASCII-only source for Windows PowerShell 5.1 compatibility.
$ErrorActionPreference = "Stop"
$projectRoot = [System.IO.Path]::GetFullPath($PSScriptRoot)
$privateRoot = Join-Path $projectRoot "data\private"
$backupRoot = Join-Path $privateRoot "backups"
$logRoot = Join-Path $privateRoot "logs"
$mutex = New-Object System.Threading.Mutex(
    $false,
    "Local\DividendOSDataUpdate"
)
$hasMutex = $false

function Import-ProtectedSecrets {
    $secretRoot = Join-Path $privateRoot "secrets"
    foreach ($name in @("JQUANTS_API_KEY", "EDINET_API_KEY")) {
        if (-not [string]::IsNullOrWhiteSpace(
            [Environment]::GetEnvironmentVariable($name, "Process")
        )) {
            continue
        }
        $path = Join-Path $secretRoot ($name.ToLowerInvariant() + ".dpapi")
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            continue
        }
        $pointer = [IntPtr]::Zero
        try {
            $protectedValue = (Get-Content -LiteralPath $path -Raw).Trim()
            $secureValue = ConvertTo-SecureString $protectedValue
            $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR(
                $secureValue
            )
            $plainValue = [Runtime.InteropServices.Marshal]::PtrToStringBSTR(
                $pointer
            )
            [Environment]::SetEnvironmentVariable($name, $plainValue, "Process")
        }
        finally {
            if ($pointer -ne [IntPtr]::Zero) {
                [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
            }
            Remove-Variable plainValue -ErrorAction SilentlyContinue
            Remove-Variable secureValue -ErrorAction SilentlyContinue
            Remove-Variable protectedValue -ErrorAction SilentlyContinue
        }
    }
}

function Find-Python {
    $localPython = Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\python.exe"
    if (Test-Path -LiteralPath $localPython -PathType Leaf) {
        return @{
            File = $localPython
            Prefix = @()
        }
    }
    $python = Get-Command "python.exe" -ErrorAction SilentlyContinue
    if ($python) {
        return @{
            File = $python.Source
            Prefix = @()
        }
    }
    $launcher = Get-Command "py.exe" -ErrorAction SilentlyContinue
    if ($launcher) {
        return @{
            File = $launcher.Source
            Prefix = @("-3")
        }
    }
    throw "Python 3.12 or later was not found."
}

function Backup-LastKnownGood {
    New-Item -ItemType Directory -Force -Path $backupRoot | Out-Null
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $destination = Join-Path $backupRoot $stamp
    New-Item -ItemType Directory -Force -Path $destination | Out-Null
    $files = @(
        "normalized\canonical.json",
        "derived\ranking.json",
        "read-model\app.json",
        "reports\latest-update.json"
    )
    foreach ($relative in $files) {
        $source = Join-Path $privateRoot $relative
        if (Test-Path -LiteralPath $source -PathType Leaf) {
            $name = ($relative -replace "[\\/]", "__")
            Copy-Item -LiteralPath $source -Destination (Join-Path $destination $name)
        }
    }
    $resolvedBackupRoot = [System.IO.Path]::GetFullPath($backupRoot)
    Get-ChildItem -LiteralPath $backupRoot -Directory |
        Sort-Object Name -Descending |
        Select-Object -Skip 14 |
        ForEach-Object {
            $target = [System.IO.Path]::GetFullPath($_.FullName)
            if ($target.StartsWith($resolvedBackupRoot + [System.IO.Path]::DirectorySeparatorChar)) {
                Remove-Item -LiteralPath $target -Recurse -Force
            }
        }
}

try {
    $hasMutex = $mutex.WaitOne(0)
    if (-not $hasMutex) {
        Write-Error "Another DividendOS data update is already running."
        exit 2
    }
    New-Item -ItemType Directory -Force -Path $logRoot | Out-Null
    Import-ProtectedSecrets
    $logPath = Join-Path $logRoot ("update-" + (Get-Date -Format "yyyyMMdd") + ".log")
    Backup-LastKnownGood
    $python = Find-Python
    $arguments = @()
    $arguments += $python.Prefix
    $arguments += (Join-Path $projectRoot "update_data.py")
    if ($SkipNetworkProviders) {
        $arguments += "--skip-jquants"
        $arguments += "--skip-edinet"
    }
    $startLine = "[{0}] DividendOS data update started." -f (Get-Date -Format "s")
    $startLine | Tee-Object -FilePath $logPath -Append
    & $python.File @arguments 2>&1 |
        Tee-Object -FilePath $logPath -Append
    $exitCode = $LASTEXITCODE
    $endLine = "[{0}] DividendOS data update finished with exit code {1}." -f (
        Get-Date -Format "s"
    ), $exitCode
    $endLine | Tee-Object -FilePath $logPath -Append
    exit $exitCode
}
catch {
    $message = "DividendOS data update failed: $($_.Exception.Message)"
    Write-Error $message
    exit 1
}
finally {
    if ($hasMutex) {
        $mutex.ReleaseMutex()
    }
    $mutex.Dispose()
}
