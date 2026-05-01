# Jini AI Agent Backend Testing Framework

This directory contains a comprehensive, professionally organized testing framework for the Jini AI Agent Backend.

## 📁 Directory Structure

```
backend/tests/
├── run_tests.py                    # 🚀 Unified entry point for all tests
├── run_comprehensive_tests.py      # 📊 Comprehensive test orchestrator 
├── mock/                          # 🎭 Mock Testing Framework
│   └── run_mock_tests.py          # Main mock test runner
├── integration/                   # 🔗 Integration Testing
│   └── run_integration_tests.py   # API integration test runner
├── unit/                         # 🧪 Unit Tests (pytest compatible)
│   └── services/                 # Service unit tests
│       ├── run_service_tests.ps1 # 🎯 PowerShell script with optional coverage
│       ├── run_service_tests.py  # 🐍 Python script for cross-platform
│       ├── test_audio_service.py
│       ├── test_database_service.py
│       ├── test_entertainment_service.py
│       └── ... (all service tests)
├── configs/                      # ⚙️ Test Configurations
│   └── agent_test_plan.yaml      # Agent test scenarios and cases
├── reports/                      # 📈 Test Reports & Coverage
├── utils/                        # 🛠️ Test Utilities & Scripts
│   ├── run_mock_tests.ps1        # PowerShell automation for mock tests
│   └── run_comprehensive_tests.ps1 # PowerShell automation for comprehensive tests
└── docs/                         # 📚 Testing Documentation
    ├── README.md                 # This file
    ├── service_testing_guide.md  # 🎯 Comprehensive service testing guide
    ├── mock_testing_guide.md     # Mock testing documentation
    └── testing_framework_guide.md # General testing framework guide
```

## 🚀 Quick Start

### Using the Unified Entry Point (Recommended)

```bash
# Show all available options
python backend/tests/run_tests.py --help

# Run mock tests only
python backend/tests/run_tests.py --mock

# Run integration tests only
python backend/tests/run_tests.py --integration

# Run service unit tests only
python backend/tests/run_tests.py --services

# Run comprehensive test suite
python backend/tests/run_tests.py --comprehensive

# Run all tests (mock, integration, services, comprehensive)
python backend/tests/run_tests.py --all
```

### Direct Test Execution

```bash
# Mock tests (100% success rate, 70 test cases)
python backend/tests/mock/run_mock_tests.py

# Integration tests (requires running server)
python backend/tests/integration/run_integration_tests.py

# Comprehensive tests with coverage
python backend/tests/run_comprehensive_tests.py
```

## 🧪 Service Unit Testing

**Location**: `backend/tests/unit/services/`
**Purpose**: Comprehensive testing of individual service modules
**Integration**: Fully integrated with main test runners

### Features:
- **📊 Multiple Runners**: PowerShell script, Python script, and main runner integration
- **🎯 Optional Coverage**: Coverage reporting is optional (add `--coverage` flag)
- **🎭 Comprehensive Mocking**: Proper mocking of external dependencies
- **🔄 Async Testing**: Full support for async service methods
- **⚡ Clean Integration**: Seamlessly works with other test types
- **📈 HTML Test Reports**: Custom service-specific HTML test reports

### Available Service Tests:
- Audio Service (`test_audio_service.py`) - Speech-to-text functionality
- Database Service (`test_database_service.py`) - Database operations and analytics
- Direction Service (`test_direction_service.py`) - Maps and location services
- Entertainment Service (`test_entertainment_service.py`) - Content recommendations
- Event Service (`test_event_service.py`) - Calendar and event management
- Food Recommendation Service (`test_food_recommendation_service.py`) - Dietary suggestions
- Medical Service (`test_medical_service.py`) - Health information services
- SERP Service (`test_serp_service.py`) - Search engine processing
- Tavily Service (`test_tavily_service.py`) - Web search integration
- TV360 Service (`test_tv360_service.py`) - Streaming service integration
- Video Call Service (`test_video_call_service.py`) - Video communication

### Quick Commands:

**Using Main Test Runner (Recommended):**
```powershell
# Run all service tests
python backend/tests/run_tests.py --services

# Run service tests with coverage
python backend/tests/run_tests.py --services --coverage

# Run specific service with coverage
python backend/tests/run_tests.py --service audio --coverage
```

**Using Dedicated Scripts:**
```powershell
# PowerShell (Windows) - without coverage
.\backend\tests\unit\services\run_service_tests.ps1

# PowerShell (Windows) - with coverage
.\backend\tests\unit\services\run_service_tests.ps1 -Coverage

# PowerShell (Windows) - only generate HTML report
.\backend\tests\unit\services\run_service_tests.ps1 -NoRunTests

# Python (Cross-platform) - with coverage
python backend/tests/unit/services/run_service_tests.py --coverage

# Python (Cross-platform) - only generate HTML report
python backend/tests/unit/services/run_service_tests.py --no-run-tests
```

**Basic pytest Commands:**
```powershell
# Run all service tests
python -m pytest backend/tests/unit/services/ -v --tb=short

# Run specific service test
python -m pytest backend/tests/unit/services/test_database_service.py -v
```

**📋 Detailed Guide**: See `docs/service_testing_guide.md` for comprehensive instructions.

## 🎭 Mock Testing Framework

**Location**: `backend/tests/mock/run_mock_tests.py`
**Purpose**: Test all agents without external dependencies
**Status**: ✅ **100% Success Rate** (70/70 test cases)

