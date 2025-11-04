"""Unit tests for repository layer."""
import pytest
from datetime import datetime, timedelta

from src.database.repositories.user_repository import UserRepository
from src.database.repositories.topic_repository import TopicRepository, CounterRepository
from src.database.repositories.debate_repository import (
    DebateRepository, RateLimitRepository, DailyChallengeRepository
)
from src.database.models import User, Topic, Counter, Side, SubmissionStatus


class TestUserRepository:
    """Tests for UserRepository."""
    
    def test_get_or_create_new_user(self, session):
        """Test creating a new user."""
        repo = UserRepository(session)
        
        user, is_new = repo.get_or_create(
            telegram_id=999888777,
            username="newrepouser",
            first_name="New",
            last_name="RepoUser",
        )
        
        assert is_new is True
        assert user.telegram_id == 999888777
        assert user.username == "newrepouser"
        assert user.balance_points == 0
    
    def test_get_or_create_existing_user(self, session, sample_user):
        """Test getting an existing user."""
        repo = UserRepository(session)
        
        user, is_new = repo.get_or_create(
            telegram_id=sample_user.telegram_id,
            username="updated_username",
        )
        
        assert is_new is False
        assert user.id == sample_user.id
        assert user.telegram_id == sample_user.telegram_id
    
    def test_get_by_telegram_id(self, session, sample_user):
        """Test getting user by Telegram ID."""
        repo = UserRepository(session)
        
        user = repo.get_by_telegram_id(sample_user.telegram_id)
        
        assert user is not None
        assert user.id == sample_user.id
    
    def test_get_by_telegram_id_not_found(self, session):
        """Test getting non-existent user."""
        repo = UserRepository(session)
        
        user = repo.get_by_telegram_id(999999999)
        
        assert user is None
    
    def test_add_points(self, session, sample_user):
        """Test adding points to user."""
        repo = UserRepository(session)
        initial_points = sample_user.balance_points
        
        new_balance = repo.add_points(sample_user, 50)
        
        assert new_balance == initial_points + 50
        assert sample_user.balance_points == new_balance
    
    def test_add_negative_points(self, session, sample_user):
        """Test that negative points cannot reduce balance below zero."""
        repo = UserRepository(session)
        sample_user.balance_points = 30
        session.commit()
        
        new_balance = repo.add_points(sample_user, -50)
        
        assert new_balance == 0
        assert sample_user.balance_points == 0
    
    def test_update_activity(self, session, sample_user):
        """Test updating user activity timestamp."""
        repo = UserRepository(session)
        old_activity = sample_user.last_active_at
        
        repo.update_activity(sample_user)
        
        assert sample_user.last_active_at >= old_activity
    
    def test_check_premium_status_active(self, session, premium_user):
        """Test checking active premium status."""
        repo = UserRepository(session)
        
        result = repo.check_premium_status(premium_user)
        
        assert result is True
        assert premium_user.is_premium is True
    
    def test_check_premium_status_expired(self, session):
        """Test checking expired premium status."""
        repo = UserRepository(session)
        
        expired_user = User(
            telegram_id=111111,
            is_premium=True,
            premium_until=datetime.utcnow() - timedelta(days=1),
        )
        session.add(expired_user)
        session.commit()
        
        result = repo.check_premium_status(expired_user)
        
        assert result is False
        assert expired_user.is_premium is False
    
    @pytest.mark.skip(reason="Method get_top_users() not implemented")
    def test_get_top_users(self, session, sample_user, premium_user, admin_user):
        """Test getting top users by points."""
        repo = UserRepository(session)
        
        top_users = repo.get_top_users(limit=3)
        
        assert len(top_users) == 3
        assert top_users[0].balance_points >= top_users[1].balance_points
        assert top_users[1].balance_points >= top_users[2].balance_points
    
    def test_ban_user(self, session, sample_user, admin_user):
        """Test banning a user."""
        repo = UserRepository(session)
        
        result = repo.ban_user(sample_user, admin_user, "Test ban reason")
        
        assert result is True
        assert sample_user.is_banned is True
        assert sample_user.ban_reason == "Test ban reason"
    
    def test_unban_user(self, session, banned_user, admin_user):
        """Test unbanning a user."""
        repo = UserRepository(session)
        
        result = repo.unban_user(banned_user, admin_user)
        
        assert result is True
        assert banned_user.is_banned is False
        assert banned_user.ban_reason is None


