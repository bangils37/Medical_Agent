# PowerShell script to run mock tests for specific agents or all agents
param(
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$Agents = @()
)

Write-Host "Starting Jini AI Agent Backend Mock Test Execution" -ForegroundColor Green

# Check if Python environment is set up
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Python not found in PATH. Please ensure Python is installed and in your PATH." -ForegroundColor Red
    exit 1
}

# Execute the mock test script
if ($Agents.Count -gt 0) {
    $agentList = $Agents -join ","
    Write-Host "Running mock tests for specific agents: $agentList" -ForegroundColor Cyan
    python run_mock_tests.py --agents $agentList
} else {
    Write-Host "Running mock tests for all agents..." -ForegroundColor Cyan
    python run_mock_tests.py
}

# Check if the HTML report was generated
if (Test-Path "JINI_MOCK_TEST_RESULTS.html") {
    Write-Host "Opening HTML mock test report..." -ForegroundColor Green
    Start-Process "JINI_MOCK_TEST_RESULTS.html"
} else {
    Write-Host "Error: Mock test report was not generated." -ForegroundColor Red
}