### Features:
- **AgentToolMocker**: Advanced mocking system for agent tools
- **MockLLMService**: Simulated LLM responses 
- **14 Agent Coverage**: Tests all backend agents comprehensively
- **YAML Configuration**: Flexible test scenarios via `agent_test_plan.yaml`
- **HTML Reports**: Professional test result visualization

### Test Coverage:
- Greeting Agent (5 scenarios)
- Weather Agent (5 scenarios) 
- Food Recommendation Agent (5 scenarios)
- Entertainment Agent (5 scenarios)
- Medical Agent (5 scenarios)
- Maps Agent (5 scenarios)
- Video Call Agent (5 scenarios)
- TV Control Agent (5 scenarios)
- System Control Agent (5 scenarios)
- Medical Agent (5 scenarios)
- Event Manager Agent (5 scenarios)
- Searcher Agent (5 scenarios)
- Emotional Support Agent (5 scenarios)
- Orchestrator Agent (5 scenarios)

## 🔗 Integration Testing

**Location**: `backend/tests/integration/run_integration_tests.py`
**Purpose**: Test live API endpoints against running server
**Requirements**: Backend server must be running on `http://localhost:8000`

### Features:
- **Live API Testing**: Real HTTP requests to `/chat` endpoint
- **Concurrent Execution**: Controlled concurrent test execution
- **Session Management**: Proper session handling and cleanup
- **Response Validation**: Comprehensive response format validation
- **HTML Reporting**: Detailed test result visualization

## 📊 Comprehensive Testing

**Location**: `backend/tests/run_comprehensive_tests.py`
**Purpose**: Orchestrate all test types with unified reporting

### Features:
- **pytest Integration**: Runs unit tests with pytest
- **Coverage Reporting**: HTML coverage reports
- **Multi-Test Coordination**: Runs mock, integration, and unit tests
- **Professional Logging**: Detailed execution logs
- **Unified Reporting**: Single comprehensive test report

## ⚙️ Configuration

### Agent Test Plan (`configs/agent_test_plan.yaml`)
Defines test scenarios for each agent:
```yaml
agents:
  greeting_agent:
    scenarios:
      - input: "Hello"
        expected_action: "greeting"
        description: "Basic greeting test"
```

## 📈 Reports

All test reports are generated in `backend/tests/reports/`:
- `mock_test_results.json` - Mock test results data
- `JINI_MOCK_TEST_RESULTS.html` - Mock test HTML report
- `integration_test_results.json` - Integration test results
- `JINI_INTEGRATION_TEST_RESULTS.html` - Integration test HTML report
- `service_test_results_all.html` - Service test HTML report (all services)
- `service_test_results_<service>.html` - Service-specific test reports
- Coverage reports in `htmlcov/` subdirectory

## 🛠️ PowerShell Automation

Located in `backend/tests/utils/`:
- `run_mock_tests.ps1` - Windows automation for mock testing
- `run_comprehensive_tests.ps1` - Windows automation for comprehensive testing

## 🧪 Adding New Tests

### Mock Tests
1. Add scenarios to `configs/agent_test_plan.yaml`
2. Extend the AgentToolMocker if needed
3. Run tests to validate

### Integration Tests  
1. Add test cases to `integration/run_integration_tests.py`
2. Define expected API responses
3. Test against running server

### Unit Tests
1. Add pytest-compatible tests to `unit/services/` directory
2. Use the service test runner: `python run_service_tests.py --service <service_name>`
3. Follow the service testing guide (`docs/service_testing_guide.md`)
4. Tests will automatically generate HTML coverage reports

## 📚 Documentation

Detailed guides for different testing aspects:

- **`service_testing_guide.md`** 🎯: Comprehensive guide for service unit testing
  - Dedicated test runner with HTML auto-open
  - Commands for all services and specific service testing
  - Coverage analysis and debugging techniques
  - Best practices for writing service tests

- **`mock_testing_guide.md`**: Advanced mock testing techniques
- **`testing_framework_guide.md`**: General testing framework information

## 🏃‍♂️ Development Workflow

1. **Development**: Write code and tests
2. **Service Testing**: `python backend/tests/run_tests.py --services`
3. **Mock Testing**: `python backend/tests/run_tests.py --mock`
4. **Integration Testing**: Start server, then `python backend/tests/run_tests.py --integration`
5. **Full Suite**: `python backend/tests/run_tests.py --all`
6. **CI/CD**: Use unified entry point in automated pipelines

## 📋 Test Results Summary

### Current Status:
- **Mock Tests**: ✅ 100% Success Rate (70/70 cases)
- **Integration Tests**: 🔄 Requires running server
- **Unit Tests**: 📋 Ready for pytest integration
- **Coverage**: 📊 HTML reports generated

### Performance:
- Mock tests complete in ~30 seconds
- Comprehensive testing with full coverage reporting
- Professional HTML reports for all test types

## 🤝 Contributing

When adding new tests:
1. Follow the established directory structure
2. Use the unified entry point for execution
3. Update configuration files as needed
4. Ensure tests are self-contained and reliable
5. Add documentation for new test types

## 🎯 Best Practices

- **Use Mock Tests** for rapid development feedback
- **Use Integration Tests** for API contract validation  
- **Use Comprehensive Tests** for full system validation
- **Check Reports** in `backend/tests/reports/` after test runs
- **Run Tests Frequently** during development
- **Use PowerShell Scripts** for Windows automation needs

---

*Professional testing framework supporting reliable, comprehensive validation of the Jini AI Agent Backend.*