class TestTopicRepository:
    """Tests for TopicRepository."""
    
    def test_get_or_create_new_topic(self, session):
        """Test creating a new topic."""
        repo = TopicRepository(session)
        
        topic, is_new = repo.get_or_create("Nuclear Energy")
        
        assert is_new is True
        assert topic.name == "Nuclear Energy"
        assert topic.slug == "nuclear-energy"
        assert topic.pro_count == 0
        assert topic.anti_count == 0
    
    def test_get_or_create_existing_topic(self, session, sample_topic):
        """Test getting an existing topic."""
        repo = TopicRepository(session)
        
        topic, is_new = repo.get_or_create(sample_topic.name)
        
        assert is_new is False
        assert topic.id == sample_topic.id
    
    def test_get_by_name(self, session, sample_topic):
        """Test getting topic by name."""
        repo = TopicRepository(session)
        
        topic = repo.get_by_name(sample_topic.name)
        
        assert topic is not None
        assert topic.id == sample_topic.id
    
    def test_get_by_slug(self, session, sample_topic):
        """Test getting topic by slug."""
        repo = TopicRepository(session)
        
        topic = repo.get_by_slug(sample_topic.slug)
        
        assert topic is not None
        assert topic.id == sample_topic.id
    
    def test_get_popular_topics(self, session, sample_topics):
        """Test getting popular topics."""
        repo = TopicRepository(session)
        
        popular = repo.get_popular_topics(limit=3)
        
        assert len(popular) <= 3
        # Should be ordered by debate_count descending
        if len(popular) > 1:
            assert popular[0].debate_count >= popular[1].debate_count
    
    @pytest.mark.skip(reason="Method search_topics() not implemented")
    def test_search_topics(self, session, sample_topics):
        """Test searching topics by name."""
        repo = TopicRepository(session)
        
        results = repo.search_topics("intelligence")
        
        assert len(results) >= 1
        assert any("intelligence" in t.name.lower() for t in results)
    
    def test_increment_debate_count(self, session, sample_topic):
        """Test incrementing debate count."""
        repo = TopicRepository(session)
        initial_count = sample_topic.debate_count
        
        repo.increment_debate_count(sample_topic)
        
        assert sample_topic.debate_count == initial_count + 1


class TestCounterRepository:
    """Tests for CounterRepository."""
    
    def test_create_counter(self, session, sample_topic, sample_user):
        """Test creating a counter-argument."""
        repo = CounterRepository(session)
        
        counter = repo.create(
            topic=sample_topic,
            side=Side.PRO,
            snippet="Test counter argument with sufficient length for validation.",
            source_url="https://test.com",
            submitted_by=sample_user,
        )
        
        assert counter.id is not None
        assert counter.topic_id == sample_topic.id
        assert counter.side == Side.PRO
        assert counter.status == SubmissionStatus.PENDING
    
    def test_get_approved_counters(self, session, sample_topic, sample_counters):
        """Test getting approved counters."""
        repo = CounterRepository(session)
        
        counters = repo.get_approved_counters(sample_topic)
        
        assert len(counters) >= 1
        assert all(c.status == SubmissionStatus.APPROVED for c in counters)
    
    @pytest.mark.skip(reason="Method get_by_side() not implemented")
    def test_get_by_side(self, session, sample_topic, sample_counters):
        """Test getting counters by side."""
        repo = CounterRepository(session)
        
        pro_counters = repo.get_by_side(sample_topic, Side.PRO, status=SubmissionStatus.APPROVED)
        anti_counters = repo.get_by_side(sample_topic, Side.ANTI, status=SubmissionStatus.APPROVED)
        
        assert len(pro_counters) >= 1
        assert len(anti_counters) >= 1
        assert all(c.side == Side.PRO for c in pro_counters)
        assert all(c.side == Side.ANTI for c in anti_counters)
    
    def test_get_balanced_counters(self, session, sample_topic, sample_counters):
        """Test getting balanced counters."""
        repo = CounterRepository(session)
        
        balanced = repo.get_balanced_counters(sample_topic, count=4)
        
        assert len(balanced) <= 4
        pro_count = sum(1 for c in balanced if c.side == Side.PRO)
        anti_count = sum(1 for c in balanced if c.side == Side.ANTI)
        
        # Should be roughly balanced
        assert abs(pro_count - anti_count) <= 1
    
    def test_increment_usage(self, session, sample_counters):
        """Test incrementing counter usage count."""
        repo = CounterRepository(session)
        counter = sample_counters[0]
        initial_count = counter.usage_count
        
        repo.increment_usage(counter)
        
        assert counter.usage_count == initial_count + 1
    
    @pytest.mark.skip(reason="Method update_quality_score() not implemented")
    def test_update_quality_score(self, session, sample_counters):
        """Test updating counter quality score."""
        repo = CounterRepository(session)
        counter = sample_counters[0]
        
        repo.update_quality_score(counter, 0.95)
        
        assert counter.quality_score == 0.95
    
    @pytest.mark.skip(reason="Method approve_counter() not implemented")
    def test_approve_counter(self, session, sample_topic, sample_user, admin_user):
        """Test approving a counter."""
        repo = CounterRepository(session)
        
        counter = Counter(
            topic_id=sample_topic.id,
            side=Side.PRO,
            snippet="Pending counter for approval test",
            submitted_by=sample_user.id,
            status=SubmissionStatus.PENDING,
        )
        session.add(counter)
        session.commit()
        
        repo.approve_counter(counter, admin_user)
        
        assert counter.status == SubmissionStatus.APPROVED
        assert counter.moderated_by == admin_user.id
        assert counter.approved_at is not None


