# Builds the portable Windows ZIP and/or the Linux files (through WSL2) with BeeWare Briefcase, and tests them.
# Run with --help for details.
[CmdletBinding(PositionalBinding = $false)]
param(
    [ValidateSet('Windows', 'Linux', 'All')]
    [string]$Target = 'All',

    [string]$OutputFolder,

    [string]$Distribution,

    [Alias('h')]
    [switch]$Help,

    [Parameter(ValueFromRemainingArguments)]
    [string[]]$Rest
)

$ErrorActionPreference = 'Stop'
$BriefcaseVersion = '0.4.8'
$PythonVersion = '3.13'

if ($Help -or $Rest -contains '--help' -or $Rest -contains '/?') {
    Get-Help $PSCommandPath -Full
    exit 0
}
if ($Rest) {
    Write-Host "ERROR: Unknown option: $($Rest -join ' ') (try --help)" -ForegroundColor Red
    exit 2
}

function Copy-Source {
    <#
    .SYNOPSIS
    Copies the files a build needs into a clean folder.
    .DESCRIPTION
    Only the listed project files are copied, so nothing in the project folder changes.
    .PARAMETER Destination
    The folder to create.
    .PARAMETER WithTests
    Also copies the sample files and the build scripts (the Linux build runs from the copy).
    .EXAMPLE
    Copy-Source -Destination C:\Temp\source
    #>
    param([Parameter(Mandatory)][string]$Destination, [switch]$WithTests)
    $null = New-Item -ItemType Directory -Path $Destination
    $names = 'src', 'pyproject.toml', 'README.md', 'CHANGELOG.md', 'LICENSE'
    if ($WithTests) { $names += 'packaging', 'tests' }
    foreach ($name in $names) { Copy-Item -Recurse -Path (Join-Path $Project $name) -Destination $Destination }
}

function Invoke-Checked {
    <#
    .SYNOPSIS
    Runs a program and stops the build when it returns an unexpected exit code.
    .DESCRIPTION
    Returns what the program printed.
    .PARAMETER Program
    The program to run.
    .PARAMETER Arguments
    Its arguments.
    .PARAMETER ExpectedCode
    The exit code that means success.
    .EXAMPLE
    Invoke-Checked -Program .\qtdv.exe -Arguments '--version'
    #>
    param([Parameter(Mandatory)][string]$Program, [string[]]$Arguments = @(), [int]$ExpectedCode = 0)
    $PSNativeCommandUseErrorActionPreference = $false
    $output = & $Program @Arguments 2>&1 | ForEach-Object { "$_" }
    if ($LASTEXITCODE -ne $ExpectedCode) {
        $output | Select-Object -Last 40 | Write-Host
        throw "$(Split-Path -Leaf $Program) $Arguments returned $LASTEXITCODE instead of $ExpectedCode."
    }
    $output
}

function New-WindowsBuild {
    <#
    .SYNOPSIS
    Builds and tests the Windows ZIP.
    .DESCRIPTION
    The ZIP is copied to the output folder only after every check has passed.
    .EXAMPLE
    New-WindowsBuild
    #>
    Write-Host "Building qtdv $Version for Windows..." -ForegroundColor Cyan
    $source = Join-Path $Work 'source'
    Copy-Source -Destination $source
    Push-Location $source
    try {
        $null = Invoke-Checked uvx @('--python', $PythonVersion, "briefcase==$BriefcaseVersion",
            'package', 'windows', '-p', 'zip', '--adhoc-sign', '--no-input')
    }
    finally { Pop-Location }

    Write-Host 'Testing the ZIP...' -ForegroundColor Cyan
    $built = Join-Path $source "dist\qtdv-$Version.zip"
    $check = Join-Path $Work 'check 1'   # the space is deliberate: people have such folders
    Expand-Archive -Path $built -DestinationPath $check
    $program = Get-ChildItem -Path $check -Recurse -Filter 'qtdv.exe' | Select-Object -First 1
    if (-not $program) { throw 'The ZIP has no qtdv.exe.' }
    if ((Invoke-Checked $program.FullName '--version') -ne "qtdv $Version") { throw '--version gave the wrong answer.' }
    $null = Invoke-Checked $program.FullName '--help'
    $null = Invoke-Checked $program.FullName (Join-Path $check 'no such folder') -ExpectedCode 2

    # qtdv.exe ignores PYTHONPATH, so the test goes into this extracted copy. The ZIP itself is not changed.
    Copy-Item (Join-Path $PSScriptRoot 'smoke_test.py') (Join-Path $program.DirectoryName 'app')
    $env:BRIEFCASE_MAIN_MODULE = 'smoke_test'
    try { Invoke-Checked $program.FullName @((Join-Path $Project 'tests\data'), $Version) | Write-Host }
    finally { Remove-Item Env:BRIEFCASE_MAIN_MODULE }

    $name = "qtdv-$Version-windows-x64.zip"
    Copy-Item $built (Join-Path $OutputFolder $name)
    $hash = (Get-FileHash (Join-Path $OutputFolder $name) -Algorithm SHA256).Hash.ToLower()
    Set-Content -Path (Join-Path $OutputFolder 'SHA256SUMS-windows.txt') -Value "$hash  $name"
}

