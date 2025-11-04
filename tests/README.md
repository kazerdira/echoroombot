# Testing Guide

## Overview

This directory contains comprehensive unit and integration tests for the Echo Chamber Buster bot.

## Test Structure

```
tests/
├── __init__.py
├── conftest.py              # Test fixtures and configuration
├── test_models.py           # Database models tests
├── test_repositories.py     # Repository layer tests
├── test_services.py         # Service layer tests
└── test_handlers.py         # Bot handlers tests
```

## Running Tests

### Install Test Dependencies

```bash
pip install -r requirements-test.txt
```

### Run All Tests

```bash
pytest
```

### Run with Coverage

```bash
pytest --cov=src --cov-report=html
```

### Run Specific Test Files

```bash
pytest tests/test_models.py
pytest tests/test_services.py
```

### Run Specific Test Classes

```bash
pytest tests/test_models.py::TestUserModel
pytest tests/test_services.py::TestDebateService
```

### Run Specific Test Functions

```bash
pytest tests/test_models.py::TestUserModel::test_create_user
```

### Run by Markers

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Run only database tests
pytest -m database

# Skip slow tests
pytest -m "not slow"
```

### Run with Verbose Output

```bash
pytest -v
```

### Run and Stop on First Failure

```bash
pytest -x
```

### Run Failed Tests Only

```bash
pytest --lf
```

## Test Coverage

Current test coverage includes:

### Models (test_models.py)
- ✅ User model creation and validation
- ✅ User premium status checks
- ✅ Topic model and uniqueness constraints
- ✅ Counter-argument model with all sides (pro/anti/neutral)
- ✅ Counter status workflow (pending → approved/rejected)
- ✅ Debate model and completion
- ✅ Vote model and unique constraints
- ✅ Model relationships and foreign keys

### Repositories (test_repositories.py)
- ✅ UserRepository: CRUD operations, points, banning
- ✅ TopicRepository: Topic creation, search, popularity
- ✅ CounterRepository: Counter management, approval, quality scores
- ✅ DebateRepository: Debate lifecycle, responses, completion
- ✅ RateLimitRepository: Rate limiting logic
- ✅ DailyChallengeRepository: Daily challenges

### Services (test_services.py)
- ✅ UserService: Registration, login, points, rate limits
- ✅ DebateService: Starting debates, responses, completion
- ✅ Rate limit enforcement
- ✅ Premium user bypass
- ✅ Points calculation and rewards
- ✅ Full debate workflow integration

### Handlers (test_handlers.py)
- ✅ BotHandlers: /start, /help, /debate commands
- ✅ AdditionalHandlers: /profile, /leaderboard, /topics, /submit, /premium
- ✅ CallbackHandlers: Inline button callbacks
- ✅ Error handling
- ✅ User journey integration tests

## Test Fixtures

### Database Fixtures
- `session` - SQLAlchemy session for each test
- `engine` - Test database engine
- `test_database_url` - In-memory SQLite database

### User Fixtures
- `sample_user` - Regular free user
- `premium_user` - User with active premium
- `admin_user` - Administrator user
- `banned_user` - Banned user

### Content Fixtures
- `sample_topic` - Single topic for testing
- `sample_topics` - Multiple topics
- `sample_counters` - Counter-arguments for topic
- `sample_debate` - Active debate session

### Mock Fixtures
- `mock_telegram_update` - Mock Telegram Update object
- `mock_telegram_context` - Mock Telegram Context object
- `mock_db_connection` - Mock database connection
- `mock_settings` - Mock application settings

## Writing New Tests

### Example Test Structure

```python
class TestMyFeature:
    """Tests for my feature."""
    
    def test_basic_functionality(self, session, sample_user):
        """Test basic functionality."""
        # Arrange
        service = MyService(session)
        
        # Act
        result = service.do_something(sample_user)
        
        # Assert
        assert result is not None
        assert result.user_id == sample_user.id
    
    def test_error_handling(self, session):
        """Test error handling."""
        service = MyService(session)
        
        with pytest.raises(ValueError):
            service.do_invalid_thing()
    
    @pytest.mark.asyncio
    async def test_async_function(self, mock_telegram_update):
        """Test async function."""
        await my_async_function(mock_telegram_update)
        
        assert mock_telegram_update.message.reply_text.called
```

### Test Best Practices

1. **Use descriptive test names** - Test names should describe what they test
2. **Follow AAA pattern** - Arrange, Act, Assert
3. **One assertion per test** - Keep tests focused
4. **Use fixtures** - Don't repeat setup code
5. **Test edge cases** - Not just happy path
6. **Mock external dependencies** - Database, APIs, etc.
7. **Keep tests independent** - Tests should not depend on each other

## Continuous Integration

Tests are run automatically on:
- Every commit
- Pull requests
- Before deployment

## Troubleshooting

### Import Errors

Make sure you're running tests from the project root:

```bash
cd /path/to/echochamber
pytest
```

### Database Errors

Tests use an in-memory SQLite database. If you get database errors, check:
- SQLAlchemy models are properly imported
- Fixtures are correctly set up
- Session scope is appropriate

### Async Errors

For async tests, make sure:
- Test is marked with `@pytest.mark.asyncio`
- Using `AsyncMock` for async methods
- Awaiting all async calls

## Test Metrics

Target metrics:
- **Coverage**: >80%
- **Test Speed**: <30 seconds for full suite
- **Test Reliability**: 100% pass rate

## Contributing

When adding new features:
1. Write tests first (TDD)
2. Ensure tests pass locally
3. Maintain or improve coverage
4. Update this README if needed
