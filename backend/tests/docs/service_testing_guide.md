# Service Unit Testing Guide

This comprehensive guide explains how to test the service modules in `backend/tests/unit/services/` using standard pytest commands.

## 📋 Available Service Tests

The following service tests are available with comprehensive coverage:

- **`test_audio_service.py`** - Audio processing and speech-to-text functionality
- **`test_database_service.py`** - Database operations, conversations, and data persistence  
- **`test_direction_service.py`** - Maps, directions, and location services
- **`test_entertainment_service.py`** - Entertainment content recommendations
- **`test_event_service.py`** - Event management and calendar operations
- **`test_food_recommendation_service.py`** - Food suggestions and dietary recommendations
- **`test_medical_service.py`** - Health and medical information services
- **`test_serp_service.py`** - Search engine results processing
- **`test_tavily_service.py`** - Tavily API integration for web search
- **`test_tv360_service.py`** - TV360 streaming service integration
- **`test_video_call_service.py`** - Video calling functionality

Each service test contains comprehensive test cases covering:
- ✅ **Normal operation scenarios**
- ⚠️ **Error handling and edge cases**  
- 🔄 **Async function testing**
- 🎭 **External dependency mocking**
- 📊 **Multiple test scenarios per method**

## 🚀 Basic Test Commands

### Run All Service Tests
```powershell
# Run all unit tests (includes all services)
python -m pytest backend/tests/unit/

# Run with verbose output
python -m pytest backend/tests/unit/ -v

# Run with short traceback for cleaner output
python -m pytest backend/tests/unit/ -v --tb=short
```

### Run Specific Service Tests
```powershell
# Test database service only
python -m pytest backend/tests/unit/services/test_database_service.py -v

# Test audio service only
python -m pytest backend/tests/unit/services/test_audio_service.py -v

# Test entertainment service only
python -m pytest backend/tests/unit/services/test_entertainment_service.py -v

# Test multiple specific services
python -m pytest backend/tests/unit/services/test_audio_service.py backend/tests/unit/services/test_database_service.py -v
```

### Run Specific Test Methods
```powershell
# Run specific test method in database service
python -m pytest backend/tests/unit/services/test_database_service.py::TestDatabaseService::test_init_db_successful_creation -v

# Run all tests in a specific test class
python -m pytest backend/tests/unit/services/test_audio_service.py::TestAudioService -v
```

## 📊 Coverage and HTML Test Reports

### Using PowerShell Script (Windows)
```powershell
# Run all service tests without coverage
.\backend\tests\unit\services\run_service_tests.ps1

# Run all service tests with coverage (HTML auto-opens)
.\backend\tests\unit\services\run_service_tests.ps1 -Coverage

# Run specific service without coverage
.\backend\tests\unit\services\run_service_tests.ps1 -Service database

# Run specific service with coverage (HTML auto-opens)
.\backend\tests\unit\services\run_service_tests.ps1 -Service database -Coverage

# Only generate HTML report from existing XML results
.\backend\tests\unit\services\run_service_tests.ps1 -NoRunTests
```

### Using Python Script (Cross-platform)
```powershell
# Run all service tests without coverage
python backend/tests/unit/services/run_service_tests.py

# Run all service tests with coverage (HTML auto-opens)
python backend/tests/unit/services/run_service_tests.py --coverage

# Run specific service without coverage
python backend/tests/unit/services/run_service_tests.py --service database

# Run specific service with coverage (HTML auto-opens)
python backend/tests/unit/services/run_service_tests.py --service database --coverage

# Only generate HTML report from existing XML results
python backend/tests/unit/services/run_service_tests.py --no-run-tests
```

### Using Main Test Runner (Integrated)
```powershell
# Run all service tests (from main runner)
python backend/tests/run_tests.py --services

# Run service tests with coverage
python backend/tests/run_tests.py --services --coverage

# Run specific service with coverage
python backend/tests/run_tests.py --service audio --coverage

# Run services as part of comprehensive tests
python backend/tests/run_tests.py --comprehensive
```

## 🎯 Service-Specific Test Examples

### Audio Service Testing
Test speech-to-text functionality:

```powershell
# Basic test
python -m pytest backend/tests/unit/services/test_audio_service.py -v

# With coverage and HTML report
python -m pytest backend/tests/unit/services/test_audio_service.py -v --cov=backend.services.audio_service --cov-report=html:audio_coverage --cov-report=term-missing
```

