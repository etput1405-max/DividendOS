param(
    [ValidateSet("Both", "JQuants", "EDINET", "Status", "Clear")]
    [string]$Mode = "Both"
)

# ASCII-only source keeps this helper compatible with Windows PowerShell 5.1.
$ErrorActionPreference = "Stop"
$secretRoot = Join-Path $PSScriptRoot "data\private\secrets"

function Get-SecretPath {
    param([string]$Name)
    return Join-Path $secretRoot ($Name.ToLowerInvariant() + ".dpapi")
}

function Test-EncryptedSecret {
    param([string]$Name)
    $path = Get-SecretPath $Name
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        return $false
    }
    try {
        $protectedValue = (Get-Content -LiteralPath $path -Raw).Trim()
        $null = ConvertTo-SecureString $protectedValue
        return $true
    }
    catch {
        return $false
    }
}

function Test-Configured {
    param([string]$Name)
    $value = [Environment]::GetEnvironmentVariable($Name, "User")
    if (-not [string]::IsNullOrWhiteSpace($value)) {
        return $true
    }
    return Test-EncryptedSecret $Name
}

function Write-Status {
    $jquants = if (Test-Configured "JQUANTS_API_KEY") {
        "Configured"
    }
    else {
        "Missing"
    }
    $edinet = if (Test-Configured "EDINET_API_KEY") {
        "Configured"
    }
    else {
        "Missing"
    }
    Write-Host "J-Quants API key: $jquants"
    Write-Host "EDINET API key:    $edinet"
}

function Set-HiddenUserSecret {
    param(
        [string]$Name,
        [string]$Label
    )

    $secureValue = Read-Host "$Label API key" -AsSecureString
    $pointer = [IntPtr]::Zero
    $saved = $false
    try {
        $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureValue)
        if ([Runtime.InteropServices.Marshal]::ReadInt16($pointer) -eq 0) {
            throw "$Label API key was empty"
        }
        try {
            New-Item -ItemType Directory -Force -Path $secretRoot | Out-Null
            $protectedValue = ConvertFrom-SecureString $secureValue
            Set-Content -LiteralPath (Get-SecretPath $Name) -Value $protectedValue -Encoding ASCII
            $saved = Test-EncryptedSecret $Name
        }
        catch {
            # Some impersonated sessions cannot access the Windows DPAPI profile.
        }
        try {
            $plainValue = [Runtime.InteropServices.Marshal]::PtrToStringBSTR(
                $pointer
            )
            [Environment]::SetEnvironmentVariable($Name, $plainValue, "User")
            [Environment]::SetEnvironmentVariable($Name, $plainValue, "Process")
            $saved = $saved -or (-not [string]::IsNullOrWhiteSpace(
                [Environment]::GetEnvironmentVariable($Name, "User")
            ))
        }
        catch {
            # Managed Windows environments may deny HKCU environment writes.
        }
    }
    finally {
        if ($pointer -ne [IntPtr]::Zero) {
            [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
        }
        Remove-Variable plainValue -ErrorAction SilentlyContinue
        Remove-Variable secureValue -ErrorAction SilentlyContinue
    }
    if (-not $saved -or -not (Test-Configured $Name)) {
        throw "$Label API key could not be verified after saving"
    }
    Write-Host "$Label API key saved in protected local storage."
}

try {
    if ($Mode -eq "Status") {
        Write-Status
        exit 0
    }
    if ($Mode -eq "Clear") {
        foreach ($name in @("JQUANTS_API_KEY", "EDINET_API_KEY")) {
            try {
                [Environment]::SetEnvironmentVariable($name, $null, "User")
            }
            catch {
                # The protected local copy is still removed below.
            }
            $path = Get-SecretPath $name
            if (Test-Path -LiteralPath $path -PathType Leaf) {
                Remove-Item -LiteralPath $path -Force
            }
        }
        Write-Host "DividendOS API keys removed for the current Windows user."
        exit 0
    }
    if ($Mode -in @("Both", "JQuants")) {
        Set-HiddenUserSecret "JQUANTS_API_KEY" "J-Quants"
    }
    if ($Mode -in @("Both", "EDINET")) {
        Set-HiddenUserSecret "EDINET_API_KEY" "EDINET"
    }
    Write-Host ""
    Write-Status
    Write-Host ""
    Write-Host "Restart DividendOS and any open PowerShell windows."
    exit 0
}
catch {
    Write-Error "API key configuration failed: $($_.Exception.Message)"
    exit 1
}
