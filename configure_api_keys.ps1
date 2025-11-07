param(
    [ValidateSet("Both", "JQuants", "EDINET", "Status", "Clear")]
    [string]$Mode = "Both"
)

# ASCII-only source keeps this helper compatible with Windows PowerShell 5.1.
$ErrorActionPreference = "Stop"

function Test-Configured {
    param([string]$Name)
    $value = [Environment]::GetEnvironmentVariable($Name, "User")
    return -not [string]::IsNullOrWhiteSpace($value)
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
    try {
        $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR(
            $secureValue
        )
        $plainValue = [Runtime.InteropServices.Marshal]::PtrToStringBSTR(
            $pointer
        )
        if ([string]::IsNullOrWhiteSpace($plainValue)) {
            throw "$Label API key was empty"
        }
        [Environment]::SetEnvironmentVariable($Name, $plainValue, "User")
        [Environment]::SetEnvironmentVariable($Name, $plainValue, "Process")
    }
    finally {
        if ($pointer -ne [IntPtr]::Zero) {
            [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
        }
        Remove-Variable plainValue -ErrorAction SilentlyContinue
        Remove-Variable secureValue -ErrorAction SilentlyContinue
    }
    Write-Host "$Label API key saved for the current Windows user."
}

try {
    if ($Mode -eq "Status") {
        Write-Status
        exit 0
    }
    if ($Mode -eq "Clear") {
        [Environment]::SetEnvironmentVariable(
            "JQUANTS_API_KEY",
            $null,
            "User"
        )
        [Environment]::SetEnvironmentVariable(
            "EDINET_API_KEY",
            $null,
            "User"
        )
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