function New-LinuxBuild {
    <#
    .SYNOPSIS
    Runs build_linux.sh inside WSL2.
    .DESCRIPTION
    WSL may not see every Windows drive, so the source and the results pass through the temporary folder.
    .EXAMPLE
    New-LinuxBuild
    #>
    $source = Join-Path $Work 'linux'
    Copy-Source -Destination $source -WithTests
    $script = Join-Path $source 'packaging\build_linux.sh'
    [IO.File]::WriteAllText($script, [IO.File]::ReadAllText($script).Replace("`r`n", "`n"))
    $wsl = @()
    if ($Distribution) { $wsl = '-d', $Distribution }
    $PSNativeCommandUseErrorActionPreference = $false
    Push-Location $source   # wsl starts in the matching Linux folder
    try { & wsl.exe @wsl -- bash packaging/build_linux.sh result }
    finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw "The Linux build returned $LASTEXITCODE." }
    Copy-Item (Join-Path $source 'result\*') $OutputFolder
}

$Project = Split-Path -Parent $PSScriptRoot
if (-not $OutputFolder) { $OutputFolder = Join-Path $Project 'dist' }
$OutputFolder = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputFolder)
$Work = Join-Path ([IO.Path]::GetTempPath()) "qtdv-build-$([IO.Path]::GetRandomFileName())"
try {
    $needed = @()
    if ($Target -ne 'Linux') { $needed += 'uvx' }
    if ($Target -ne 'Windows') { $needed += 'wsl.exe' }
    foreach ($tool in $needed) {
        if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "$tool was not found. Install it and try again." }
    }
    $match = Select-String -Path (Join-Path $Project 'pyproject.toml') -Pattern '^version = "(.+)"' | Select-Object -First 1
    if (-not $match) { throw 'No version found in pyproject.toml.' }
    $Version = $match.Matches[0].Groups[1].Value
    $null = New-Item -ItemType Directory -Force -Path $OutputFolder
    $null = New-Item -ItemType Directory -Path $Work
    if ($Target -ne 'Linux') { New-WindowsBuild }
    if ($Target -ne 'Windows') { New-LinuxBuild }
    Write-Host "Done. Files are in $OutputFolder" -ForegroundColor Green
}
catch {
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
finally {
    if (Test-Path $Work) { Remove-Item -Recurse -Force $Work }
}


<#
.SYNOPSIS
Builds the portable (no installation) versions of qtdv for Windows and Linux.

.DESCRIPTION
Uses BeeWare Briefcase in a temporary folder, tests the finished files, and copies them to the output folder
only when every test passes. The Linux files are built inside WSL2. Nothing is installed system-wide.

Files made:
  qtdv-<version>-windows-x64.zip
  qtdv-<version>-x86_64.AppImage
  qtdv-<version>-linux-x86_64.tar.gz
  SHA256SUMS-windows.txt and SHA256SUMS-linux.txt

.PARAMETER Target
What to build: Windows, Linux or All (default).

.PARAMETER OutputFolder
Where the files go. Default: the dist folder of the project.

.PARAMETER Distribution
The WSL distribution to use. Default: the one WSL starts by itself. See "wsl -l".

.PARAMETER Help
Shows this help. --help, -h and /? also work.

.PARAMETER Rest
Catches unknown options so they can be reported.

.EXAMPLE
.\packaging\build_portable.ps1

.EXAMPLE
.\packaging\build_portable.ps1 -Target Linux -Distribution Debian
#>
