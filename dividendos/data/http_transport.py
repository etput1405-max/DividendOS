"""Verified HTTPS transport with a Windows trust-store fallback.

Python TLS verification is never disabled.  On Windows, PowerShell 5.1 is used
as a narrowly scoped HTTPS broker because it validates with the Windows trust
store.  URL and headers are passed through the child environment, not command
line arguments, so API keys do not appear in process listings.
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
from collections.abc import Mapping
from urllib.error import HTTPError
from urllib.request import Request, urlopen

_POWERSHELL_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$headers = @{}
if ($env:DIVIDENDOS_HTTP_HEADERS_B64) {
  $json = [Text.Encoding]::UTF8.GetString(
    [Convert]::FromBase64String($env:DIVIDENDOS_HTTP_HEADERS_B64)
  )
  $object = $json | ConvertFrom-Json
  foreach ($property in $object.PSObject.Properties) {
    $headers[$property.Name] = [string]$property.Value
  }
}
$seconds = [int]$env:DIVIDENDOS_HTTP_TIMEOUT
$request = [System.Net.HttpWebRequest]::Create($env:DIVIDENDOS_HTTP_URL)
$request.Method = 'GET'
$request.Timeout = $seconds * 1000
$request.ReadWriteTimeout = $seconds * 1000
$request.AutomaticDecompression = (
  [System.Net.DecompressionMethods]::GZip -bor
  [System.Net.DecompressionMethods]::Deflate
)
foreach ($name in $headers.Keys) {
  if ($name -ieq 'Accept') {
    $request.Accept = $headers[$name]
  } elseif ($name -ieq 'User-Agent') {
    $request.UserAgent = $headers[$name]
  } else {
    $request.Headers.Add($name, $headers[$name])
  }
}
$response = $null
$stream = $null
$memory = $null
try {
  $response = $request.GetResponse()
  $stream = $response.GetResponseStream()
  $memory = New-Object System.IO.MemoryStream
  $stream.CopyTo($memory)
  $bytes = $memory.ToArray()
  [Console]::Out.Write([Convert]::ToBase64String($bytes))
} catch [System.Net.WebException] {
  if ($_.Exception.Response) {
    $status = [int]$_.Exception.Response.StatusCode
    [Console]::Error.Write("DIVIDENDOS_HTTP_STATUS:" + $status)
  }
  exit 23
} finally {
  if ($memory) { $memory.Dispose() }
  if ($stream) { $stream.Dispose() }
  if ($response) { $response.Dispose() }
}
"""
_ENCODED_SCRIPT = base64.b64encode(
    _POWERSHELL_SCRIPT.encode("utf-16-le")
).decode("ascii")


def _urllib_transport(
    url: str,
    headers: Mapping[str, str],
    timeout: float,
) -> bytes:
    request = Request(url, headers=dict(headers))
    with urlopen(request, timeout=timeout) as response:
        return response.read()


def windows_trust_https_transport(
    url: str,
    headers: Mapping[str, str],
    timeout: float,
) -> bytes:
    """Fetch bytes with normal certificate validation and no secret logging."""
    if os.name != "nt":
        return _urllib_transport(url, headers, timeout)
    environment = dict(os.environ)
    environment["DIVIDENDOS_HTTP_URL"] = url
    environment["DIVIDENDOS_HTTP_HEADERS_B64"] = base64.b64encode(
        json.dumps(dict(headers), separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    environment["DIVIDENDOS_HTTP_TIMEOUT"] = str(max(1, int(timeout)))
    try:
        completed = subprocess.run(
            [
                "powershell.exe",
                "-NoLogo",
                "-NoProfile",
                "-NonInteractive",
                "-EncodedCommand",
                _ENCODED_SCRIPT,
            ],
            check=False,
            capture_output=True,
            timeout=timeout + 10,
            env=environment,
        )
    finally:
        environment.pop("DIVIDENDOS_HTTP_URL", None)
        environment.pop("DIVIDENDOS_HTTP_HEADERS_B64", None)
    if completed.returncode != 0:
        status_match = re.search(
            rb"DIVIDENDOS_HTTP_STATUS:(\d{3})",
            completed.stderr,
        )
        if status_match:
            status = int(status_match.group(1))
            raise HTTPError(
                "https://provider.invalid/",
                status,
                f"HTTP status {status}",
                {},
                None,
            )
        raise OSError("Windows trust-store HTTPS request failed")
    try:
        return base64.b64decode(completed.stdout, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise OSError("Windows trust-store HTTPS response was invalid") from exc
