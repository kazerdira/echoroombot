"""Pytest configuration and fixtures for testing."""
import os
import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from faker import Faker

from src.database.models import Base, User, Topic, Counter, Debate, Side, SubmissionStatus
from src.database.connection import Database


fake = Faker()


@pytest.fixture(scope="session")
def test_database_url():
    """Get test database URL."""
    return "sqlite:///:memory:"


@pytest.fixture(scope="session")
def engine(test_database_url):
    """Create test database engine."""
    engine = create_engine(
        test_database_url,
        connect_args={"check_same_thread": False},
        echo=False
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(scope="function")
def session(engine):
    """Create a new database session for each test."""
    connection = engine.connect()
    transaction = connection.begin()
    SessionLocal = sessionmaker(bind=connection)
    session = SessionLocal()
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def mock_db_connection(session, monkeypatch):
    """Mock the database connection to use test session."""
    from contextlib import contextmanager
    
    class MockDB:
        def __init__(self):
            self._session = session
            self._initialized = True
        
        def get_session(self):
            return self._session
        
        @contextmanager
        def session_scope(self):
            try:
                yield self._session
                self._session.commit()
            except Exception:
                self._session.rollback()
                raise
    
    mock_db = MockDB()
    # Patch the db object in all modules that import it
    monkeypatch.setattr("src.database.connection.db", mock_db)
    monkeypatch.setattr("src.bot.handlers.db", mock_db)
    monkeypatch.setattr("src.bot.additional_handlers.db", mock_db)
    monkeypatch.setattr("src.bot.callbacks.db", mock_db)
    return mock_db


@pytest.fixture
def sample_user(session) -> User:
    """Create a sample user for testing."""
    user = User(
        telegram_id=123456789,
        username="testuser",
        first_name="Test",
        last_name="User",
        balance_points=100,
        debates_participated=5,
        submissions_made=3,
        is_premium=False,
        is_admin=False,
        is_banned=False,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture
def premium_user(session) -> User:
    """Create a premium user for testing."""
    user = User(
        telegram_id=987654321,
        username="premiumuser",
        first_name="Premium",
        last_name="User",
        balance_points=500,
        debates_participated=20,
        submissions_made=15,
        is_premium=True,
        premium_until=datetime.utcnow() + timedelta(days=30),
        is_admin=False,
        is_banned=False,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture
def admin_user(session) -> User:
    """Create an admin user for testing."""
    user = User(
        telegram_id=111222333,
        username="adminuser",
        first_name="Admin",
        last_name="User",
        balance_points=1000,
        debates_participated=50,
        submissions_made=40,
        is_premium=True,
        premium_until=datetime.utcnow() + timedelta(days=365),
        is_admin=True,
        is_banned=False,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture
def banned_user(session) -> User:
    """Create a banned user for testing."""
    user = User(
        telegram_id=444555666,
        username="banneduser",
        first_name="Banned",
        last_name="User",
        balance_points=0,
        is_banned=True,
        ban_reason="Spam and abuse",
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@pytest.fixture
def sample_topic(session) -> Topic:
    """Create a sample topic for testing."""
    topic = Topic(
        name="Climate Change",
        slug="climate-change",
        description="Global climate change and its impacts",
        pro_count=5,
        anti_count=5,
        neutral_count=0,
        debate_count=10,
        is_active=True,
    )
    session.add(topic)
    session.commit()
    session.refresh(topic)
    return topic


@pytest.fixture
def sample_topics(session) -> list[Topic]:
    """Create multiple sample topics for testing."""
    topics = [
        Topic(
            name="Artificial Intelligence",
            slug="artificial-intelligence",
            description="AI development and ethics",
            pro_count=3,
            anti_count=3,
            debate_count=5,
            is_active=True,
        ),
        Topic(
            name="Universal Basic Income",
            slug="universal-basic-income",
            description="UBI as economic policy",
            pro_count=4,
            anti_count=4,
            debate_count=8,
            is_active=True,
        ),
        Topic(
            name="Vaccines",
            slug="vaccines",
            description="Vaccination programs and public health",
            pro_count=6,
            anti_count=2,
            debate_count=15,
            is_active=True,
        ),
    ]
    session.add_all(topics)
    session.commit()
    for topic in topics:
        session.refresh(topic)
    return topics


@pytest.fixture
def sample_counters(session, sample_topic, sample_user) -> list[Counter]:
    """Create sample counter-arguments for testing."""
    counters = [
        Counter(
            topic_id=sample_topic.id,
            side=Side.PRO,
            snippet="Global temperatures have risen 1.1°C since pre-industrial times according to NASA.",
            source_url="https://climate.nasa.gov",
            upvotes=10,
            downvotes=2,
            quality_score=0.8,
            usage_count=5,
            status=SubmissionStatus.APPROVED,
            submitted_by=sample_user.id,
        ),
        Counter(
            topic_id=sample_topic.id,
            side=Side.ANTI,
            snippet="Climate has always changed naturally throughout Earth's history.",
            source_url=None,
            upvotes=5,
            downvotes=8,
            quality_score=0.4,
            usage_count=3,
            status=SubmissionStatus.APPROVED,
            submitted_by=sample_user.id,
        ),
        Counter(
            topic_id=sample_topic.id,
            side=Side.PRO,
            snippet="97% of climate scientists agree that human activities are causing global warming.",
            source_url="https://climate.nasa.gov/scientific-consensus",
            upvotes=15,
            downvotes=1,
            quality_score=0.9,
            usage_count=8,
            status=SubmissionStatus.APPROVED,
            submitted_by=sample_user.id,
        ),
    ]
    session.add_all(counters)
    session.commit()
    for counter in counters:
        session.refresh(counter)
    return counters


@pytest.fixture
def sample_debate(session, sample_user, sample_topic, sample_counters) -> Debate:
    """Create a sample debate for testing."""
    import json
    
    debate = Debate(
        user_id=sample_user.id,
        topic_id=sample_topic.id,
        counters_shown=json.dumps([c.id for c in sample_counters]),
        responses=json.dumps([]),
        engagement_score=0.0,
        completed_at=None,
    )
    session.add(debate)
    session.commit()
    session.refresh(debate)
    return debate


@pytest.fixture
def mock_telegram_update():
    """Create a mock Telegram Update object."""
    from unittest.mock import MagicMock
    from telegram import Update, User as TgUser, Message, Chat
    
    update = MagicMock(spec=Update)
    update.effective_user = MagicMock(spec=TgUser)
    update.effective_user.id = 123456789
    update.effective_user.username = "testuser"
    update.effective_user.first_name = "Test"
    update.effective_user.last_name = "User"
    update.effective_message = MagicMock(spec=Message)
    update.effective_chat = MagicMock(spec=Chat)
    update.effective_chat.id = 123456789
    
    return update


@pytest.fixture
def mock_telegram_context():
    """Create a mock Telegram Context object."""
    from unittest.mock import MagicMock
    from telegram.ext import ContextTypes
    
    context = MagicMock(spec=ContextTypes.DEFAULT_TYPE)
    context.user_data = {}
    context.bot_data = {}
    context.chat_data = {}
    
    return context


@pytest.fixture
def mock_settings(monkeypatch):
    """Mock application settings."""
    from src.config import Settings
    
    test_settings = Settings(
        telegram_bot_token="test_token",
        database_url="sqlite:///:memory:",
        redis_url="redis://localhost:6379/15",
        secret_key="test_secret_key",
        environment="testing",
        debug=True,
        log_level="DEBUG",
        rate_limit_debates_per_day=10,
        rate_limit_submissions_per_day=5,
        premium_price_usd=2.99,
        premium_subscription_days=30,
        admin_user_ids="",
    )
    
    monkeypatch.setattr("src.config.settings", test_settings)
    return test_settings


# Async testing support
@pytest.fixture
def event_loop():
    """Create an event loop for async tests."""
    import asyncio
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()
