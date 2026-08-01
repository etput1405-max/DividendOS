param(
    [ValidateScript({ $_ -eq 0 -or ($_ -ge 1024 -and $_ -le 65535) })]
    [int]$Port = 0,
    [switch]$NoBrowser,
    [string]$BrowserExecutable = "",
    [ValidateRange(0, 1000)]
    [int]$StopAfterRequests = 0,
    [string]$ReadyFile = ""
)

# ASCII-only source keeps this launcher compatible with Windows PowerShell 5.1.
$ErrorActionPreference = "Stop"
$projectRoot = [System.IO.Path]::GetFullPath($PSScriptRoot)
$address = [System.Net.IPAddress]::Loopback
$listener = $null
$exitCode = 0
$requestCount = 0
$mimeTypes = @{
    ".html" = "text/html; charset=utf-8"
    ".css" = "text/css; charset=utf-8"
    ".js" = "text/javascript; charset=utf-8"
    ".mjs" = "text/javascript; charset=utf-8"
    ".json" = "application/json; charset=utf-8"
    ".webmanifest" = "application/manifest+json; charset=utf-8"
    ".svg" = "image/svg+xml"
    ".csv" = "text/csv; charset=utf-8"
}

function Start-LocalListener {
    param([int]$RequestedPort)

    if ($RequestedPort -ne 0) {
        $candidate = [System.Net.Sockets.TcpListener]::new($address, $RequestedPort)
        $candidate.Start()
        return $candidate
    }

    foreach ($candidatePort in 8000..8099) {
        $candidate = [System.Net.Sockets.TcpListener]::new($address, $candidatePort)
        try {
            $candidate.Start()
            return $candidate
        }
        catch [System.Net.Sockets.SocketException] {
            $candidate.Stop()
        }
    }

    $candidate = [System.Net.Sockets.TcpListener]::new($address, 0)
    $candidate.Start()
    return $candidate
}

function Send-Response {
    param(
        [System.IO.Stream]$Stream,
        [int]$StatusCode,
        [string]$StatusText,
        [string]$ContentType,
        [byte[]]$Body,
        [bool]$IncludeBody
    )
    $header = (
        "HTTP/1.1 $StatusCode $StatusText`r`n" +
        "Content-Type: $ContentType`r`n" +
        "Content-Length: $($Body.Length)`r`n" +
        "Cache-Control: no-store`r`n" +
        "X-Content-Type-Options: nosniff`r`n" +
        "Connection: close`r`n`r`n"
    )
    $headerBytes = [System.Text.Encoding]::ASCII.GetBytes($header)
    $Stream.Write($headerBytes, 0, $headerBytes.Length)
    if ($IncludeBody -and $Body.Length -gt 0) {
        $Stream.Write($Body, 0, $Body.Length)
    }
    $Stream.Flush()
}

