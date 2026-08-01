param()

# ASCII-only source keeps this test compatible with Windows PowerShell 5.1.
$ErrorActionPreference = "Stop"
$projectRoot = [System.IO.Path]::GetFullPath(
    [System.IO.Path]::Combine($PSScriptRoot, "..", "..")
)
$windowsPowerShell = Join-Path $env:SystemRoot (
    "System32\WindowsPowerShell\v1.0\powershell.exe"
)
$tempRoot = [System.IO.Path]::GetFullPath([System.IO.Path]::GetTempPath())
$sandbox = Join-Path $tempRoot (
    "DividendOS Launcher Test " + [System.Guid]::NewGuid().ToString("N")
)
$failures = [System.Collections.Generic.List[string]]::new()
$processes = [System.Collections.Generic.List[System.Diagnostics.Process]]::new()

function Assert-True {
    param([bool]$Condition, [string]$Message)
    if ($Condition) {
        Write-Host "PASS: $Message" -ForegroundColor Green
    }
    else {
        Write-Host "FAIL: $Message" -ForegroundColor Red
        $script:failures.Add($Message)
    }
}

function Get-FreePort {
    $probe = [System.Net.Sockets.TcpListener]::new(
        [System.Net.IPAddress]::Loopback,
        0
    )
    $probe.Start()
    try {
        return ([System.Net.IPEndPoint]$probe.LocalEndpoint).Port
    }
    finally {
        $probe.Stop()
    }
}

function Test-PortFree {
    param([int]$Port)
    $probe = [System.Net.Sockets.TcpListener]::new(
        [System.Net.IPAddress]::Loopback,
        $Port
    )
    try {
        $probe.Start()
        return $true
    }
    catch [System.Net.Sockets.SocketException] {
        return $false
    }
    finally {
        $probe.Stop()
    }
}

