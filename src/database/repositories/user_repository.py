"""Repository for user database operations."""
from datetime import datetime, timedelta
from typing import Optional, List

from sqlalchemy import func
from sqlalchemy.orm import Session
from loguru import logger

from src.database.models import User
from src.config import settings


class UserRepository:
    """Handle all user-related database operations."""
    
    def __init__(self, session: Session):
        """Initialize repository with database session."""
        self.session = session
    
    def get_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        """Get user by Telegram ID."""
        return self.session.query(User).filter(
            User.telegram_id == telegram_id
        ).first()
    
    def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by internal ID."""
        return self.session.query(User).filter(User.id == user_id).first()
    
    def create(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
    ) -> User:
        """Create a new user."""
        user = User(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
        )
        
        # Check if user is admin
        if telegram_id in settings.admin_user_ids:
            user.is_admin = True
            logger.info(f"Created admin user: {telegram_id}")
        
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        
        logger.info(f"Created user: {telegram_id}")
        return user
    
    def get_or_create(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
    ) -> tuple[User, bool]:
        """Get existing user or create new one. Returns (user, created)."""
        user = self.get_by_telegram_id(telegram_id)
        
        if user:
            # Update user info if changed
            updated = False
            if username and user.username != username:
                user.username = username
                updated = True
            if first_name and user.first_name != first_name:
                user.first_name = first_name
                updated = True
            if last_name and user.last_name != last_name:
                user.last_name = last_name
                updated = True
            
            if updated:
                user.last_active_at = datetime.utcnow()
                self.session.commit()
            
            return user, False
        
        return self.create(telegram_id, username, first_name, last_name), True
    
    def update_activity(self, user: User):
        """Update user's last active timestamp."""
        user.last_active_at = datetime.utcnow()
        self.session.commit()
    
    def add_points(self, user: User, points: int) -> int:
        """Add balance points to user."""
        if points <= 0:
            raise ValueError("Points must be positive")
        
        user.balance_points += points
        self.session.commit()
        
        logger.info(f"Added {points} points to user {user.telegram_id}")
        return user.balance_points
    
    def activate_premium(
        self,
        user: User,
        days: Optional[int] = None
    ) -> datetime:
        """Activate premium subscription for user."""
        days = days or settings.premium_subscription_days
        
        # If already premium, extend from current expiry
        if user.is_premium_active:
            new_expiry = user.premium_until + timedelta(days=days)
        else:
            new_expiry = datetime.utcnow() + timedelta(days=days)
        
        user.is_premium = True
        user.premium_until = new_expiry
        self.session.commit()
        
        logger.info(f"Activated premium for user {user.telegram_id} until {new_expiry}")
        return new_expiry
    
    def check_premium_status(self, user: User) -> bool:
        """Check and update premium status."""
        if user.is_premium and user.premium_until:
            if datetime.utcnow() >= user.premium_until:
                user.is_premium = False
                self.session.commit()
                logger.info(f"Premium expired for user {user.telegram_id}")
                return False
        
        return user.is_premium_active
    
    def ban_user(self, user: User, reason: str, admin_id: int):
        """Ban a user."""
        user.is_banned = True
        user.ban_reason = reason
        self.session.commit()
        
        logger.warning(f"User {user.telegram_id} banned by admin {admin_id}: {reason}")
    
    def unban_user(self, user: User, admin_id: int):
        """Unban a user."""
        user.is_banned = False
        user.ban_reason = None
        self.session.commit()
        
        logger.info(f"User {user.telegram_id} unbanned by admin {admin_id}")
    
    def increment_debates(self, user: User):
        """Increment user's debate participation count."""
        user.debates_participated += 1
        self.session.commit()
    
    def increment_submissions(self, user: User):
        """Increment user's submission count."""
        user.submissions_made += 1
        self.session.commit()
    
    def get_leaderboard(self, limit: int = 10) -> List[User]:
        """Get top users by balance points."""
        return self.session.query(User).filter(
            User.is_banned == False
        ).order_by(
            User.balance_points.desc()
        ).limit(limit).all()
    
    def get_active_users(self, days: int = 7) -> List[User]:
        """Get users active within specified days."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        return self.session.query(User).filter(
            User.last_active_at >= cutoff,
            User.is_banned == False
        ).all()
    
    def get_premium_users(self) -> List[User]:
        """Get all active premium users."""
        return self.session.query(User).filter(
            User.is_premium == True,
            User.premium_until > datetime.utcnow()
        ).all()
    
    def get_stats(self) -> dict:
        """Get overall user statistics."""
        total_users = self.session.query(func.count(User.id)).scalar()
        premium_users = self.session.query(func.count(User.id)).filter(
            User.is_premium == True,
            User.premium_until > datetime.utcnow()
        ).scalar()
        banned_users = self.session.query(func.count(User.id)).filter(
            User.is_banned == True
        ).scalar()
        
        return {
            "total_users": total_users or 0,
            "premium_users": premium_users or 0,
            "banned_users": banned_users or 0,
            "free_users": (total_users or 0) - (premium_users or 0),
        }