function Invoke-StaticRequest {
    param(
        [System.IO.Stream]$Stream,
        [System.IO.StreamReader]$Reader
    )

    $requestLine = $Reader.ReadLine()
    while ($null -ne ($line = $Reader.ReadLine()) -and $line -ne "") {
        # Drain request headers before writing the response.
    }
    if ($requestLine -notmatch "^(GET|HEAD) ([^ ]+) HTTP/") {
        $body = [System.Text.Encoding]::UTF8.GetBytes("Method not allowed")
        Send-Response $Stream 405 "Method Not Allowed" "text/plain; charset=utf-8" $body $true
        return
    }

    $method = $Matches[1]
    $requestTarget = $Matches[2]
    $requestUri = [System.Uri]::new("http://127.0.0.1$requestTarget")
    $relativePath = [System.Uri]::UnescapeDataString(
        $requestUri.AbsolutePath.TrimStart("/")
    )
    if ([string]::IsNullOrWhiteSpace($relativePath)) {
        $relativePath = "index.html"
    }
    $relativePath = $relativePath.Replace(
        "/",
        [System.IO.Path]::DirectorySeparatorChar
    )
    $candidate = [System.IO.Path]::GetFullPath(
        [System.IO.Path]::Combine($projectRoot, $relativePath)
    )
    $insideRoot = (
        $candidate.StartsWith(
            $projectRoot + [System.IO.Path]::DirectorySeparatorChar,
            [System.StringComparison]::OrdinalIgnoreCase
        ) -or
        $candidate.Equals(
            $projectRoot,
            [System.StringComparison]::OrdinalIgnoreCase
        )
    )
    if (-not $insideRoot) {
        $body = [System.Text.Encoding]::UTF8.GetBytes("Forbidden")
        Send-Response $Stream 403 "Forbidden" "text/plain; charset=utf-8" $body ($method -eq "GET")
        return
    }
    if ([System.IO.Directory]::Exists($candidate)) {
        $candidate = [System.IO.Path]::Combine($candidate, "index.html")
    }
    if (-not [System.IO.File]::Exists($candidate)) {
        $body = [System.Text.Encoding]::UTF8.GetBytes("Not found")
        Send-Response $Stream 404 "Not Found" "text/plain; charset=utf-8" $body ($method -eq "GET")
        return
    }
    $extension = [System.IO.Path]::GetExtension($candidate).ToLowerInvariant()
    $contentType = $mimeTypes[$extension]
    if (-not $contentType) {
        $contentType = "application/octet-stream"
    }
    $body = [System.IO.File]::ReadAllBytes($candidate)
    Send-Response $Stream 200 "OK" $contentType $body ($method -eq "GET")
}

try {
    $listener = Start-LocalListener $Port
    $selectedPort = ([System.Net.IPEndPoint]$listener.LocalEndpoint).Port
    $prefix = "http://127.0.0.1:$selectedPort/"

    if ($ReadyFile) {
        $readyPath = [System.IO.Path]::GetFullPath($ReadyFile)
        $readyDirectory = [System.IO.Path]::GetDirectoryName($readyPath)
        if (-not [System.IO.Directory]::Exists($readyDirectory)) {
            throw "Ready-file directory does not exist: $readyDirectory"
        }
        [System.IO.File]::WriteAllText(
            $readyPath,
            $prefix,
            [System.Text.Encoding]::ASCII
        )
    }

    Write-Host ""
    Write-Host "DividendOS is running at $prefix" -ForegroundColor Green
    Write-Host "Press Ctrl+C or close this window to stop." -ForegroundColor DarkGray
    Write-Host ""
    if (-not $NoBrowser) {
        try {
            if ($BrowserExecutable) {
                Start-Process -FilePath $BrowserExecutable -ArgumentList $prefix
            }
            else {
                Start-Process -FilePath $prefix
            }
        }
        catch {
            Write-Warning "Browser could not open. Open this URL manually: $prefix"
        }
    }

    while ($true) {
        $client = $listener.AcceptTcpClient()
        try {
            $stream = $client.GetStream()
            $reader = [System.IO.StreamReader]::new(
                $stream,
                [System.Text.Encoding]::ASCII,
                $false,
                1024,
                $true
            )
            Invoke-StaticRequest $stream $reader
        }
        catch {
            Write-Warning "Request failed: $($_.Exception.Message)"
            if ($stream -and $stream.CanWrite) {
                $body = [System.Text.Encoding]::UTF8.GetBytes("Internal server error")
                Send-Response $stream 500 "Internal Server Error" "text/plain; charset=utf-8" $body $true
            }
        }
        finally {
            $client.Close()
        }

        $requestCount += 1
        if ($StopAfterRequests -gt 0 -and $requestCount -ge $StopAfterRequests) {
            break
        }
    }
}
catch {
    [System.Console]::Error.WriteLine(
        "DividendOS could not start: $($_.Exception.Message)"
    )
    [System.Console]::Error.WriteLine(
        "Try automatic port selection or specify another port with -Port."
    )
    $exitCode = 1
}
finally {
    if ($listener) {
        $listener.Stop()
    }
    if ($ReadyFile -and $exitCode -ne 0) {
        Remove-Item -LiteralPath $ReadyFile -Force -ErrorAction SilentlyContinue
    }
}

exit $exitCode