**Test Coverage:**
- ✅ Successful transcription with valid audio
- ❌ Missing or empty audio data handling
- 🔌 API gateway failure scenarios
- 🌐 Network timeout handling
- 🔤 Unicode and special character support
- 📏 Long transcription processing

### Database Service Testing
Test all CRUD operations and analytics:

```powershell
# Basic test
python -m pytest backend/tests/unit/services/test_database_service.py -v

# With coverage
python -m pytest backend/tests/unit/services/test_database_service.py -v --cov=backend.services.database_service --cov-report=html:database_coverage --cov-report=term-missing
```

**Test Coverage:**
- 📝 Conversation creation and retrieval
- 📊 Analytics and metrics calculation
- 🔄 Real-time processing step tracking
- ❌ Database connection error handling
- 🔍 User-specific conversation queries

### Entertainment Service Testing
Test recommendation algorithms:

```powershell
# Basic test
python -m pytest backend/tests/unit/services/test_entertainment_service.py -v

# With coverage
python -m pytest backend/tests/unit/services/test_entertainment_service.py -v --cov=backend.services.entertainment_service --cov-report=html:entertainment_coverage --cov-report=term-missing
```

**Test Coverage:**
- 🎬 Movie and TV show recommendations
- 🎵 Music suggestion algorithms
- 📚 Book and reading recommendations
- 🎮 Gaming content suggestions
- 😊 Mood-based content filtering

## 🔧 Advanced Usage

### Running Tests with Different Options

```powershell
# Run with maximum verbosity and long traceback
python -m pytest backend/tests/unit/services/test_database_service.py -vv --tb=long

# Run with coverage threshold (fail if below 80%)
python -m pytest backend/tests/unit/services/ -v --cov=backend.services --cov-fail-under=80

# Run tests in parallel (requires pytest-xdist)
python -m pytest backend/tests/unit/services/ -v -n auto --cov=backend.services

# Run only failed tests from last run
python -m pytest backend/tests/unit/services/ -v --lf

# Run with custom markers (if defined in tests)
python -m pytest backend/tests/unit/services/ -v -m "not slow"
```

### Pattern Matching
```powershell
# Run all tests with "database" in the name
python -m pytest backend/tests/unit/services/ -v -k database

# Run tests that match multiple patterns
python -m pytest backend/tests/unit/services/ -v -k "audio or database"

# Run tests that don't match a pattern
python -m pytest backend/tests/unit/services/ -v -k "not entertainment"
```

## 📁 Test File Structure Analysis

Each service test file follows a consistent structure:

```python
# Example: test_audio_service.py
"""
Comprehensive test suite for AudioService.
Tests all methods with 5 test cases each covering different scenarios.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from backend.services.audio_service import process_audio

class TestAudioService:
    """Comprehensive test class for AudioService."""

    @pytest.fixture
    def sample_data(self):
        """Create test fixtures"""
        return {"test": "data"}

    @pytest.mark.asyncio
    async def test_method_success(self):
        """Test successful operation"""
        # Test implementation
        
    @pytest.mark.asyncio  
    async def test_method_failure(self):
        """Test error handling"""
        # Error scenario testing
```

## 🎭 Mocking Strategy

Our service tests use comprehensive mocking for external dependencies:

### Common Mock Patterns:
```python
# API Gateway mocking
@patch('backend.services.audio_service.get_api_gateway')
async def test_with_api_gateway(self, mock_get_gateway):
    mock_gateway = AsyncMock()
    mock_gateway.call_api.return_value = {"result": "success"}
    mock_get_gateway.return_value = mock_gateway

# Database mocking  
@patch('backend.services.database_service.SessionLocal')
def test_database_operation(self, mock_session):
    mock_db = Mock()
    mock_session.return_value = mock_db

# External API mocking
@patch('requests.get')
def test_external_api(self, mock_get):
    mock_response = Mock()
    mock_response.json.return_value = {"data": "test"}
    mock_get.return_value = mock_response
```

## 🐛 Debugging Failed Tests

### Verbose Output
```powershell
# Run with maximum verbosity
python -m pytest backend/tests/unit/services/test_audio_service.py -vv --tb=long

# Run specific test method
python -m pytest backend/tests/unit/services/test_audio_service.py::TestAudioService::test_process_audio_successful_transcription -vv
```

### Print Statements in Tests
```python
def test_debug_example(self):
    print(f"Debug info: {test_data}")  # Will be visible with -s flag
    result = service_method()
    print(f"Result: {result}")
```