function Start-Launcher {
    param(
        [string]$Launcher,
        [string]$Arguments
    )
    $info = [System.Diagnostics.ProcessStartInfo]::new()
    $info.FileName = $windowsPowerShell
    $info.Arguments = (
        "-NoProfile -ExecutionPolicy Bypass -File `"$Launcher`" $Arguments"
    )
    $info.WorkingDirectory = $tempRoot
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $process = [System.Diagnostics.Process]::Start($info)
    $script:processes.Add($process)
    return $process
}

function Start-Wrapper {
    param(
        [string]$Wrapper,
        [string]$Arguments
    )
    $info = [System.Diagnostics.ProcessStartInfo]::new()
    $info.FileName = Join-Path $env:SystemRoot "System32\cmd.exe"
    $info.Arguments = "/d /c call `"$Wrapper`" $Arguments"
    $info.WorkingDirectory = $tempRoot
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $process = [System.Diagnostics.Process]::Start($info)
    $script:processes.Add($process)
    return $process
}

function Wait-ReadyFile {
    param(
        [string]$Path,
        [System.Diagnostics.Process]$Process
    )
    $deadline = [System.DateTime]::UtcNow.AddSeconds(10)
    while ([System.DateTime]::UtcNow -lt $deadline) {
        if ([System.IO.File]::Exists($Path)) {
            return [System.IO.File]::ReadAllText(
                $Path,
                [System.Text.Encoding]::ASCII
            )
        }
        if ($Process.HasExited) {
            break
        }
        Start-Sleep -Milliseconds 100
    }
    return $null
}

function Wait-Exit {
    param([System.Diagnostics.Process]$Process)
    if (-not $Process.WaitForExit(10000)) {
        $Process.Kill()
        $Process.WaitForExit()
        return $false
    }
    return $true
}

function Get-Response {
    param([string]$Uri)
    try {
        return Invoke-WebRequest -Uri $Uri -UseBasicParsing -TimeoutSec 5
    }
    catch {
        if ($_.Exception.Response) {
            return $_.Exception.Response
        }
        throw
    }
}

try {
    New-Item -ItemType Directory -Path $sandbox | Out-Null
    foreach ($item in @(
        "assets",
        "config",
        "data",
        "index.html",
        "manifest.webmanifest",
        "sw.js",
        "start_app.ps1",
        "Start-DividendOS.cmd"
    )) {
        Copy-Item -LiteralPath (Join-Path $projectRoot $item) -Destination $sandbox -Recurse
    }
    $launcher = Join-Path $sandbox "start_app.ps1"
    $wrapper = Join-Path $sandbox "Start-DividendOS.cmd"
    $wrapperText = [System.IO.File]::ReadAllText(
        $wrapper,
        [System.Text.Encoding]::ASCII
    )
    Assert-True ($wrapperText.Contains("%~dp0start_app.ps1")) (
        "double-click wrapper resolves the launcher from its own directory"
    )
    Assert-True ($wrapperText.Contains("Do not run this file directly inside the ZIP preview.")) (
        "double-click wrapper explains that the ZIP must be extracted"
    )

    $wrapperOnlyDirectory = Join-Path $sandbox "Wrapper Only"
    New-Item -ItemType Directory -Path $wrapperOnlyDirectory | Out-Null
    $wrapperOnly = Join-Path $wrapperOnlyDirectory "Start-DividendOS.cmd"
    Copy-Item -LiteralPath $wrapper -Destination $wrapperOnly
    $missingLauncherProcess = Start-Wrapper $wrapperOnly ""
    Assert-True (Wait-Exit $missingLauncherProcess) (
        "wrapper exits when start_app.ps1 is missing"
    )
    Assert-True ($missingLauncherProcess.ExitCode -eq 2) (
        "missing extracted files return exit code 2"
    )
    $missingLauncherOutput = (
        $missingLauncherProcess.StandardOutput.ReadToEnd() +
        $missingLauncherProcess.StandardError.ReadToEnd()
    )
    Assert-True ($missingLauncherOutput.Contains("Extract All")) (
        "missing extracted files display recovery instructions"
    )

    $wrapperPort = Get-FreePort
    $wrapperReady = Join-Path $sandbox "ready-wrapper.txt"
    $wrapperProcess = Start-Wrapper $wrapper (
        "-Port $wrapperPort -NoBrowser -StopAfterRequests 1 " +
        "-ReadyFile `"$wrapperReady`""
    )
    $wrapperUrl = Wait-ReadyFile $wrapperReady $wrapperProcess
    $wrapperResponse = Get-Response ($wrapperUrl + "index.html")
    Assert-True ($wrapperResponse.StatusCode -eq 200) (
        "double-click wrapper starts the application"
    )
    Assert-True ($wrapperProcess.WaitForExit(5000)) (
        "double-click wrapper exits after controlled stop"
    )
    Assert-True ($wrapperProcess.ExitCode -eq 0) (
        "double-click wrapper returns exit code 0"
    )
    Assert-True (Test-PortFree $wrapperPort) (
        "double-click wrapper releases the port"
    )

    $port = Get-FreePort
    $ready = Join-Path $sandbox "ready-explicit.txt"
    $server = Start-Launcher $launcher (
        "-Port $port -NoBrowser -StopAfterRequests 6 -ReadyFile `"$ready`""
    )
    $url = Wait-ReadyFile $ready $server
    Assert-True ($url -eq "http://127.0.0.1:$port/") (
        "launcher resolves files from its own directory with spaces"
    )

    $checks = @(
        @("", 200, "text/html", "<title>DividendOS</title>"),
        @("assets/js/app.js", 200, "text/javascript", "loadApplicationData"),
        @("assets/css/styles.css", 200, "text/css", ".app-frame"),
        @("manifest.webmanifest", 200, "application/manifest+json", "DividendOS"),
        @("assets/icons/dividendos.svg", 200, "image/svg+xml", "<svg"),
        @("missing-file.txt", 404, "text/plain", "")
    )
    foreach ($check in $checks) {
        $response = Get-Response ($url + $check[0])
        $status = [int]$response.StatusCode
        $contentType = [string]$response.Headers["Content-Type"]
        Assert-True ($status -eq $check[1]) (
            "$($check[0] -replace '^$', 'index.html') returns $($check[1])"
        )
        Assert-True ($contentType.StartsWith($check[2])) (
            "$($check[0] -replace '^$', 'index.html') has $($check[2]) MIME"
        )
        if ($check[3]) {
            $content = if ($response.Content -is [byte[]]) {
                [System.Text.Encoding]::UTF8.GetString($response.Content)
            }
            else {
                [string]$response.Content
            }
            Assert-True ($content.Contains($check[3])) (
                "$($check[0] -replace '^$', 'index.html') content is correct"
            )
        }
    }
    Assert-True (Wait-Exit $server) "server exits after controlled stop"
    Assert-True ($server.ExitCode -eq 0) "controlled stop returns exit code 0"
    Assert-True (Test-PortFree $port) "controlled stop releases the port"

    $browserFailurePort = Get-FreePort
    $browserReady = Join-Path $sandbox "ready-browser-failure.txt"
    $browserFailure = Start-Launcher $launcher (
        "-Port $browserFailurePort -BrowserExecutable " +
        "`"Z:\missing-browser.exe`" -StopAfterRequests 1 " +
        "-ReadyFile `"$browserReady`""
    )
    $browserUrl = Wait-ReadyFile $browserReady $browserFailure
    $browserResponse = Get-Response $browserUrl
    Assert-True ($browserResponse.StatusCode -eq 200) (
        "browser launch failure does not stop the server"
    )
    Assert-True (Wait-Exit $browserFailure) (
        "browser-failure test exits after controlled stop"
    )
    Assert-True ($browserFailure.ExitCode -eq 0) (
        "browser launch failure is non-fatal"
    )
    Assert-True (Test-PortFree $browserFailurePort) (
        "browser-failure test releases the port"
    )

    $occupiedPort = Get-FreePort
    $occupied = [System.Net.Sockets.TcpListener]::new(
        [System.Net.IPAddress]::Loopback,
        $occupiedPort
    )
    $occupied.Start()
    try {
        $portFailure = Start-Launcher $launcher (
            "-Port $occupiedPort -NoBrowser"
        )
        Assert-True (Wait-Exit $portFailure) (
            "occupied-port failure exits without hanging"
        )
        Assert-True ($portFailure.ExitCode -ne 0) (
            "occupied explicit port returns a nonzero exit code"
        )
    }
    finally {
        $occupied.Stop()
    }

    $blocker = [System.Net.Sockets.TcpListener]::new(
        [System.Net.IPAddress]::Loopback,
        8000
    )
    $blockerStarted = $false
    try {
        try {
            $blocker.Start()
            $blockerStarted = $true
        }
        catch [System.Net.Sockets.SocketException] {
            # Another process already occupying 8000 is also a valid test setup.
        }
        $autoReady = Join-Path $sandbox "ready-auto.txt"
        $autoServer = Start-Launcher $launcher (
            "-NoBrowser -StopAfterRequests 1 -ReadyFile `"$autoReady`""
        )
        $autoUrl = Wait-ReadyFile $autoReady $autoServer
        Assert-True (-not [string]::IsNullOrWhiteSpace($autoUrl)) (
            "automatic port selection publishes a local URL"
        )
        $autoUri = [System.Uri]$autoUrl
        Assert-True ($autoUri.Host -eq "127.0.0.1") (
            "automatic port binds only to loopback"
        )
        Assert-True ($autoUri.Port -ne 8000) (
            "automatic selection skips an occupied port"
        )
        $autoResponse = Get-Response $autoUrl
        Assert-True ($autoResponse.StatusCode -eq 200) (
            "automatic-port server returns the application"
        )
        Assert-True (Wait-Exit $autoServer) (
            "automatic-port server exits after controlled stop"
        )
        Assert-True (Test-PortFree $autoUri.Port) (
            "automatic-port server releases its port"
        )
    }
    finally {
        if ($blockerStarted) {
            $blocker.Stop()
        }
    }
}
catch {
    $failures.Add("Unexpected test error: $($_.Exception.Message)")
    Write-Host "FAIL: $($_.Exception.ToString())" -ForegroundColor Red
}
finally {
    foreach ($process in $processes) {
        if ($process -and -not $process.HasExited) {
            $process.Kill()
            $process.WaitForExit()
        }
        if ($process) {
            $process.Dispose()
        }
    }
    $sandboxFull = [System.IO.Path]::GetFullPath($sandbox)
    $safePrefix = $tempRoot + [System.IO.Path]::DirectorySeparatorChar
    if (
        $sandboxFull.StartsWith(
            $safePrefix,
            [System.StringComparison]::OrdinalIgnoreCase
        ) -and
        [System.IO.Path]::GetFileName($sandboxFull).StartsWith(
            "DividendOS Launcher Test ",
            [System.StringComparison]::Ordinal
        ) -and
        [System.IO.Directory]::Exists($sandboxFull)
    ) {
        Remove-Item -LiteralPath $sandboxFull -Recurse -Force
    }
}

if ($failures.Count -gt 0) {
    Write-Host ""
    Write-Host "$($failures.Count) launcher test(s) failed." -ForegroundColor Red
    foreach ($failure in $failures) {
        Write-Host " - $failure" -ForegroundColor Red
    }
    exit 1
}

Write-Host ""
Write-Host "All launcher tests passed." -ForegroundColor Green
exit 0
