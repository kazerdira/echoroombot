"""Scheduler for daily challenges and maintenance tasks."""
import random
from datetime import datetime, time
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger

from src.database.connection import db
from src.database.repositories.topic_repository import TopicRepository
from src.database.repositories.debate_repository import (
    DailyChallengeRepository,
    RateLimitRepository
)


class TaskScheduler:
    """Scheduled tasks manager."""
    
    def __init__(self):
        """Initialize scheduler."""
        self.scheduler = AsyncIOScheduler()
        self._configured = False
    
    def configure(self):
        """Configure scheduled tasks."""
        if self._configured:
            logger.warning("Scheduler already configured")
            return
        
        logger.info("Configuring task scheduler")
        
        from src.config import settings
        
        # Parse daily challenge time
        hour, minute = map(int, settings.daily_challenge_time.split(":"))
        
        # Daily challenge creation
        self.scheduler.add_job(
            self.create_daily_challenge,
            trigger=CronTrigger(hour=hour, minute=minute, timezone=settings.timezone),
            id="create_daily_challenge",
            name="Create Daily Challenge",
            replace_existing=True,
        )
        
        # Cleanup old rate limits (daily at 3 AM)
        self.scheduler.add_job(
            self.cleanup_rate_limits,
            trigger=CronTrigger(hour=3, minute=0, timezone=settings.timezone),
            id="cleanup_rate_limits",
            name="Cleanup Rate Limits",
            replace_existing=True,
        )
        
        # Check expired premium subscriptions (every 6 hours)
        self.scheduler.add_job(
            self.check_premium_subscriptions,
            trigger=CronTrigger(hour="*/6", timezone=settings.timezone),
            id="check_premium_subscriptions",
            name="Check Premium Subscriptions",
            replace_existing=True,
        )
        
        # Database maintenance (weekly on Sunday at 2 AM)
        self.scheduler.add_job(
            self.database_maintenance,
            trigger=CronTrigger(day_of_week="sun", hour=2, minute=0, timezone=settings.timezone),
            id="database_maintenance",
            name="Database Maintenance",
            replace_existing=True,
        )
        
        self._configured = True
        logger.info("Task scheduler configured")
    
    def start(self):
        """Start the scheduler."""
        if not self._configured:
            self.configure()
        
        self.scheduler.start()
        logger.info("Task scheduler started")
    
    def shutdown(self):
        """Shutdown the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Task scheduler stopped")
    
    async def create_daily_challenge(self):
        """Create today's daily challenge."""
        logger.info("Creating daily challenge")
        
        try:
            with db.session_scope() as session:
                topic_repo = TopicRepository(session)
                challenge_repo = DailyChallengeRepository(session)
                
                # Check if challenge already exists
                existing = challenge_repo.get_today_challenge()
                if existing:
                    logger.info("Daily challenge already exists")
                    return
                
                # Get active topics with sufficient counters
                topics = topic_repo.get_active_topics()
                
                # Filter topics with at least 5 counters on each side
                eligible_topics = [
                    t for t in topics
                    if t.pro_count >= 3 and t.anti_count >= 3
                ]
                
                if not eligible_topics:
                    logger.warning("No eligible topics for daily challenge")
                    return
                
                # Select random topic (weighted by debate count for variety)
                weights = [1 / (t.debate_count + 1) for t in eligible_topics]
                selected_topic = random.choices(eligible_topics, weights=weights, k=1)[0]
                
                # Create challenge
                challenge = challenge_repo.create_challenge(selected_topic)
                
                logger.info(f"Created daily challenge: {selected_topic.name}")
                
        except Exception as e:
            logger.error(f"Error creating daily challenge: {e}")
    
    async def cleanup_rate_limits(self):
        """Clean up old rate limit records."""
        logger.info("Cleaning up old rate limits")
        
        try:
            with db.session_scope() as session:
                rate_limit_repo = RateLimitRepository(session)
                rate_limit_repo.cleanup_old_records(days=7)
                
            logger.info("Rate limit cleanup complete")
            
        except Exception as e:
            logger.error(f"Error cleaning rate limits: {e}")
    
    async def check_premium_subscriptions(self):
        """Check and update expired premium subscriptions."""
        logger.info("Checking premium subscriptions")
        
        try:
            with db.session_scope() as session:
                from src.database.repositories.user_repository import UserRepository
                
                user_repo = UserRepository(session)
                premium_users = user_repo.get_premium_users()
                
                expired_count = 0
                for user in premium_users:
                    if not user_repo.check_premium_status(user):
                        expired_count += 1
                
                logger.info(
                    f"Premium check complete: {len(premium_users)} active, "
                    f"{expired_count} expired"
                )
                
        except Exception as e:
            logger.error(f"Error checking premium subscriptions: {e}")
    
    async def database_maintenance(self):
        """Perform database maintenance tasks."""
        logger.info("Starting database maintenance")
        
        try:
            with db.session_scope() as session:
                # Update all topic statistics
                topic_repo = TopicRepository(session)
                topics = topic_repo.get_active_topics()
                
                for topic in topics:
                    topic_repo.update_counter_stats(topic)
                
                logger.info(f"Updated statistics for {len(topics)} topics")
                
                # Log database stats
                from src.database.repositories.user_repository import UserRepository
                from src.database.repositories.debate_repository import DebateRepository
                
                user_repo = UserRepository(session)
                debate_repo = DebateRepository(session)
                
                user_stats = user_repo.get_stats()
                debate_stats = debate_repo.get_stats()
                
                logger.info(
                    f"Platform stats: {user_stats['total_users']} users, "
                    f"{user_stats['premium_users']} premium, "
                    f"{debate_stats['total_debates']} debates"
                )
                
                # Log connection pool status
                pool_status = db.get_connection_pool_status()
                logger.info(f"Connection pool: {pool_status}")
                
            logger.info("Database maintenance complete")
            
        except Exception as e:
            logger.error(f"Error during database maintenance: {e}")


# Global scheduler instance
scheduler = TaskScheduler()


def start_scheduler():
    """Start the task scheduler."""
    scheduler.start()


def stop_scheduler():
    """Stop the task scheduler."""
    scheduler.shutdown()