```powershell
# Run with print statements visible
python -m pytest backend/tests/unit/services/test_audio_service.py -s -vv
```

## 📈 Coverage Analysis

### Understanding Coverage and Test Reports
The test framework now produces two types of reports:

1. **Coverage Reports**:
   - **Line-by-line coverage** - Which lines were executed
   - **Branch coverage** - Which code paths were taken  
   - **Missing coverage** - Lines that need more testing
   - **Coverage percentage** - Overall test coverage metrics

2. **Service Test HTML Reports**:
   - **Service-specific test results** - Detailed test information for each service
   - **Test method execution times** - Performance metrics for each test
   - **Failure details** - Comprehensive error information for failed tests
   - **Interactive filtering** - Easily filter tests by status or service
   - **Responsive design** - Mobile and desktop friendly reports

### Improving Coverage
1. **Identify missing lines** in HTML coverage report (highlighted in red)
2. **Add test cases** for uncovered code paths
3. **Test error conditions** and edge cases
4. **Mock external dependencies** properly
5. **Test async operations** with appropriate decorators

## 🔄 Continuous Integration

### CI-Friendly Commands
```powershell
# Generate XML coverage for CI systems
python -m pytest backend/tests/unit/services/ --cov=backend.services --cov-report=xml:coverage.xml --junitxml=test-results.xml

# Run with coverage threshold for CI
python run_service_tests.py --coverage-threshold 80 --no-open
```

## 🛠️ Writing New Service Tests

### 1. Create Test File
```powershell
# Create new service test file
touch backend/tests/unit/services/test_new_service.py
```

### 2. Follow Template Structure
```python
"""
Comprehensive test suite for NewService.
"""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from backend.services.new_service import NewService

class TestNewService:
    """Test class for NewService."""
    
    @pytest.fixture
    def service_instance(self):
        """Create service instance for testing."""
        return NewService()
    
    @pytest.fixture
    def sample_data(self):
        """Sample test data."""
        return {"key": "value"}
    
    def test_initialization(self, service_instance):
        """Test service initialization."""
        assert service_instance is not None
    
    @patch('backend.services.new_service.external_dependency')
    def test_method_with_mock(self, mock_external, service_instance):
        """Test method with external dependency."""
        mock_external.return_value = "mocked_result"
        result = service_instance.some_method()
        assert result == "expected_output"
        mock_external.assert_called_once()
```

### 3. Run Your New Tests
```powershell
python run_service_tests.py --service new
```

## 🎯 Best Practices

### Test Organization
- ✅ **One test class per service**
- ✅ **Descriptive test method names**
- ✅ **Group related tests together**
- ✅ **Use fixtures for common setup**

### Mocking Guidelines
- 🎭 **Mock external dependencies** (APIs, databases, files)
- 🎭 **Keep mocks simple and focused**
- 🎭 **Verify mock interactions** with assertions
- 🎭 **Use AsyncMock for async functions**

### Test Coverage
- 📊 **Aim for 80%+ coverage**
- 📊 **Test happy path and error cases**
- 📊 **Cover edge cases and boundary conditions**
- 📊 **Test all public methods**

### Error Handling
- ⚠️ **Test exception scenarios**
- ⚠️ **Verify error messages**
- ⚠️ **Test recovery mechanisms**
- ⚠️ **Handle network timeouts**

## 🚨 Troubleshooting

### Common Issues

#### 1. Import Errors
```
ModuleNotFoundError: No module named 'backend.services'
```
**Solution**: Ensure you're running from project root:
```powershell
cd "d:\fpt47\Documents\Chuyện học\Đi làm\Jini_AI_Agent_Backend"
python backend/tests/unit/services/run_service_tests.py
```

#### 2. Mock Not Working
```
AttributeError: Mock object has no attribute 'method_name'
```
**Solution**: Configure mock properly:
```python
mock_object.method_name.return_value = "expected_value"
```

#### 3. Async Test Issues
```
RuntimeWarning: coroutine was never awaited
```
**Solution**: Use `@pytest.mark.asyncio` decorator:
```python
@pytest.mark.asyncio
async def test_async_method(self):
    result = await async_service_method()
    assert result is not None
```

#### 4. Coverage Not Generated
**Solution**: Ensure pytest-cov is installed:
```powershell
pip install pytest-cov
```

#### 5. HTML Report Not Opening
**Solution**: Use manual open command:
```powershell
# Windows
start unit_test_coverage/index.html

# Or use --no-open flag
python run_service_tests.py --no-open
```

## 📚 Additional Resources

