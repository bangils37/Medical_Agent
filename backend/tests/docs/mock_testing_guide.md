# Mock Testing Guide

## Overview
The mock testing framework validates agent execution logic by mocking external dependencies (APIs, LLMs, services) and focusing on whether agents call the correct tools with proper parameters.

## Running Mock Tests

### Run All Available Agents
```bash
python run_mock_tests.py
```

### Run Specific Agents
```bash
python run_mock_tests.py --agents WeatherAgent,FoodAgent,FamilyAgent
```

### Currently Working Agents
- **WeatherAgent**: 100% success (5/5 tests)
- **FoodAgent**: 100% success (5/5 tests) 
- **FamilyAgent**: 100% success (5/5 tests)
- **EntertainmentAgent**: 100% success (5/5 tests)
- **MapsAgent**: 100% success (2/2 tests)

### Test Results
- **JSON Results**: `mock_test_results.json`
- **HTML Report**: `JINI_MOCK_TEST_RESULTS.html`

## How Mock Tests Work

1. **Tool Detection**: Automatically discovers agent tools (StructuredTool objects)
2. **Mocking**: Patches tool functions with tracking mocks that return realistic JSON responses
3. **LLM Mocking**: MockLLMService generates contextual responses based on expected tools
4. **Validation**: Checks if expected tools were called with correct parameters

## Test Structure (enhanced_test_plan.yaml)

```yaml
- agent: WeatherAgent
  tests:
  - id: WA-01
    question: Get current weather and clothing advice
    inputs:
      message:
        text: Thời tiết Hà Nội hôm nay thế nào, tôi nên mặc gì?
        type: text
    expected_tools:
      - name: get_weather_info
        params:
          location: Hanoi
          category: general_weather
      - name: get_weather_advice
        params:
          date_description: hôm nay
          location: Hanoi
          advice_type: clothing
```

## Adding New Agent Tests

1. Add agent entry to `enhanced_test_plan.yaml`
2. Specify expected tools with exact parameter names
3. Ensure agent exists in `backend/agents/` directory
4. Tools must be StructuredTool objects with coroutine attributes

## Mock Response Examples

Tools return realistic mock data:
```json
{
  "temperature": "28°C",
  "condition": "Sunny",
  "humidity": "65%",
  "advice": "Wear light, breathable clothing"
}
```

## Troubleshooting

- **"No module named 'backend.agents.xyz_agent'"**: Agent doesn't exist
- **"Tool not found: xyz"**: Tool name in test plan doesn't match actual tool name
- **"No tools called"**: Agent logic issue or LLM mocking problem

## Success Metrics
Current overall success rate: **95.5%** (21/22 tests passing)
