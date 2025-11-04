"""Database models for Echo Chamber Buster bot."""
from datetime import datetime, timedelta
from typing import Optional, List
from enum import Enum as PyEnum

from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, Float,
    ForeignKey, Index, CheckConstraint, Enum, UniqueConstraint
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class Side(PyEnum):
    """Debate sides enum."""
    PRO = "pro"
    ANTI = "anti"
    NEUTRAL = "neutral"


class SubmissionStatus(PyEnum):
    """Submission approval status."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class User(Base):
    """User model with premium and engagement tracking."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(Integer, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    
    # Engagement tracking
    balance_points = Column(Integer, default=0, nullable=False)
    debates_participated = Column(Integer, default=0, nullable=False)
    submissions_made = Column(Integer, default=0, nullable=False)
    
    # Premium status
    is_premium = Column(Boolean, default=False, nullable=False)
    premium_until = Column(DateTime, nullable=True)
    
    # Admin status
    is_admin = Column(Boolean, default=False, nullable=False)
    is_banned = Column(Boolean, default=False, nullable=False)
    ban_reason = Column(Text, nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    last_active_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    debates = relationship("Debate", back_populates="user", cascade="all, delete-orphan")
    submissions = relationship("CounterSubmission", back_populates="user", cascade="all, delete-orphan")
    votes = relationship("Vote", back_populates="user", cascade="all, delete-orphan")
    bias_checks = relationship("BiasCheck", back_populates="user", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_telegram_id", "telegram_id"),
        Index("idx_premium_users", "is_premium", "premium_until"),
        CheckConstraint("balance_points >= 0", name="positive_points"),
    )
    
    @property
    def is_premium_active(self) -> bool:
        """Check if premium subscription is active."""
        if not self.is_premium or not self.premium_until:
            return False
        return datetime.utcnow() < self.premium_until
    
    def __repr__(self):
        return f"<User(telegram_id={self.telegram_id}, username={self.username})>"


class Topic(Base):
    """Topic model for debates."""
    __tablename__ = "topics"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Statistics
    pro_count = Column(Integer, default=0, nullable=False)
    anti_count = Column(Integer, default=0, nullable=False)
    neutral_count = Column(Integer, default=0, nullable=False)
    debate_count = Column(Integer, default=0, nullable=False)
    
    # Moderation
    is_active = Column(Boolean, default=True, nullable=False)
    requires_moderation = Column(Boolean, default=False, nullable=False)
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    counters = relationship("Counter", back_populates="topic", cascade="all, delete-orphan")
    debates = relationship("Debate", back_populates="topic", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_active_topics", "is_active", "name"),
        CheckConstraint("pro_count >= 0", name="positive_pro_count"),
        CheckConstraint("anti_count >= 0", name="positive_anti_count"),
    )
    
    def __repr__(self):
        return f"<Topic(name={self.name})>"


class Counter(Base):
    """Counter-argument model."""
    __tablename__ = "counters"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    
    # Content
    side = Column(Enum(Side), nullable=False)
    snippet = Column(Text, nullable=False)
    source_url = Column(String(512), nullable=True)
    
    # Quality tracking
    upvotes = Column(Integer, default=0, nullable=False)
    downvotes = Column(Integer, default=0, nullable=False)
    quality_score = Column(Float, default=0.0, nullable=False)
    usage_count = Column(Integer, default=0, nullable=False)
    
    # Moderation
    status = Column(Enum(SubmissionStatus), default=SubmissionStatus.PENDING, nullable=False)
    submitted_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    moderated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    moderation_note = Column(Text, nullable=True)
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False)
    approved_at = Column(DateTime, nullable=True)
    
    # Relationships
    topic = relationship("Topic", back_populates="counters")
    submitter = relationship("User", foreign_keys=[submitted_by])
    moderator = relationship("User", foreign_keys=[moderated_by])
    votes = relationship("Vote", back_populates="counter", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_topic_side_status", "topic_id", "side", "status"),
        Index("idx_quality_score", "quality_score"),
        CheckConstraint("upvotes >= 0", name="positive_upvotes"),
        CheckConstraint("downvotes >= 0", name="positive_downvotes"),
    )
    
    @property
    def net_votes(self) -> int:
        """Calculate net votes (upvotes - downvotes)."""
        return self.upvotes - self.downvotes
    
    def __repr__(self):
        return f"<Counter(topic_id={self.topic_id}, side={self.side.value})>"


