# PowerShell script for comprehensive testing on Windows
# Run Comprehensive Tests for Jini AI Agent Backend

param(
    [switch]$UnitOnly,
    [switch]$IntegrationOnly,
    [switch]$NoCoverage,
    [switch]$NoHtml,
    [switch]$Verbose,
    [switch]$Help
)

if ($Help) {
    Write-Host "Comprehensive Test Runner for Jini AI Agent Backend" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Usage: .\run_tests.ps1 [OPTIONS]"
    Write-Host ""
    Write-Host "Options:"
    Write-Host "  -UnitOnly           Run only unit tests"
    Write-Host "  -IntegrationOnly    Run only integration tests"
    Write-Host "  -NoCoverage        Skip coverage reporting"
    Write-Host "  -NoHtml            Skip HTML report generation"
    Write-Host "  -Verbose           Extra verbose output"
    Write-Host "  -Help              Show this help message"
    Write-Host ""
    Write-Host "Examples:"
    Write-Host "  .\run_tests.ps1                    # Run all tests with full reporting"
    Write-Host "  .\run_tests.ps1 -UnitOnly         # Run only unit tests"
    Write-Host "  .\run_tests.ps1 -Verbose          # Run with extra verbose output"
    exit 0
}

# Get timestamp for unique report names
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"

# Change to backend directory
Set-Location "$PSScriptRoot\backend"

Write-Host "🚀 COMPREHENSIVE TEST EXECUTION STARTED" -ForegroundColor Green
Write-Host "Timestamp: $timestamp" -ForegroundColor Yellow
Write-Host "Working directory: $(Get-Location)" -ForegroundColor Yellow

# Activate conda environment and run tests
$testType = if ($UnitOnly) { "UNIT TESTS" } elseif ($IntegrationOnly) { "INTEGRATION TESTS" } else { "ALL TESTS" }

Write-Host "`n$('='*80)" -ForegroundColor Cyan
Write-Host "🧪 Running $testType" -ForegroundColor Cyan
Write-Host "$('='*80)" -ForegroundColor Cyan

# Build pytest command
$pytestCmd = @(
    "conda", "run", "--name", "jini-ai-agent", 
    "python", "-m", "pytest"
)

# Add common flags
$pytestCmd += @(
    "-v"
    "--tb=short"
    "--durations=10"
)

# Add capture mode
if ($Verbose) {
    $pytestCmd += "--capture=no"
} else {
    $pytestCmd += "--capture=sys"
}

# Add coverage flags
if (-not $NoCoverage) {
    $pytestCmd += @(
        "--cov=backend"
        "--cov-report=term-missing"
        "--cov-report=html:comprehensive_coverage_$timestamp"
        "--cov-report=xml:comprehensive_coverage.xml"
        "--cov-fail-under=50"
    )
}

# Add HTML report flags
if (-not $NoHtml) {
    $pytestCmd += @(
        "--html=comprehensive_test_report_$timestamp.html"
        "--self-contained-html"
    )
}

# Add test paths
if ($UnitOnly) {
    $pytestCmd += "tests/unit/"
} elseif ($IntegrationOnly) {
    $pytestCmd += "tests/integration/"
} else {
    $pytestCmd += "tests/"
}

# Execute the command
Write-Host "Command: $($pytestCmd -join ' ')" -ForegroundColor Yellow
Write-Host ""

$process = Start-Process -FilePath $pytestCmd[0] -ArgumentList $pytestCmd[1..($pytestCmd.Length-1)] -Wait -NoNewWindow -PassThru

# Check exit code
$success = $process.ExitCode -eq 0

# Results summary
Write-Host "`n$('='*80)" -ForegroundColor Cyan
Write-Host "📊 COMPREHENSIVE TEST EXECUTION SUMMARY" -ForegroundColor Cyan
Write-Host "$('='*80)" -ForegroundColor Cyan

if ($success) {
    Write-Host "Overall Status: ✅ SUCCESS" -ForegroundColor Green
} else {
    Write-Host "Overall Status: ❌ FAILED" -ForegroundColor Red
}

Write-Host "Timestamp: $timestamp" -ForegroundColor Yellow

# Show report locations
if (-not $NoCoverage -and $success) {
    Write-Host "📊 Coverage Report: comprehensive_coverage_$timestamp\index.html" -ForegroundColor Blue
}

if (-not $NoHtml) {
    Write-Host "📋 HTML Test Report: comprehensive_test_report_$timestamp.html" -ForegroundColor Blue
}

Write-Host "📄 Detailed logs: test_execution.log" -ForegroundColor Blue
Write-Host "📊 Test results: comprehensive_test_results.json" -ForegroundColor Blue

Write-Host "$('='*80)" -ForegroundColor Cyan

# Open reports in browser if successful
if ($success -and -not $NoHtml) {
    $htmlReport = "comprehensive_test_report_$timestamp.html"
    if (Test-Path $htmlReport) {
        Write-Host "🌐 Opening HTML report in browser..." -ForegroundColor Green
        Start-Process $htmlReport
    }
}

if ($success -and -not $NoCoverage) {
    $coverageIndex = "comprehensive_coverage_$timestamp\index.html"
    if (Test-Path $coverageIndex) {
        Write-Host "🌐 Opening coverage report in browser..." -ForegroundColor Green
        Start-Process $coverageIndex
    }
}

exit $process.ExitCode
