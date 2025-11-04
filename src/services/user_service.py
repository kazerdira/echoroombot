"""User service layer for business logic."""
from typing import Optional, Tuple
from datetime import datetime

from loguru import logger
from sqlalchemy.orm import Session

from src.database.models import User
from src.database.repositories.user_repository import UserRepository
from src.database.repositories.debate_repository import RateLimitRepository
from src.config import settings


class UserService:
    """Business logic for user operations."""
    
    def __init__(self, session: Session):
        """Initialize service with database session."""
        self.session = session
        self.user_repo = UserRepository(session)
        self.rate_limit_repo = RateLimitRepository(session)
    
    def register_or_login(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
    ) -> Tuple[User, bool]:
        """
        Register new user or login existing user.
        Returns (user, is_new).
        """
        user, is_new = self.user_repo.get_or_create(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name,
            last_name=last_name,
        )
        
        if not is_new:
            self.user_repo.update_activity(user)
        
        # Check if banned
        if user.is_banned:
            logger.warning(f"Banned user attempted access: {telegram_id}")
            raise PermissionError(f"Account banned: {user.ban_reason or 'No reason provided'}")
        
        # Check premium status
        if user.is_premium:
            self.user_repo.check_premium_status(user)
        
        return user, is_new
    
    def award_points(
        self,
        user: User,
        points: int,
        reason: str
    ) -> int:
        """Award points to user with logging."""
        new_balance = self.user_repo.add_points(user, points)
        logger.info(f"Awarded {points} points to {user.telegram_id} for {reason}")
        return new_balance
    
    def can_perform_action(
        self,
        user: User,
        action_type: str
    ) -> Tuple[bool, str]:
        """
        Check if user can perform an action based on rate limits.
        Returns (allowed, message).
        """
        # Premium users bypass rate limits
        if user.is_premium_active:
            return True, "Premium user"
        
        # Determine limit based on action type
        if action_type == "debate":
            limit = settings.rate_limit_debates_per_day
        elif action_type == "submission":
            limit = settings.rate_limit_submissions_per_day
        else:
            return True, "Unknown action type"
        
        is_allowed, remaining = self.rate_limit_repo.check_limit(
            user, action_type, limit
        )
        
        if is_allowed:
            return True, f"{remaining} remaining today"
        else:
            return False, f"Daily limit reached ({limit} per day). Upgrade to premium for unlimited access!"
    
    def record_action(self, user: User, action_type: str):
        """Record that user performed an action."""
        if not user.is_premium_active:
            self.rate_limit_repo.increment(user, action_type)
    
    def get_user_profile(self, user: User) -> dict:
        """Get comprehensive user profile."""
        from src.database.repositories.debate_repository import DebateRepository
        
        debate_repo = DebateRepository(self.session)
        debate_stats = debate_repo.get_stats(user)
        
        return {
            "telegram_id": user.telegram_id,
            "username": user.username,
            "balance_points": user.balance_points,
            "is_premium": user.is_premium_active,
            "premium_until": user.premium_until.isoformat() if user.premium_until else None,
            "debates_participated": user.debates_participated,
            "submissions_made": user.submissions_made,
            "debate_stats": debate_stats,
            "member_since": user.created_at.isoformat(),
            "last_active": user.last_active_at.isoformat(),
        }
    
    def activate_premium_subscription(
        self,
        user: User,
        days: Optional[int] = None
    ) -> datetime:
        """Activate premium subscription."""
        premium_until = self.user_repo.activate_premium(user, days)
        
        # Reset rate limits
        self.rate_limit_repo.reset_user_limits(user)
        
        logger.info(f"Premium activated for user {user.telegram_id}")
        return premium_until
    
    def get_leaderboard(self, limit: int = 10) -> list:
        """Get formatted leaderboard."""
        users = self.user_repo.get_leaderboard(limit)
        
        return [
            {
                "rank": idx + 1,
                "username": user.username or f"User{user.telegram_id}",
                "points": user.balance_points,
                "debates": user.debates_participated,
                "is_premium": user.is_premium_active,
            }
            for idx, user in enumerate(users)
        ]
    
    def ban_user(
        self,
        user: User,
        admin: User,
        reason: str
    ):
        """Ban a user (admin only)."""
        if not admin.is_admin:
            raise PermissionError("Only admins can ban users")
        
        self.user_repo.ban_user(user, reason, admin.telegram_id)
    
    def unban_user(self, user: User, admin: User):
        """Unban a user (admin only)."""
        if not admin.is_admin:
            raise PermissionError("Only admins can unban users")
        
        self.user_repo.unban_user(user, admin.telegram_id)
    
    def get_platform_stats(self) -> dict:
        """Get overall platform statistics."""
        user_stats = self.user_repo.get_stats()
        
        from src.database.repositories.debate_repository import DebateRepository
        debate_repo = DebateRepository(self.session)
        debate_stats = debate_repo.get_stats()
        
        return {
            **user_stats,
            **debate_stats,
            "premium_conversion_rate": (
                (user_stats["premium_users"] / user_stats["total_users"] * 100)
                if user_stats["total_users"] > 0 else 0
            )
        }