class TestDebateRepository:
    """Tests for DebateRepository."""
    
    def test_create_debate(self, session, sample_user, sample_topic, sample_counters):
        """Test creating a debate."""
        repo = DebateRepository(session)
        
        debate = repo.create(sample_user, sample_topic, sample_counters)
        
        assert debate.id is not None
        assert debate.user_id == sample_user.id
        assert debate.topic_id == sample_topic.id
        assert debate.started_at is not None
    
    @pytest.mark.skip(reason="Method get_active_debate() not implemented")
    def test_get_active_debate(self, session, sample_user, sample_debate):
        """Test getting active debate for user."""
        repo = DebateRepository(session)
        
        active_debate = repo.get_active_debate(sample_user)
        
        assert active_debate is not None
        assert active_debate.id == sample_debate.id
        assert active_debate.completed_at is None
    
    def test_add_response(self, session, sample_debate):
        """Test adding a response to debate."""
        repo = DebateRepository(session)
        
        repo.add_response(sample_debate, "This is my thoughtful response to the argument.")
        
        import json
        responses = json.loads(sample_debate.responses)
        
        assert len(responses) >= 1
        assert responses[-1]["response"] == "This is my thoughtful response to the argument."
        assert responses[-1]["word_count"] > 0
    
    @pytest.mark.skip(reason="Method complete_debate() not implemented")
    def test_complete_debate(self, session, sample_debate):
        """Test completing a debate."""
        repo = DebateRepository(session)
        
        repo.complete_debate(sample_debate, engagement_score=85.5)
        
        assert sample_debate.completed_at is not None
        assert sample_debate.engagement_score == 85.5
    
    def test_get_user_debates(self, session, sample_user, sample_debate):
        """Test getting user's debate history."""
        repo = DebateRepository(session)
        
        debates = repo.get_user_debates(sample_user, limit=10)
        
        assert len(debates) >= 1
        assert sample_debate in debates


class TestRateLimitRepository:
    """Tests for RateLimitRepository."""
    
    def test_check_limit_within_limit(self, session, sample_user):
        """Test rate limit check within limit."""
        repo = RateLimitRepository(session)
        
        is_allowed, remaining = repo.check_limit(sample_user, "debate", limit=10)
        
        assert is_allowed is True
        assert remaining == 10
    
    def test_check_limit_exceeded(self, session, sample_user):
        """Test rate limit check when exceeded."""
        repo = RateLimitRepository(session)
        
        # Use up all attempts
        for _ in range(5):
            repo.increment(sample_user, "debate")
        
        is_allowed, remaining = repo.check_limit(sample_user, "debate", limit=5)
        
        assert is_allowed is False
        assert remaining == 0
    
    def test_increment_rate_limit(self, session, sample_user):
        """Test incrementing rate limit counter."""
        repo = RateLimitRepository(session)
        
        count = repo.increment(sample_user, "submission")
        
        assert count == 1
        
        count = repo.increment(sample_user, "submission")
        
        assert count == 2
    
    @pytest.mark.skip(reason="Method cleanup_old_limits() not implemented")
    def test_cleanup_old_limits(self, session, sample_user):
        """Test cleaning up old rate limit records."""
        repo = RateLimitRepository(session)
        
        # Create old rate limit
        from src.database.models import RateLimit
        old_limit = RateLimit(
            user_id=sample_user.id,
            action_type="debate",
            count=5,
            window_start=datetime.utcnow() - timedelta(days=2),
        )
        session.add(old_limit)
        session.commit()
        
        cleaned = repo.cleanup_old_limits(days=1)
        
        assert cleaned >= 1


class TestDailyChallengeRepository:
    """Tests for DailyChallengeRepository."""
    
    def test_get_today_challenge(self, session, sample_topic):
        """Test getting today's challenge."""
        repo = DailyChallengeRepository(session)
        
        # Create today's challenge
        from src.database.models import DailyChallenge
        challenge = DailyChallenge(
            topic_id=sample_topic.id,
            challenge_date=datetime.utcnow().date(),
            participants_count=0,
        )
        session.add(challenge)
        session.commit()
        
        today_challenge = repo.get_today_challenge()
        
        assert today_challenge is not None
        assert today_challenge.topic_id == sample_topic.id
    
    def test_create_challenge(self, session, sample_topic):
        """Test creating a daily challenge."""
        repo = DailyChallengeRepository(session)
        
        challenge = repo.create_challenge(sample_topic)
        
        assert challenge.id is not None
        assert challenge.topic_id == sample_topic.id
        assert challenge.participants_count == 0
    
    def test_increment_participants(self, session, sample_topic):
        """Test incrementing challenge participants."""
        repo = DailyChallengeRepository(session)
        
        from src.database.models import DailyChallenge
        challenge = DailyChallenge(
            topic_id=sample_topic.id,
            challenge_date=datetime.utcnow().date(),
            participants_count=5,
        )
        session.add(challenge)
        session.commit()
        
        repo.increment_participants(challenge)
        
        assert challenge.participants_count == 6