- **pytest Documentation**: https://docs.pytest.org/
- **unittest.mock Guide**: https://docs.python.org/3/library/unittest.mock.html
- **pytest-cov Plugin**: https://pytest-cov.readthedocs.io/
- **AsyncIO Testing**: https://docs.python.org/3/library/asyncio-dev.html#testing

## 💡 Unit Test Coverage (Additional Feature)

As an additional feature, you can also run basic unit tests with coverage:

```powershell
# Run all unit tests with coverage
python -m pytest backend/tests/unit/ -v --cov=backend --cov-report=html:full_unit_coverage

# Run with coverage threshold
python -m pytest backend/tests/unit/ -v --cov=backend --cov-fail-under=80
```

---

## 📋 Quick Reference Summary

### Essential Commands:

**Basic pytest commands:**
```powershell
# Run all service tests
python -m pytest backend/tests/unit/services/ -v --tb=short

# Run specific service test
python -m pytest backend/tests/unit/services/test_database_service.py -v
```

**Using dedicated scripts:**
```powershell
# PowerShell script (Windows)
.\backend\tests\unit\services\run_service_tests.ps1 -Service database -Coverage

# Python script (Cross-platform)
python backend/tests/unit/services/run_service_tests.py --service database --coverage

# Generate HTML report without running tests (from existing XML)
.\backend\tests\unit\services\run_service_tests.ps1 -NoRunTests
python backend/tests/unit/services/run_service_tests.py --no-run-tests
```

**Using main test runner (Integrated):**
```powershell
# Run service tests through main runner
python backend/tests/run_tests.py --services --coverage

# Run specific service
python backend/tests/run_tests.py --service audio --coverage

# Run as part of comprehensive suite
python backend/tests/run_tests.py --all
```

### Available Services:
`audio`, `database`, `direction`, `entertainment`, `event`, `food_recommendation`, `medical`, `serp`, `tavily`, `tv360`, `video_call`

### Key Features of Service Tests:
- ✅ **Comprehensive Coverage**: Multiple test scenarios per method
- 🎭 **Proper Mocking**: External dependencies are mocked
- 🔄 **Async Support**: Full async/await testing capabilities  
- ⚠️ **Error Handling**: Exception scenarios thoroughly tested
- 📊 **Coverage Reporting**: HTML reports with detailed analysis
- 📈 **Service HTML Reports**: Interactive service-specific test reports

**🎯 Remember**: 
- Use PowerShell script `run_service_tests.ps1` for Windows with optional coverage
- Use Python script `run_service_tests.py` for cross-platform compatibility  
- Use main runner `run_tests.py --services` for integration with other test types
- Coverage is now optional - add `-Coverage` or `--coverage` flag when needed
- HTML reports are automatically generated for service tests

## 🔍 Service HTML Report Generator

The Jini AI Agent Backend test framework now includes a specialized HTML report generator for service tests. This custom report generator:

1. **Parses pytest XML output** to extract detailed test results
2. **Formats results** in a service-specific way 
3. **Generates interactive HTML reports** for better analysis

### Features

- **Service-specific formatting**: Properly identifies and categorizes tests by service
- **Detailed test information**: Displays method names, execution times, and descriptions
- **Interactive filtering**: Easily filter by test status (pass/fail) or search test names
- **Responsive design**: Works on desktop and mobile devices
- **Error highlighting**: Clear display of failure details and error messages
- **Visual indicators**: Color-coded status indicators and summary statistics
- **Execution timestamp**: Shows when tests were executed for better tracking

### Usage

The ServiceHTMLReportGenerator is automatically used by the service test runner scripts. The HTML reports are generated in the `backend/tests/reports/` directory:

- `service_test_results_all.html` - Report for all services
- `service_test_results_<service>.html` - Service-specific reports (e.g., `service_test_results_audio.html`)

### Customization

The report generator is implemented in `backend/tests/utils/service_html_report_generator.py` and can be customized if needed. The HTML template includes:

- Bootstrap 5 for responsive layout
- DataTables for interactive filtering and sorting
- Custom styling for readable test results
- Toggle buttons for error details
- Summary statistics and execution metadata

### Report Structure

The HTML report includes:

1. **Header** with service name and execution timestamp
2. **Summary Statistics** showing pass/fail counts and percentages
3. **Interactive Table** with all test results including:
   - Test name
   - Test description
   - Execution time
   - Status (pass/fail)
   - Error details (expandable for failures)
4. **Filter and Search** capabilities to quickly find specific tests
