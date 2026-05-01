# Jini AI Agent Testing Framework

This repository includes two testing approaches for the Jini AI Agent Backend:

1. **Live API Testing**: Tests against the running backend server
2. **Mock Testing**: Tests agent logic without requiring a running server

## Prerequisites

- Python 3.x
- PowerShell (for Windows users)
- Backend code cloned to your local machine

## Installation

No additional installation is required beyond the standard Jini AI Agent Backend dependencies.

## Live API Testing

### Description

The live API tests send actual HTTP requests to a running backend server. This allows you to verify the complete request-response cycle, including API authentication, message processing, agent selection, and tool invocation.

### Running Live Tests

1. Start the backend server:
   ```bash
   python -m backend.app.app --port 8000
   ```

2. Run the tests for all agents:
   ```powershell
   .\run_all_tests.ps1
   ```

3. Run tests for specific agents:
   ```powershell
   # Test a single agent
   .\run_all_tests.ps1 WeatherAgent

   # Test multiple agents
   .\run_all_tests.ps1 WeatherAgent FoodAgent FamilyAgent
   ```

### Test Results

- Results are saved to `test_results.json`
- An HTML report is generated at `JINI_MULTI_AGENT_TEST_RESULTS.html`

## Mock Testing

### Description

The mock testing framework simulates agent behavior without making actual API calls. It directly loads the agent tool implementations and verifies that the expected tools would be called for each test case. This is useful for:

- Verifying that test expectations match agent implementations
- Faster testing without requiring a running server
- Validating test cases during development

### Running Mock Tests

1. Run mock tests for all agents:
   ```powershell
   .\run_mock_tests.ps1
   ```

2. Run mock tests for specific agents:
   ```powershell
   # Test a single agent
   .\run_mock_tests.ps1 WeatherAgent

   # Test multiple agents
   .\run_mock_tests.ps1 WeatherAgent FoodAgent FamilyAgent
   ```

### Mock Test Results

- Results are saved to `mock_test_results.json`
- An HTML report is generated at `JINI_MOCK_TEST_RESULTS.html`

## Test Plan Structure

The test plan is defined in `enhanced_test_plan.yaml` and follows this structure:

```yaml
- agent: AgentName
  tests:
    - id: TEST-01
      question: "Description of test"
      inputs: 
        message: 
          text: "User input message text"
          type: "text"
      expected_tools:
        - name: tool_name
          params:
            param1: value1
            param2: value2
```

Key components:
- `agent`: The name of the agent being tested
- `tests`: Array of test cases for this agent
  - `id`: Unique identifier for the test
  - `question`: Description of what's being tested
  - `inputs`: The input data to send to the agent
  - `expected_tools`: The tools expected to be called by the agent
    - `name`: Name of the tool
    - `params`: Parameters expected to be passed to the tool

## Available Agents

The following agents are available for testing:

- WeatherAgent
- FoodAgent
- FamilyAgent
- EventManagerAgent
- EntertainmentAgent
- MedicalAgent
- OrchestratorAgent
- MapsAgent
- EmotionalSupportAgent
- GreetingAgent
- SearcherAgent
- TVControlAgent
- VideoCallAgent
- SystemControlAgent

## Best Practices

1. **Test Naming**: Include expected tool calls in the test question for better validation
2. **Comprehensive Coverage**: Ensure test cases cover all tools for each agent
3. **Run Both Test Types**: Use mock tests to validate logic and live tests to verify integration
4. **Regular Testing**: Run tests after any changes to agent implementations
5. **Check Failed Tests**: Examine tool calls in the HTML report to diagnose issues
