"""Repository for debate sessions and rate limiting."""
from typing import Optional, List
from datetime import datetime, timedelta
import json

from sqlalchemy import func
from sqlalchemy.orm import Session
from loguru import logger

from src.database.models import (
    Debate, User, Topic, Counter, RateLimit, DailyChallenge, Vote
)
from src.config import settings


class DebateRepository:
    """Handle debate session database operations."""
    
    def __init__(self, session: Session):
        """Initialize repository with database session."""
        self.session = session
    
    def create(
        self,
        user: User,
        topic: Topic,
        counters: List[Counter]
    ) -> Debate:
        """Create a new debate session."""
        counter_ids = [str(c.id) for c in counters]
        
        debate = Debate(
            user_id=user.id,
            topic_id=topic.id,
            counters_shown=json.dumps(counter_ids),
            responses=json.dumps([]),
        )
        
        self.session.add(debate)
        self.session.commit()
        self.session.refresh(debate)
        
        logger.info(f"Created debate for user {user.telegram_id} on topic {topic.name}")
        return debate
    
    def add_response(self, debate: Debate, response_text: str):
        """Add user response to debate session."""
        responses = json.loads(debate.responses)
        responses.append({
            "text": response_text,
            "timestamp": datetime.utcnow().isoformat(),
            "word_count": len(response_text.split())
        })
        debate.responses = json.dumps(responses)
        self.session.commit()
    
    def complete(
        self,
        debate: Debate,
        engagement_score: float,
        points_awarded: int
    ):
        """Mark debate as completed."""
        debate.completed_at = datetime.utcnow()
        debate.duration_seconds = int(
            (debate.completed_at - debate.started_at).total_seconds()
        )
        
        # Calculate completion percentage
        counters_shown = json.loads(debate.counters_shown)
        responses = json.loads(debate.responses)
        debate.completion_percentage = (len(responses) / len(counters_shown)) * 100
        
        debate.engagement_score = engagement_score
        debate.points_awarded = points_awarded
        
        self.session.commit()
        logger.info(f"Completed debate {debate.id} with score {engagement_score}")
    
    def get_user_debates(
        self,
        user: User,
        limit: int = 10,
        completed_only: bool = False
    ) -> List[Debate]:
        """Get user's debate history."""
        query = self.session.query(Debate).filter(Debate.user_id == user.id)
        
        if completed_only:
            query = query.filter(Debate.completed_at.isnot(None))
        
        return query.order_by(Debate.started_at.desc()).limit(limit).all()
    
    def get_topic_debates(
        self,
        topic: Topic,
        limit: int = 20
    ) -> List[Debate]:
        """Get debates for a topic."""
        return self.session.query(Debate).filter(
            Debate.topic_id == topic.id,
            Debate.completed_at.isnot(None)
        ).order_by(Debate.started_at.desc()).limit(limit).all()
    
    def get_stats(self, user: Optional[User] = None) -> dict:
        """Get debate statistics."""
        query = self.session.query(Debate)
        
        if user:
            query = query.filter(Debate.user_id == user.id)
        
        total_debates = query.count()
        completed_debates = query.filter(Debate.completed_at.isnot(None)).count()
        
        avg_score = self.session.query(
            func.avg(Debate.engagement_score)
        ).filter(
            Debate.completed_at.isnot(None)
        )
        
        if user:
            avg_score = avg_score.filter(Debate.user_id == user.id)
        
        avg_score = avg_score.scalar() or 0.0
        
        return {
            "total_debates": total_debates,
            "completed_debates": completed_debates,
            "average_score": round(avg_score, 2),
            "completion_rate": (
                (completed_debates / total_debates * 100) if total_debates > 0 else 0
            )
        }


