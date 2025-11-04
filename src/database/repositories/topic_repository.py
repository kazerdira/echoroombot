"""Repository for topic and counter database operations."""
from typing import Optional, List
from datetime import datetime
import random
import re

from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from loguru import logger

from src.database.models import Topic, Counter, Side, SubmissionStatus, User
from src.config import settings


class TopicRepository:
    """Handle topic-related database operations."""
    
    def __init__(self, session: Session):
        """Initialize repository with database session."""
        self.session = session
    
    @staticmethod
    def slugify(text: str) -> str:
        """Convert text to URL-friendly slug."""
        text = text.lower().strip()
        text = re.sub(r'[^\w\s-]', '', text)
        text = re.sub(r'[\s_-]+', '-', text)
        text = re.sub(r'^-+|-+$', '', text)
        return text
    
    def get_by_name(self, name: str) -> Optional[Topic]:
        """Get topic by name (case-insensitive)."""
        return self.session.query(Topic).filter(
            func.lower(Topic.name) == name.lower()
        ).first()
    
    def get_by_slug(self, slug: str) -> Optional[Topic]:
        """Get topic by slug."""
        return self.session.query(Topic).filter(Topic.slug == slug).first()
    
    def get_by_id(self, topic_id: int) -> Optional[Topic]:
        """Get topic by ID."""
        return self.session.query(Topic).filter(Topic.id == topic_id).first()
    
    def create(self, name: str, description: Optional[str] = None) -> Topic:
        """Create a new topic."""
        slug = self.slugify(name)
        
        # Ensure unique slug
        base_slug = slug
        counter = 1
        while self.get_by_slug(slug):
            slug = f"{base_slug}-{counter}"
            counter += 1
        
        topic = Topic(
            name=name.strip(),
            slug=slug,
            description=description,
        )
        
        self.session.add(topic)
        self.session.commit()
        self.session.refresh(topic)
        
        logger.info(f"Created topic: {name} ({slug})")
        return topic
    
    def get_or_create(self, name: str, description: Optional[str] = None) -> tuple[Topic, bool]:
        """Get existing topic or create new one. Returns (topic, created)."""
        topic = self.get_by_name(name)
        if topic:
            return topic, False
        return self.create(name, description), True
    
    def search(self, query: str, limit: int = 10) -> List[Topic]:
        """Search topics by name or description."""
        search_term = f"%{query}%"
        return self.session.query(Topic).filter(
            or_(
                Topic.name.ilike(search_term),
                Topic.description.ilike(search_term)
            ),
            Topic.is_active == True
        ).limit(limit).all()
    
    def get_active_topics(self, limit: Optional[int] = None) -> List[Topic]:
        """Get all active topics."""
        query = self.session.query(Topic).filter(Topic.is_active == True)
        if limit:
            query = query.limit(limit)
        return query.all()
    
    def get_popular_topics(self, limit: int = 10) -> List[Topic]:
        """Get topics by debate count."""
        return self.session.query(Topic).filter(
            Topic.is_active == True
        ).order_by(Topic.debate_count.desc()).limit(limit).all()
    
    def increment_debate_count(self, topic: Topic):
        """Increment topic's debate count."""
        topic.debate_count += 1
        self.session.commit()
    
    def update_counter_stats(self, topic: Topic):
        """Recalculate counter statistics for topic."""
        pro_count = self.session.query(func.count(Counter.id)).filter(
            Counter.topic_id == topic.id,
            Counter.side == Side.PRO,
            Counter.status == SubmissionStatus.APPROVED
        ).scalar()
        
        anti_count = self.session.query(func.count(Counter.id)).filter(
            Counter.topic_id == topic.id,
            Counter.side == Side.ANTI,
            Counter.status == SubmissionStatus.APPROVED
        ).scalar()
        
        neutral_count = self.session.query(func.count(Counter.id)).filter(
            Counter.topic_id == topic.id,
            Counter.side == Side.NEUTRAL,
            Counter.status == SubmissionStatus.APPROVED
        ).scalar()
        
        topic.pro_count = pro_count or 0
        topic.anti_count = anti_count or 0
        topic.neutral_count = neutral_count or 0
        
        self.session.commit()
        logger.debug(f"Updated stats for topic {topic.name}")
    
    def deactivate(self, topic: Topic):
        """Deactivate a topic."""
        topic.is_active = False
        self.session.commit()
        logger.info(f"Deactivated topic: {topic.name}")
    
    def activate(self, topic: Topic):
        """Activate a topic."""
        topic.is_active = True
        self.session.commit()
        logger.info(f"Activated topic: {topic.name}")


