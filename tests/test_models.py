"""Unit tests for database models."""
import pytest
from datetime import datetime, timedelta
from sqlalchemy.exc import IntegrityError

from src.database.models import User, Topic, Counter, Debate, Vote, Side, SubmissionStatus


class TestUserModel:
    """Tests for User model."""
    
    def test_create_user(self, session):
        """Test creating a new user."""
        user = User(
            telegram_id=123456789,
            username="newuser",
            first_name="New",
            last_name="User",
        )
        session.add(user)
        session.commit()
        
        assert user.id is not None
        assert user.telegram_id == 123456789
        assert user.username == "newuser"
        assert user.balance_points == 0
        assert user.is_premium is False
        assert user.is_banned is False
        assert user.created_at is not None
    
    def test_user_unique_telegram_id(self, session, sample_user):
        """Test that telegram_id must be unique."""
        duplicate_user = User(
            telegram_id=sample_user.telegram_id,
            username="duplicate",
        )
        session.add(duplicate_user)
        
        with pytest.raises(IntegrityError):
            session.commit()
    
    def test_user_premium_active_property(self, session):
        """Test is_premium_active property."""
        # Future premium
        user1 = User(
            telegram_id=111,
            is_premium=True,
            premium_until=datetime.utcnow() + timedelta(days=10),
        )
        assert user1.is_premium_active is True
        
        # Expired premium
        user2 = User(
            telegram_id=222,
            is_premium=True,
            premium_until=datetime.utcnow() - timedelta(days=1),
        )
        assert user2.is_premium_active is False
        
        # No premium
        user3 = User(
            telegram_id=333,
            is_premium=False,
        )
        assert user3.is_premium_active is False
    
    def test_user_relationships(self, session, sample_user, sample_topic):
        """Test user relationships with debates and submissions."""
        # Create debate
        debate = Debate(
            user_id=sample_user.id,
            topic_id=sample_topic.id,
            counters_shown="[]",
            responses="[]",
        )
        session.add(debate)
        session.commit()
        
        assert len(sample_user.debates) == 1
        assert sample_user.debates[0] == debate
    
    def test_user_repr(self, sample_user):
        """Test user string representation."""
        repr_str = repr(sample_user)
        assert "testuser" in repr_str
        assert "123456789" in repr_str


class TestTopicModel:
    """Tests for Topic model."""
    
    def test_create_topic(self, session):
        """Test creating a new topic."""
        topic = Topic(
            name="New Topic",
            slug="new-topic",
            description="A new topic for debates",
        )
        session.add(topic)
        session.commit()
        
        assert topic.id is not None
        assert topic.name == "New Topic"
        assert topic.slug == "new-topic"
        assert topic.pro_count == 0
        assert topic.anti_count == 0
        assert topic.debate_count == 0
        assert topic.is_active is True
    
    def test_topic_unique_name(self, session, sample_topic):
        """Test that topic name must be unique."""
        duplicate_topic = Topic(
            name=sample_topic.name,
            slug="different-slug",
        )
        session.add(duplicate_topic)
        
        with pytest.raises(IntegrityError):
            session.commit()
    
    def test_topic_unique_slug(self, session, sample_topic):
        """Test that topic slug must be unique."""
        duplicate_topic = Topic(
            name="Different Name",
            slug=sample_topic.slug,
        )
        session.add(duplicate_topic)
        
        with pytest.raises(IntegrityError):
            session.commit()
    
    def test_topic_relationships(self, session, sample_topic, sample_user):
        """Test topic relationships with counters."""
        counter = Counter(
            topic_id=sample_topic.id,
            side=Side.PRO,
            snippet="Test argument",
            status=SubmissionStatus.APPROVED,
            submitted_by=sample_user.id,
        )
        session.add(counter)
        session.commit()
        
        assert len(sample_topic.counters) >= 1
        assert counter in sample_topic.counters
    
    def test_topic_repr(self, sample_topic):
        """Test topic string representation."""
        repr_str = repr(sample_topic)
        assert sample_topic.name in repr_str