class RateLimitRepository:
    """Handle rate limiting operations."""
    
    def __init__(self, session: Session):
        """Initialize repository with database session."""
        self.session = session
    
    def check_limit(
        self,
        user: User,
        action_type: str,
        limit: int,
        window_seconds: int = None
    ) -> tuple[bool, int]:
        """
        Check if user has exceeded rate limit.
        Returns (is_allowed, remaining_count).
        """
        window_seconds = window_seconds or settings.rate_limit_window
        window_start = datetime.utcnow() - timedelta(seconds=window_seconds)
        
        # Get or create rate limit record
        rate_limit = self.session.query(RateLimit).filter(
            RateLimit.user_id == user.id,
            RateLimit.action_type == action_type,
            RateLimit.window_start >= window_start
        ).first()
        
        if not rate_limit:
            # First action in window
            return True, limit - 1
        
        # Check if limit exceeded
        if rate_limit.count >= limit:
            return False, 0
        
        return True, limit - rate_limit.count
    
    def increment(
        self,
        user: User,
        action_type: str,
        window_seconds: int = None
    ):
        """Increment rate limit counter."""
        window_seconds = window_seconds or settings.rate_limit_window
        window_start = datetime.utcnow() - timedelta(seconds=window_seconds)
        
        # Get or create rate limit record
        rate_limit = self.session.query(RateLimit).filter(
            RateLimit.user_id == user.id,
            RateLimit.action_type == action_type,
            RateLimit.window_start >= window_start
        ).first()
        
        if rate_limit:
            rate_limit.count += 1
        else:
            rate_limit = RateLimit(
                user_id=user.id,
                action_type=action_type,
                count=1,
                window_start=datetime.utcnow()
            )
            self.session.add(rate_limit)
        
        self.session.commit()
    
    def reset_user_limits(self, user: User):
        """Reset all rate limits for a user."""
        self.session.query(RateLimit).filter(
            RateLimit.user_id == user.id
        ).delete()
        self.session.commit()
        logger.info(f"Reset rate limits for user {user.telegram_id}")
    
    def cleanup_old_records(self, days: int = 7):
        """Remove old rate limit records."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        deleted = self.session.query(RateLimit).filter(
            RateLimit.window_start < cutoff
        ).delete()
        self.session.commit()
        logger.info(f"Cleaned up {deleted} old rate limit records")


class DailyChallengeRepository:
    """Handle daily challenge operations."""
    
    def __init__(self, session: Session):
        """Initialize repository with database session."""
        self.session = session
    
    def get_today_challenge(self) -> Optional[DailyChallenge]:
        """Get today's daily challenge."""
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        return self.session.query(DailyChallenge).filter(
            DailyChallenge.challenge_date == today
        ).first()
    
    def create_challenge(self, topic: Topic) -> DailyChallenge:
        """Create a daily challenge."""
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        
        challenge = DailyChallenge(
            topic_id=topic.id,
            challenge_date=today
        )
        
        self.session.add(challenge)
        self.session.commit()
        self.session.refresh(challenge)
        
        logger.info(f"Created daily challenge for topic {topic.name}")
        return challenge
    
    def increment_participants(self, challenge: DailyChallenge):
        """Increment participant count."""
        challenge.participants_count += 1
        self.session.commit()
    
    def get_recent_challenges(self, days: int = 7) -> List[DailyChallenge]:
        """Get recent daily challenges."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        return self.session.query(DailyChallenge).filter(
            DailyChallenge.challenge_date >= cutoff
        ).order_by(DailyChallenge.challenge_date.desc()).all()


class VoteRepository:
    """Handle voting operations."""
    
    def __init__(self, session: Session):
        """Initialize repository with database session."""
        self.session = session
    
    def get_user_vote(self, user: User, counter: Counter) -> Optional[Vote]:
        """Get user's vote on a counter."""
        return self.session.query(Vote).filter(
            Vote.user_id == user.id,
            Vote.counter_id == counter.id
        ).first()
    
    def cast_vote(
        self,
        user: User,
        counter: Counter,
        is_upvote: bool
    ) -> Vote:
        """Cast or update a vote."""
        existing_vote = self.get_user_vote(user, counter)
        
        if existing_vote:
            # Remove old vote impact
            if existing_vote.is_upvote:
                counter.upvotes -= 1
            else:
                counter.downvotes -= 1
            
            # Update vote
            existing_vote.is_upvote = is_upvote
            vote = existing_vote
        else:
            # Create new vote
            vote = Vote(
                user_id=user.id,
                counter_id=counter.id,
                is_upvote=is_upvote
            )
            self.session.add(vote)
        
        # Apply new vote
        if is_upvote:
            counter.upvotes += 1
        else:
            counter.downvotes += 1
        
        self.session.commit()
        logger.debug(f"User {user.telegram_id} voted on counter {counter.id}")
        
        return vote
    
    def remove_vote(self, user: User, counter: Counter):
        """Remove a user's vote."""
        vote = self.get_user_vote(user, counter)
        
        if vote:
            if vote.is_upvote:
                counter.upvotes -= 1
            else:
                counter.downvotes -= 1
            
            self.session.delete(vote)
            self.session.commit()
            logger.debug(f"Removed vote from user {user.telegram_id} on counter {counter.id}")