class CounterRepository:
    """Handle counter-argument database operations."""
    
    def __init__(self, session: Session):
        """Initialize repository with database session."""
        self.session = session
    
    def create(
        self,
        topic: Topic,
        side: Side,
        snippet: str,
        submitter: User,
        source_url: Optional[str] = None,
        auto_approve: bool = False
    ) -> Counter:
        """Create a new counter-argument."""
        # Validate snippet length
        if len(snippet) < settings.min_snippet_length:
            raise ValueError(f"Snippet must be at least {settings.min_snippet_length} characters")
        if len(snippet) > settings.max_snippet_length:
            raise ValueError(f"Snippet must be at most {settings.max_snippet_length} characters")
        
        # Auto-approve for premium users if enabled
        status = SubmissionStatus.APPROVED if (
            auto_approve or (settings.auto_approve_premium and submitter.is_premium_active)
        ) else SubmissionStatus.PENDING
        
        counter = Counter(
            topic_id=topic.id,
            side=side,
            snippet=snippet.strip(),
            source_url=source_url,
            submitted_by=submitter.id,
            status=status,
            approved_at=datetime.utcnow() if status == SubmissionStatus.APPROVED else None,
        )
        
        self.session.add(counter)
        self.session.commit()
        self.session.refresh(counter)
        
        logger.info(f"Created counter for topic {topic.name}, side {side.value}, status {status.value}")
        return counter
    
    def get_by_id(self, counter_id: int) -> Optional[Counter]:
        """Get counter by ID."""
        return self.session.query(Counter).filter(Counter.id == counter_id).first()
    
    def get_approved_counters(
        self,
        topic: Topic,
        side: Optional[Side] = None,
        limit: Optional[int] = None
    ) -> List[Counter]:
        """Get approved counters for a topic."""
        query = self.session.query(Counter).filter(
            Counter.topic_id == topic.id,
            Counter.status == SubmissionStatus.APPROVED
        )
        
        if side:
            query = query.filter(Counter.side == side)
        
        query = query.order_by(Counter.quality_score.desc())
        
        if limit:
            query = query.limit(limit)
        
        return query.all()
    
    def get_random_counters(
        self,
        topic: Topic,
        count: int,
        side: Optional[Side] = None
    ) -> List[Counter]:
        """Get random approved counters for a topic."""
        counters = self.get_approved_counters(topic, side)
        
        if len(counters) <= count:
            return counters
        
        return random.sample(counters, count)
    
    def get_balanced_counters(self, topic: Topic, count: int = 5) -> List[Counter]:
        """Get balanced mix of pro/anti counters."""
        pro_counters = self.get_approved_counters(topic, Side.PRO)
        anti_counters = self.get_approved_counters(topic, Side.ANTI)
        
        # Balance the selection
        pro_count = min(count // 2, len(pro_counters))
        anti_count = min(count - pro_count, len(anti_counters))
        
        # Adjust if one side has fewer counters
        if anti_count < count - pro_count:
            pro_count = min(count - anti_count, len(pro_counters))
        
        selected = []
        if pro_counters:
            selected.extend(random.sample(pro_counters, pro_count))
        if anti_counters:
            selected.extend(random.sample(anti_counters, anti_count))
        
        random.shuffle(selected)
        return selected
    
    def approve(self, counter: Counter, moderator: User):
        """Approve a counter submission."""
        counter.status = SubmissionStatus.APPROVED
        counter.approved_at = datetime.utcnow()
        counter.moderated_by = moderator.id
        self.session.commit()
        
        logger.info(f"Counter {counter.id} approved by {moderator.telegram_id}")
    
    def reject(self, counter: Counter, moderator: User, reason: Optional[str] = None):
        """Reject a counter submission."""
        counter.status = SubmissionStatus.REJECTED
        counter.moderated_by = moderator.id
        counter.moderation_note = reason
        self.session.commit()
        
        logger.info(f"Counter {counter.id} rejected by {moderator.telegram_id}")
    
    def upvote(self, counter: Counter):
        """Add upvote to counter."""
        counter.upvotes += 1
        counter.quality_score = self._calculate_quality_score(counter)
        self.session.commit()
    
    def downvote(self, counter: Counter):
        """Add downvote to counter."""
        counter.downvotes += 1
        counter.quality_score = self._calculate_quality_score(counter)
        self.session.commit()
    
    def increment_usage(self, counter: Counter):
        """Increment counter usage count."""
        counter.usage_count += 1
        self.session.commit()
    
    @staticmethod
    def _calculate_quality_score(counter: Counter) -> float:
        """Calculate quality score using Wilson score interval."""
        if counter.upvotes + counter.downvotes == 0:
            return 0.0
        
        n = counter.upvotes + counter.downvotes
        if n == 0:
            return 0.0
        
        z = 1.96  # 95% confidence
        phat = counter.upvotes / n
        
        score = (phat + z*z/(2*n) - z * ((phat*(1-phat)+z*z/(4*n))/n)**0.5) / (1+z*z/n)
        return round(score * 100, 2)
    
    def get_pending_submissions(self, limit: int = 20) -> List[Counter]:
        """Get pending counter submissions for moderation."""
        return self.session.query(Counter).filter(
            Counter.status == SubmissionStatus.PENDING
        ).order_by(Counter.created_at.asc()).limit(limit).all()
    
    def get_user_submissions(self, user: User, limit: int = 10) -> List[Counter]:
        """Get user's submitted counters."""
        return self.session.query(Counter).filter(
            Counter.submitted_by == user.id
        ).order_by(Counter.created_at.desc()).limit(limit).all()
