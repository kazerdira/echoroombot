"""Debate service for debate session management."""
from typing import List, Optional, Tuple
import random

from loguru import logger
from sqlalchemy.orm import Session

from src.database.models import User, Topic, Counter, Debate, Side
from src.database.repositories.topic_repository import TopicRepository, CounterRepository
from src.database.repositories.debate_repository import (
    DebateRepository, DailyChallengeRepository
)
from src.services.user_service import UserService
from src.config import settings


class DebateService:
    """Business logic for debate operations."""
    
    POINTS_PER_RESPONSE = 5
    POINTS_COMPLETION_BONUS = 20
    MIN_ENGAGEMENT_WORDS = 10
    
    def __init__(self, session: Session):
        """Initialize service with database session."""
        self.session = session
        self.topic_repo = TopicRepository(session)
        self.counter_repo = CounterRepository(session)
        self.debate_repo = DebateRepository(session)
        self.challenge_repo = DailyChallengeRepository(session)
        self.user_service = UserService(session)
    
    def start_debate(
        self,
        user: User,
        topic_name: str,
        counter_count: int = 5
    ) -> Tuple[Debate, List[Counter]]:
        """
        Start a new debate session.
        Returns (debate, counters).
        """
        # Check rate limits
        can_debate, message = self.user_service.can_perform_action(user, "debate")
        if not can_debate:
            raise PermissionError(message)
        
        # Get or create topic
        topic, _ = self.topic_repo.get_or_create(topic_name)
        
        # Get balanced counters
        counters = self.counter_repo.get_balanced_counters(topic, counter_count)
        
        if not counters:
            raise ValueError(
                f"No counters available for topic '{topic_name}'. "
                "Try adding some with /submit or choose a different topic!"
            )
        
        # Create debate session
        debate = self.debate_repo.create(user, topic, counters)
        
        # Update metrics
        self.topic_repo.increment_debate_count(topic)
        self.user_service.record_action(user, "debate")
        
        # Increment counter usage
        for counter in counters:
            self.counter_repo.increment_usage(counter)
        
        logger.info(
            f"Started debate for user {user.telegram_id} on topic '{topic_name}' "
            f"with {len(counters)} counters"
        )
        
        return debate, counters
    
    def add_debate_response(
        self,
        debate: Debate,
        user: User,
        response_text: str
    ) -> int:
        """
        Add user response to debate and calculate points.
        Returns points awarded.
        """
        if debate.completed_at:
            raise ValueError("Debate already completed")
        
        if debate.user_id != user.id:
            raise PermissionError("Cannot respond to another user's debate")
        
        # Add response
        self.debate_repo.add_response(debate, response_text)
        
        # Calculate points based on engagement
        word_count = len(response_text.split())
        points = 0
        
        if word_count >= self.MIN_ENGAGEMENT_WORDS:
            points = self.POINTS_PER_RESPONSE
            
            # Bonus for longer, thoughtful responses
            if word_count >= 50:
                points += 5
            elif word_count >= 100:
                points += 10
        
        if points > 0:
            self.user_service.award_points(user, points, "debate response")
        
        return points
    
    def complete_debate(
        self,
        debate: Debate,
        user: User
    ) -> Tuple[int, dict]:
        """
        Complete a debate session and calculate final rewards.
        Returns (total_points, stats).
        """
        if debate.completed_at:
            raise ValueError("Debate already completed")
        
        if debate.user_id != user.id:
            raise PermissionError("Cannot complete another user's debate")
        
        # Calculate engagement metrics
        import json
        responses = json.loads(debate.responses)
        counters_shown = json.loads(debate.counters_shown)
        
        total_words = sum(r["word_count"] for r in responses)
        avg_words = total_words / len(responses) if responses else 0
        
        # Calculate engagement score (0-100)
        engagement_score = min(100, (
            (len(responses) / len(counters_shown)) * 40 +  # Response rate
            (min(avg_words / 50, 1)) * 40 +  # Response quality
            20  # Base score
        ))
        
        # Calculate completion bonus
        completion_rate = len(responses) / len(counters_shown)
        bonus_points = 0
        
        if completion_rate >= 1.0:
            bonus_points = self.POINTS_COMPLETION_BONUS
        elif completion_rate >= 0.75:
            bonus_points = self.POINTS_COMPLETION_BONUS // 2
        
        if bonus_points > 0:
            self.user_service.award_points(user, bonus_points, "debate completion")
        
        # Mark debate as completed
        total_points = debate.points_awarded + bonus_points
        self.debate_repo.complete(debate, engagement_score, total_points)
        
        # Update user stats
        self.user_service.user_repo.increment_debates(user)
        
        stats = {
            "responses": len(responses),
            "counters_shown": len(counters_shown),
            "completion_rate": round(completion_rate * 100, 1),
            "engagement_score": round(engagement_score, 1),
            "total_points_earned": total_points,
            "duration_seconds": debate.duration_seconds,
        }
        
        logger.info(
            f"Completed debate {debate.id} for user {user.telegram_id}: "
            f"{stats['engagement_score']} score, {total_points} points"
        )
        
        return total_points, stats
    
    def get_topic_suggestions(self, limit: int = 5) -> List[str]:
        """Get popular topic suggestions."""
        topics = self.topic_repo.get_popular_topics(limit)
        return [topic.name for topic in topics]
    
    def search_topics(self, query: str) -> List[dict]:
        """Search for topics."""
        topics = self.topic_repo.search(query, limit=10)
        
        return [
            {
                "name": topic.name,
                "description": topic.description,
                "pro_count": topic.pro_count,
                "anti_count": topic.anti_count,
                "debate_count": topic.debate_count,
            }
            for topic in topics
        ]
    
    def submit_counter(
        self,
        user: User,
        topic_name: str,
        side: str,
        snippet: str,
        source_url: Optional[str] = None
    ) -> Counter:
        """Submit a new counter-argument."""
        # Check rate limits
        can_submit, message = self.user_service.can_perform_action(user, "submission")
        if not can_submit:
            raise PermissionError(message)
        
        # Validate side
        try:
            side_enum = Side[side.upper()]
        except KeyError:
            raise ValueError(f"Invalid side: {side}. Must be 'pro', 'anti', or 'neutral'")
        
        # Get or create topic
        topic, _ = self.topic_repo.get_or_create(topic_name)
        
        # Create counter
        counter = self.counter_repo.create(
            topic=topic,
            side=side_enum,
            snippet=snippet,
            submitter=user,
            source_url=source_url,
        )
        
        # Award points for submission
        points = 10 if counter.status.value == "approved" else 5
        self.user_service.award_points(user, points, "counter submission")
        
        # Update user stats
        self.user_service.user_repo.increment_submissions(user)
        
        # Record action
        self.user_service.record_action(user, "submission")
        
        # Update topic stats
        self.topic_repo.update_counter_stats(topic)
        
        logger.info(
            f"User {user.telegram_id} submitted counter for topic '{topic_name}' "
            f"(side: {side}, status: {counter.status.value})"
        )
        
        return counter
    
    def get_daily_challenge(self) -> Optional[Topic]:
        """Get today's daily challenge topic."""
        challenge = self.challenge_repo.get_today_challenge()
        
        if challenge:
            return self.topic_repo.get_by_id(challenge.topic_id)
        
        return None
    
    def participate_in_daily_challenge(self, user: User) -> Tuple[Debate, List[Counter]]:
        """Start a debate for today's daily challenge."""
        challenge = self.challenge_repo.get_today_challenge()
        
        if not challenge:
            raise ValueError("No daily challenge available today")
        
        topic = self.topic_repo.get_by_id(challenge.topic_id)
        
        # Start debate
        debate, counters = self.start_debate(user, topic.name, counter_count=5)
        
        # Increment participation
        self.challenge_repo.increment_participants(challenge)
        
        logger.info(f"User {user.telegram_id} joined daily challenge: {topic.name}")
        
        return debate, counters
    
    def get_debate_history(self, user: User, limit: int = 10) -> List[dict]:
        """Get user's debate history."""
        debates = self.debate_repo.get_user_debates(user, limit, completed_only=True)
        
        return [
            {
                "id": debate.id,
                "topic": self.topic_repo.get_by_id(debate.topic_id).name,
                "started_at": debate.started_at.isoformat(),
                "completed_at": debate.completed_at.isoformat() if debate.completed_at else None,
                "engagement_score": debate.engagement_score,
                "points_awarded": debate.points_awarded,
                "completion_percentage": debate.completion_percentage,
            }
            for debate in debates
        ]
    
    def vote_on_counter(
        self,
        user: User,
        counter_id: int,
        is_upvote: bool
    ):
        """Vote on a counter's quality."""
        from src.database.repositories.debate_repository import VoteRepository
        
        counter = self.counter_repo.get_by_id(counter_id)
        if not counter:
            raise ValueError("Counter not found")
        
        vote_repo = VoteRepository(self.session)
        vote_repo.cast_vote(user, counter, is_upvote)
        
        # Update counter scores
        if is_upvote:
            self.counter_repo.upvote(counter)
        else:
            self.counter_repo.downvote(counter)
        
        logger.info(
            f"User {user.telegram_id} {'upvoted' if is_upvote else 'downvoted'} "
            f"counter {counter_id}"
        )
