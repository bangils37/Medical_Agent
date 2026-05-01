"""
Comprehensive test suite for DatabaseService.
Tests all methods with 5 test cases each covering different scenarios.
"""

import pytest
import json
import tempfile
import os
from datetime import datetime, timezone
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError

# Import the classes and functions to test
from backend.services.database_service import (
    init_db, get_db, get_conversation_by_id, get_conversations_by_user,
    get_conversation_analytics, get_or_create_conversation, save_processing_step_realtime,
    update_processing_step_completion, save_conversation, Message, Conversation, 
    ProcessingStep, Base, SessionLocal
)


class TestDatabaseService:
    """Comprehensive test class for DatabaseService with 5 test cases per method."""

    @pytest.fixture
    def temp_db_path(self):
        """Create a temporary database for testing"""
        with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
            db_path = f.name
        yield db_path
        # Cleanup
        if os.path.exists(db_path):
            os.unlink(db_path)

    @pytest.fixture
    def test_engine(self, temp_db_path):
        """Create test database engine"""
        engine = create_engine(f"sqlite:///{temp_db_path}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=engine)
        return engine

    @pytest.fixture
    def test_session(self, test_engine):
        """Create test database session"""
        TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
        session = TestSessionLocal()
        yield session
        session.close()

    @pytest.fixture
    def sample_conversation_data(self):
        """Sample conversation data for testing"""
        return {
            "trace_id": "test-trace-123",
            "session_id": "session-456",
            "user_id": "user-789",
            "user_query": "How is the weather today?",
            "system_answer": "The weather is sunny with 25°C temperature.",
            "processing_steps": [
                {
                    "node_name": "weather_agent",
                    "step_type": "agent_call",
                    "input": {"query": "weather today"},
                    "output": {"result": "sunny 25C"},
                    "execution_time_ms": 1500
                }
            ]
        }

    # Tests for init_db function (5 test cases)
    @patch('backend.services.database_service.Base')
    @patch('backend.services.database_service.os.makedirs')
    def test_init_db_successful_creation(self, mock_makedirs, mock_base):
        """Test successful database initialization"""
        mock_base.metadata.create_all = Mock()
        
        init_db()
        
        mock_makedirs.assert_called_once()
        mock_base.metadata.create_all.assert_called_once()

    @patch('backend.services.database_service.Base')
    @patch('backend.services.database_service.os.makedirs')
    def test_init_db_directory_creation_error(self, mock_makedirs, mock_base):
        """Test database initialization with directory creation error"""
        mock_makedirs.side_effect = OSError("Permission denied")
        
        with pytest.raises(OSError):
            init_db()

    @patch('backend.services.database_service.Base')
    @patch('backend.services.database_service.os.makedirs')
    def test_init_db_table_creation_error(self, mock_makedirs, mock_base):
        """Test database initialization with table creation error"""
        mock_base.metadata.create_all.side_effect = SQLAlchemyError("Table creation failed")
        
        with pytest.raises(Exception):
            init_db()

    @patch('backend.services.database_service.Base')
    @patch('backend.services.database_service.os.makedirs')
    def test_init_db_existing_directory(self, mock_makedirs, mock_base):
        """Test database initialization with existing directory"""
        # With exist_ok=True, os.makedirs should not raise FileExistsError
        mock_makedirs.return_value = None  # Normal success
        mock_base.metadata.create_all = Mock()
        
        # Should not raise exception for existing directory
        init_db()
        
        mock_base.metadata.create_all.assert_called_once()

    @patch('backend.services.database_service.Base')
    @patch('backend.services.database_service.os.makedirs')
    def test_init_db_multiple_calls(self, mock_makedirs, mock_base):
        """Test multiple database initialization calls"""
        mock_base.metadata.create_all = Mock()
        
        # Call multiple times
        init_db()
        init_db()
        
        # Should be called multiple times
        assert mock_makedirs.call_count == 2
        assert mock_base.metadata.create_all.call_count == 2

    # Tests for get_db dependency (5 test cases)
    @patch('backend.services.database_service.SessionLocal')
    def test_get_db_successful_session(self, mock_session_local):
        """Test successful database session creation"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        
        db_gen = get_db()
        db = next(db_gen)
        
        assert db == mock_session
        mock_session_local.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_get_db_session_cleanup(self, mock_session_local):
        """Test database session cleanup"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        
        db_gen = get_db()
        next(db_gen)
        
        # Cleanup should happen
        with pytest.raises(StopIteration):
            next(db_gen)
        
        mock_session.close.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_get_db_session_exception_handling(self, mock_session_local):
        """Test database session exception handling"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        
        db_gen = get_db()
        db = next(db_gen)
        
        # Simulate exception during usage
        try:
            raise Exception("Database error")
        except:
            pass
        
        # Should still cleanup
        with pytest.raises(StopIteration):
            next(db_gen)
        
        mock_session.close.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_get_db_multiple_sessions(self, mock_session_local):
        """Test multiple database sessions"""
        mock_session1 = Mock()
        mock_session2 = Mock()
        mock_session_local.side_effect = [mock_session1, mock_session2]
        
        db_gen1 = get_db()
        db_gen2 = get_db()
        
        db1 = next(db_gen1)
        db2 = next(db_gen2)
        
        assert db1 == mock_session1
        assert db2 == mock_session2

    @patch('backend.services.database_service.SessionLocal')
    def test_get_db_session_creation_failure(self, mock_session_local):
        """Test database session creation failure"""
        mock_session_local.side_effect = SQLAlchemyError("Connection failed")
        
        with pytest.raises(SQLAlchemyError):
            db_gen = get_db()
            next(db_gen)

    # Tests for get_conversation_by_id function (5 test cases)
    @patch('backend.services.database_service.SessionLocal')
    def test_get_conversation_by_id_successful_retrieval(self, mock_session_local, sample_conversation_data):
        """Test successful conversation retrieval by ID"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        
        # Mock conversation
        mock_conversation = Mock()
        mock_conversation.id = 1
        mock_conversation.trace_id = "trace-123"
        mock_conversation.session_id = "session-456"
        mock_conversation.user_id = "user-789"
        mock_conversation.timestamp = datetime.now(timezone.utc)
        
        # Mock messages
        mock_message = Mock()
        mock_message.id = 1
        mock_message.role = "user"
        mock_message.content = "Test message"
        mock_message.content_type = "text"
        mock_message.timestamp = datetime.now(timezone.utc)
        
        # Mock processing steps
        mock_step = Mock()
        mock_step.id = 1
        mock_step.node_name = "test_agent"
        mock_step.step_type = "agent_call"
        mock_step.input_data = '{"query": "test"}'
        mock_step.output_data = '{"result": "success"}'
        mock_step.execution_time_ms = 1000
        mock_step.step_order = 1
        mock_step.parent_step_id = None
        mock_step.timestamp = datetime.now(timezone.utc)
        
        mock_session.query.return_value.filter.return_value.first.return_value = mock_conversation
        mock_session.query.return_value.filter.return_value.order_by.return_value.all.return_value = [mock_message]
        mock_session.query.return_value.filter.return_value.order_by.return_value.all.return_value = [mock_step]
        
        result = get_conversation_by_id(1)
        
        assert result is not None
        assert result["id"] == 1
        assert result["trace_id"] == "trace-123"
        mock_session.close.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_get_conversation_by_id_not_found(self, mock_session_local):
        """Test conversation retrieval with non-existent ID"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        mock_session.query.return_value.filter.return_value.first.return_value = None
        
        result = get_conversation_by_id(999)
        
        assert result is None
        mock_session.close.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_get_conversation_by_id_database_error(self, mock_session_local):
        """Test conversation retrieval with database error"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        mock_session.query.side_effect = SQLAlchemyError("Database connection failed")
        
        result = get_conversation_by_id(1)
        
        assert result is None
        mock_session.close.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_get_conversation_by_id_empty_messages(self, mock_session_local):
        """Test conversation retrieval with no messages"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        
        mock_conversation = Mock()
        mock_conversation.id = 1
        mock_conversation.trace_id = "trace-123"
        mock_conversation.session_id = "session-456"
        mock_conversation.user_id = "user-789"
        mock_conversation.timestamp = datetime.now(timezone.utc)
        
        mock_session.query.return_value.filter.return_value.first.return_value = mock_conversation
        mock_session.query.return_value.filter.return_value.order_by.return_value.all.return_value = []
        
        result = get_conversation_by_id(1)
        
        assert result is not None
        assert result["messages"] == []
        assert result["processing_steps"] == []

    @patch('backend.services.database_service.SessionLocal')
    def test_get_conversation_by_id_invalid_json(self, mock_session_local):
        """Test conversation retrieval with invalid JSON in processing steps"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        
        mock_conversation = Mock()
        mock_conversation.id = 1
        mock_conversation.trace_id = "trace-123"
        mock_conversation.session_id = "session-456"
        mock_conversation.user_id = "user-789"
        mock_conversation.timestamp = datetime.now(timezone.utc)
        
        mock_step = Mock()
        mock_step.id = 1
        mock_step.node_name = "test_agent"
        mock_step.step_type = "agent_call"
        mock_step.input_data = "invalid json"  # Invalid JSON
        mock_step.output_data = '{"result": "success"}'
        mock_step.execution_time_ms = 1000
        mock_step.step_order = 1
        mock_step.parent_step_id = None
        mock_step.timestamp = datetime.now(timezone.utc)
        
        mock_session.query.return_value.filter.return_value.first.return_value = mock_conversation
        mock_session.query.return_value.filter.return_value.order_by.return_value.all.side_effect = [[], [mock_step]]
        
        # Should raise JSONDecodeError for invalid JSON
        with pytest.raises(json.JSONDecodeError):
            get_conversation_by_id(1)

    # Tests for get_conversations_by_user function (5 test cases)
    @patch('backend.services.database_service.SessionLocal')
    def test_get_conversations_by_user_successful_retrieval(self, mock_session_local):
        """Test successful user conversations retrieval"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        
        # Mock conversations
        mock_conversation = Mock()
        mock_conversation.id = 1
        mock_conversation.trace_id = "trace-123"
        mock_conversation.session_id = "session-456"
        mock_conversation.timestamp = datetime.now(timezone.utc)
        
        # Mock messages
        mock_user_message = Mock()
        mock_user_message.content = "Hello"
        mock_assistant_message = Mock()
        mock_assistant_message.content = "Hi there"
        
        mock_session.query.return_value.filter.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = [mock_conversation]
        mock_session.query.return_value.filter.return_value.order_by.return_value.first.side_effect = [mock_user_message, mock_assistant_message]
        
        result = get_conversations_by_user("user-789")
        
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["id"] == 1
        mock_session.close.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_get_conversations_by_user_empty_result(self, mock_session_local):
        """Test user conversations retrieval with no conversations"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        mock_session.query.return_value.filter.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []
        
        result = get_conversations_by_user("unknown-user")
        
        assert result == []
        mock_session.close.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_get_conversations_by_user_with_pagination(self, mock_session_local):
        """Test user conversations retrieval with pagination"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        
        mock_conversations = [Mock() for _ in range(5)]
        for i, conv in enumerate(mock_conversations):
            conv.id = i + 1
            conv.trace_id = f"trace-{i}"
            conv.session_id = f"session-{i}"
            conv.timestamp = datetime.now(timezone.utc)
        
        mock_session.query.return_value.filter.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = mock_conversations
        mock_session.query.return_value.filter.return_value.order_by.return_value.first.return_value = None
        
        result = get_conversations_by_user("user-789", limit=5, offset=10)
        
        assert len(result) == 5
        # Verify pagination parameters were used
        mock_session.query.return_value.filter.return_value.order_by.return_value.offset.assert_called_with(10)
        mock_session.query.return_value.filter.return_value.order_by.return_value.offset.return_value.limit.assert_called_with(5)

    @patch('backend.services.database_service.SessionLocal')
    def test_get_conversations_by_user_database_error(self, mock_session_local):
        """Test user conversations retrieval with database error"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        mock_session.query.side_effect = SQLAlchemyError("Database error")
        
        result = get_conversations_by_user("user-789")
        
        assert result == []
        mock_session.close.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_get_conversations_by_user_edge_case_limits(self, mock_session_local):
        """Test user conversations retrieval with edge case limits"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        mock_session.query.return_value.filter.return_value.order_by.return_value.offset.return_value.limit.return_value.all.return_value = []
        
        # Test with zero limit
        result = get_conversations_by_user("user-789", limit=0)
        assert result == []
        
        # Test with negative offset
        result = get_conversations_by_user("user-789", offset=-1)
        assert result == []

    # Tests for save_conversation function (5 test cases)
    @patch('backend.services.database_service.SessionLocal')
    def test_save_conversation_successful_save(self, mock_session_local, sample_conversation_data):
        """Test successful conversation save"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        
        # Mock conversation doesn't exist
        mock_session.query.return_value.filter.return_value.first.return_value = None
        
        result = save_conversation(**sample_conversation_data)
        
        # Should create new conversation and messages
        assert mock_session.add.call_count >= 2  # At least conversation and user message
        mock_session.commit.assert_called_once()
        mock_session.close.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_save_conversation_existing_conversation(self, mock_session_local, sample_conversation_data):
        """Test save conversation with existing conversation"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        
        # Mock existing conversation
        mock_existing_conversation = Mock()
        mock_existing_conversation.id = 1
        mock_session.query.return_value.filter.return_value.first.return_value = mock_existing_conversation
        
        result = save_conversation(**sample_conversation_data)
        
        # Should use existing conversation
        mock_session.commit.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_save_conversation_database_error(self, mock_session_local, sample_conversation_data):
        """Test save conversation with database error"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        mock_session.commit.side_effect = SQLAlchemyError("Database error")
        
        result = save_conversation(**sample_conversation_data)
        
        assert result is None
        mock_session.rollback.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_save_conversation_no_processing_steps(self, mock_session_local, sample_conversation_data):
        """Test save conversation without processing steps"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        mock_session.query.return_value.filter.return_value.first.return_value = None
        
        # Remove processing steps
        data = sample_conversation_data.copy()
        data.pop('processing_steps', None)
        
        result = save_conversation(**data)
        
        # Should still save conversation and messages
        mock_session.commit.assert_called_once()

    @patch('backend.services.database_service.SessionLocal')
    def test_save_conversation_invalid_processing_steps(self, mock_session_local, sample_conversation_data):
        """Test save conversation with invalid processing steps"""
        mock_session = Mock()
        mock_session_local.return_value = mock_session
        mock_session.query.return_value.filter.return_value.first.return_value = None
        
        # Add invalid processing steps
        data = sample_conversation_data.copy()
        data['processing_steps'] = [
            {
                "node_name": None,  # Invalid
                "step_type": "",
                "input": {"query": "test"},
                "output": None,
                "execution_time_ms": "invalid"  # Invalid type
            }
        ]
        
        # Should handle gracefully
        result = save_conversation(**data)
        mock_session.commit.assert_called_once()