class CounterSubmission(Base):
    """Track user counter submissions separately for moderation."""
    __tablename__ = "counter_submissions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    counter_id = Column(Integer, ForeignKey("counters.id", ondelete="CASCADE"), nullable=True)
    
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="submissions")
    counter = relationship("Counter")
    
    __table_args__ = (
        Index("idx_user_submissions", "user_id", "created_at"),
    )


class Debate(Base):
    """Debate session model."""
    __tablename__ = "debates"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    
    # Session data
    counters_shown = Column(Text, nullable=False)  # JSON array of counter IDs
    responses = Column(Text, nullable=True)  # JSON array of user responses
    
    # Engagement metrics
    completion_percentage = Column(Float, default=0.0, nullable=False)
    engagement_score = Column(Float, default=0.0, nullable=False)
    points_awarded = Column(Integer, default=0, nullable=False)
    
    # Timing
    started_at = Column(DateTime, default=func.now(), nullable=False)
    completed_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="debates")
    topic = relationship("Topic", back_populates="debates")
    
    __table_args__ = (
        Index("idx_user_debates", "user_id", "started_at"),
        Index("idx_topic_debates", "topic_id", "started_at"),
        CheckConstraint("completion_percentage >= 0 AND completion_percentage <= 100", 
                       name="valid_completion"),
    )
    
    def __repr__(self):
        return f"<Debate(user_id={self.user_id}, topic_id={self.topic_id})>"


class Vote(Base):
    """Vote on counter quality."""
    __tablename__ = "votes"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    counter_id = Column(Integer, ForeignKey("counters.id", ondelete="CASCADE"), nullable=False)
    
    is_upvote = Column(Boolean, nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="votes")
    counter = relationship("Counter", back_populates="votes")
    
    __table_args__ = (
        UniqueConstraint("user_id", "counter_id", name="unique_user_counter_vote"),
        Index("idx_counter_votes", "counter_id", "is_upvote"),
    )
    
    def __repr__(self):
        return f"<Vote(user_id={self.user_id}, counter_id={self.counter_id}, upvote={self.is_upvote})>"


class BiasCheck(Base):
    """User bias assessment results."""
    __tablename__ = "bias_checks"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Assessment data
    topic = Column(String(255), nullable=False)
    initial_stance = Column(Integer, nullable=False)  # 1-10 scale
    questions_data = Column(Text, nullable=False)  # JSON
    bias_score = Column(Float, nullable=False)  # 0-100
    
    # Metadata
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="bias_checks")
    
    __table_args__ = (
        Index("idx_user_bias_checks", "user_id", "created_at"),
        CheckConstraint("initial_stance >= 1 AND initial_stance <= 10", name="valid_stance"),
        CheckConstraint("bias_score >= 0 AND bias_score <= 100", name="valid_bias_score"),
    )


class DailyChallenge(Base):
    """Daily debate challenge tracking."""
    __tablename__ = "daily_challenges"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    challenge_date = Column(DateTime, nullable=False, unique=True)
    
    participants_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    # Relationships
    topic = relationship("Topic")
    
    __table_args__ = (
        Index("idx_challenge_date", "challenge_date"),
    )


class RateLimit(Base):
    """Rate limiting tracker."""
    __tablename__ = "rate_limits"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    action_type = Column(String(50), nullable=False)  # debate, submission, etc.
    
    count = Column(Integer, default=1, nullable=False)
    window_start = Column(DateTime, default=func.now(), nullable=False)
    
    __table_args__ = (
        UniqueConstraint("user_id", "action_type", "window_start", name="unique_user_action_window"),
        Index("idx_rate_limit_lookup", "user_id", "action_type", "window_start"),
    )
