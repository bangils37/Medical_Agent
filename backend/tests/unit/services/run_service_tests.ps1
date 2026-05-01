#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Service Test Runner for Jini AI Agent Backend (PowerShell version)

.DESCRIPTION
    PowerShell wrapper for service unit tests that can be integrated with main test runners.
    This script provides an easy-to-use interface for running service-specific tests.

.PARAMETER Service
    Run tests for a specific service (e.g., audio, database)

.PARAMETER Coverage
    Enable coverage reporting and HTML generation

.PARAMETER Verbose
    Enable verbose output (-vv)

.PARAMETER NoOpen
    Do not auto-open HTML coverage report

.PARAMETER NoRunTests
    Only generate HTML report from existing XML results, do not run tests

.EXAMPLE
    .\run_service_tests.ps1
    # Run all service tests

.EXAMPLE
    .\run_service_tests.ps1 -Service audio
    # Run audio service tests

.EXAMPLE
    .\run_service_tests.ps1 -Coverage
    # Run all service tests with coverage

.EXAMPLE
    .\run_service_tests.ps1 -Service database -Coverage
    # Run database service tests with coverage
#>

param (
    [string]$Service,
    [switch]$Coverage,
    [switch]$Verbose,
    [switch]$NoOpen,
    [switch]$NoRunTests
)

# Get the script directory and construct path to Python script
$ScriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonScript = Join-Path -Path $ScriptPath -ChildPath "run_service_tests.py"

# Build command arguments
$PythonArgs = @()

if ($Service) {
    $PythonArgs += "--service"
    $PythonArgs += $Service
}

if ($Coverage) {
    $PythonArgs += "--coverage"
}

if ($Verbose) {
    $PythonArgs += "--verbose"
}

if ($NoOpen) {
    $PythonArgs += "--no-open"
}

if ($NoRunTests) {
    $PythonArgs += "--no-run-tests"
}

# Display info about what's being run
Write-Host "🚀 Running service tests via PowerShell wrapper..." -ForegroundColor Cyan
if ($Service) {
    Write-Host "Service: $Service" -ForegroundColor Cyan
}
if ($Coverage) {
    Write-Host "Coverage: Enabled" -ForegroundColor Cyan
}

# Execute the Python script with constructed arguments
Write-Host "Executing: python $PythonScript $PythonArgs" -ForegroundColor DarkGray
& python $PythonScript $PythonArgs

# Return the exit code from the Python script
exit $LASTEXITCODE