class TestCounterModel:
    """Tests for Counter model."""
    
    def test_create_counter(self, session, sample_topic, sample_user):
        """Test creating a new counter-argument."""
        counter = Counter(
            topic_id=sample_topic.id,
            side=Side.PRO,
            snippet="This is a test counter-argument with sufficient length for validation.",
            source_url="https://example.com",
            submitted_by=sample_user.id,
            status=SubmissionStatus.PENDING,
        )
        session.add(counter)
        session.commit()
        
        assert counter.id is not None
        assert counter.topic_id == sample_topic.id
        assert counter.side == Side.PRO
        assert counter.upvotes == 0
        assert counter.downvotes == 0
        assert counter.quality_score == 0.0
        assert counter.usage_count == 0
        assert counter.status == SubmissionStatus.PENDING
    
    def test_counter_sides(self, session, sample_topic, sample_user):
        """Test all counter sides."""
        for side in [Side.PRO, Side.ANTI, Side.NEUTRAL]:
            counter = Counter(
                topic_id=sample_topic.id,
                side=side,
                snippet=f"Test argument for {side.value} side",
                submitted_by=sample_user.id,
            )
            session.add(counter)
        
        session.commit()
        
        pro_counters = session.query(Counter).filter_by(side=Side.PRO).all()
        anti_counters = session.query(Counter).filter_by(side=Side.ANTI).all()
        neutral_counters = session.query(Counter).filter_by(side=Side.NEUTRAL).all()
        
        assert len(pro_counters) >= 1
        assert len(anti_counters) >= 1
        assert len(neutral_counters) >= 1
    
    def test_counter_status_workflow(self, session, sample_topic, sample_user, admin_user):
        """Test counter approval workflow."""
        counter = Counter(
            topic_id=sample_topic.id,
            side=Side.PRO,
            snippet="Pending counter-argument",
            submitted_by=sample_user.id,
            status=SubmissionStatus.PENDING,
        )
        session.add(counter)
        session.commit()
        
        assert counter.status == SubmissionStatus.PENDING
        assert counter.approved_at is None
        
        # Approve
        counter.status = SubmissionStatus.APPROVED
        counter.moderated_by = admin_user.id
        counter.approved_at = datetime.utcnow()
        session.commit()
        
        assert counter.status == SubmissionStatus.APPROVED
        assert counter.approved_at is not None
        assert counter.moderated_by == admin_user.id
    
    def test_counter_quality_metrics(self, session, sample_topic, sample_user):
        """Test counter quality tracking."""
        counter = Counter(
            topic_id=sample_topic.id,
            side=Side.PRO,
            snippet="Quality test argument",
            submitted_by=sample_user.id,
            upvotes=10,
            downvotes=2,
        )
        session.add(counter)
        session.commit()
        
        # Calculate quality score (upvotes / (upvotes + downvotes))
        expected_quality = 10 / 12
        counter.quality_score = expected_quality
        session.commit()
        
        assert counter.quality_score == pytest.approx(expected_quality, rel=0.01)


class TestDebateModel:
    """Tests for Debate model."""
    
    def test_create_debate(self, session, sample_user, sample_topic):
        """Test creating a new debate."""
        import json
        
        debate = Debate(
            user_id=sample_user.id,
            topic_id=sample_topic.id,
            counters_shown=json.dumps([1, 2, 3]),
            responses=json.dumps([]),
        )
        session.add(debate)
        session.commit()
        
        assert debate.id is not None
        assert debate.user_id == sample_user.id
        assert debate.topic_id == sample_topic.id
        assert debate.started_at is not None
        assert debate.completed_at is None
        assert debate.engagement_score == 0.0
    
    def test_debate_completion(self, session, sample_debate):
        """Test completing a debate."""
        import json
        
        assert sample_debate.completed_at is None
        
        # Add responses
        responses = [
            {"counter_id": 1, "response": "Test response 1", "word_count": 10},
            {"counter_id": 2, "response": "Test response 2", "word_count": 15},
        ]
        sample_debate.responses = json.dumps(responses)
        sample_debate.engagement_score = 75.5
        sample_debate.completed_at = datetime.utcnow()
        session.commit()
        
        assert sample_debate.completed_at is not None
        assert sample_debate.engagement_score == 75.5
        assert len(json.loads(sample_debate.responses)) == 2
    
    def test_debate_relationships(self, session, sample_debate, sample_user, sample_topic):
        """Test debate relationships."""
        assert sample_debate.user == sample_user
        assert sample_debate.topic == sample_topic


class TestVoteModel:
    """Tests for Vote model."""
    
    def test_create_vote(self, session, sample_user, sample_counters):
        """Test creating a vote."""
        counter = sample_counters[0]
        
        vote = Vote(
            user_id=sample_user.id,
            counter_id=counter.id,
            is_upvote=True,  # Upvote
        )
        session.add(vote)
        session.commit()
        
        assert vote.id is not None
        assert vote.user_id == sample_user.id
        assert vote.counter_id == counter.id
        assert vote.is_upvote is True
        assert vote.created_at is not None
    
    def test_vote_unique_constraint(self, session, sample_user, sample_counters):
        """Test that a user can only vote once per counter."""
        counter = sample_counters[0]
        
        vote1 = Vote(
            user_id=sample_user.id,
            counter_id=counter.id,
            is_upvote=True,
        )
        session.add(vote1)
        session.commit()
        
        # Try to vote again on the same counter
        vote2 = Vote(
            user_id=sample_user.id,
            counter_id=counter.id,
            is_upvote=False,
        )
        session.add(vote2)
        
        with pytest.raises(IntegrityError):
            session.commit()
    
    def test_vote_values(self, session, sample_user, sample_counters):
        """Test upvote and downvote values."""
        counter1 = sample_counters[0]
        counter2 = sample_counters[1]
        
        upvote = Vote(
            user_id=sample_user.id,
            counter_id=counter1.id,
            is_upvote=True,
        )
        downvote = Vote(
            user_id=sample_user.id,
            counter_id=counter2.id,
            is_upvote=False,
        )
        
        session.add_all([upvote, downvote])
        session.commit()
        
        assert upvote.is_upvote is True
        assert downvote.is_upvote is False
