"""Unit tests for bot handlers."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from telegram import Update, Message, User as TgUser, CallbackQuery

from src.bot.handlers import BotHandlers
from src.bot.additional_handlers import AdditionalHandlers
from src.bot.callbacks import CallbackHandlers


class TestBotHandlers:
    """Tests for main bot command handlers."""
    
    @pytest.mark.asyncio
    async def test_start_command_new_user(self, session, mock_telegram_update, mock_telegram_context, mock_db_connection):
        """Test /start command for new user."""
        mock_telegram_update.message.reply_text = AsyncMock()
        
        await BotHandlers.start(mock_telegram_update, mock_telegram_context)
        
        # Verify welcome message was sent
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        assert "Welcome" in call_args[0][0] or "welcome" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_start_command_existing_user(self, session, sample_user, mock_telegram_update, mock_telegram_context, mock_db_connection):
        """Test /start command for existing user."""
        mock_telegram_update.effective_user.id = sample_user.telegram_id
        mock_telegram_update.message.reply_text = AsyncMock()
        
        await BotHandlers.start(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should show stats for returning user
        assert "Welcome back" in call_args[0][0] or "stats" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_help_command(self, session, mock_telegram_update, mock_telegram_context):
        """Test /help command."""
        mock_telegram_update.message.reply_text = AsyncMock()
        
        await BotHandlers.help_command(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should contain command information
        assert "/debate" in call_args[0][0]
        assert "/submit" in call_args[0][0]
    
    @pytest.mark.asyncio
    async def test_debate_command_no_topic(self, session, mock_telegram_update, mock_telegram_context):
        """Test /debate command without topic argument."""
        mock_telegram_update.message.reply_text = AsyncMock()
        mock_telegram_context.args = []
        
        await BotHandlers.debate(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should show usage instructions
        assert "Usage" in call_args[0][0] or "usage" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_debate_command_with_topic(self, session, sample_user, sample_topic, sample_counters, mock_telegram_update, mock_telegram_context, mock_db_connection):
        """Test /debate command with valid topic."""
        mock_telegram_update.effective_user.id = sample_user.telegram_id
        mock_telegram_update.message.reply_text = AsyncMock()
        mock_telegram_context.args = [sample_topic.name]
        
        await BotHandlers.debate(mock_telegram_update, mock_telegram_context)
        
        # Should have sent debate started message
        assert mock_telegram_update.message.reply_text.called
    
    @pytest.mark.asyncio
    async def test_error_handler(self, mock_telegram_update, mock_telegram_context):
        """Test error handler."""
        mock_telegram_update.effective_message.reply_text = AsyncMock()
        mock_telegram_context.error = Exception("Test error")
        
        await BotHandlers.error_handler(mock_telegram_update, mock_telegram_context)
        
        # Should send error message to user
        mock_telegram_update.effective_message.reply_text.assert_called_once()
        call_args = mock_telegram_update.effective_message.reply_text.call_args
        
        assert "error" in call_args[0][0].lower()


class TestAdditionalHandlers:
    """Tests for additional command handlers."""
    
    @pytest.mark.asyncio
    async def test_profile_command(self, session, sample_user, mock_telegram_update, mock_telegram_context, mock_db_connection):
        """Test /profile command."""
        mock_telegram_update.effective_user.id = sample_user.telegram_id
        mock_telegram_update.message.reply_text = AsyncMock()
        
        await AdditionalHandlers.profile(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should show user stats
        assert "Profile" in call_args[0][0] or "profile" in call_args[0][0].lower()
        assert str(sample_user.balance_points) in call_args[0][0]
    
    @pytest.mark.asyncio
    async def test_leaderboard_command(self, session, sample_user, premium_user, admin_user, mock_telegram_update, mock_telegram_context, mock_db_connection):
        """Test /leaderboard command."""
        mock_telegram_update.message.reply_text = AsyncMock()
        
        await AdditionalHandlers.leaderboard(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should show top users
        assert "Leaderboard" in call_args[0][0] or "leaderboard" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_topics_command_with_topics(self, session, sample_topics, mock_telegram_update, mock_telegram_context, mock_db_connection):
        """Test /topics command when topics exist."""
        mock_telegram_update.message.reply_text = AsyncMock()
        
        await AdditionalHandlers.topics(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should list topics
        assert "Topics" in call_args[0][0] or "topics" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_topics_command_empty(self, session, mock_telegram_update, mock_telegram_context, mock_db_connection):
        """Test /topics command when no topics exist."""
        mock_telegram_update.message.reply_text = AsyncMock()
        
        await AdditionalHandlers.topics(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should show empty message
        assert "no topics" in call_args[0][0].lower() or "empty" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_premium_command_free_user(self, session, sample_user, mock_telegram_update, mock_telegram_context, mock_db_connection):
        """Test /premium command for free user."""
        mock_telegram_update.effective_user.id = sample_user.telegram_id
        mock_telegram_update.message.reply_text = AsyncMock()
        
        await AdditionalHandlers.premium(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should show premium benefits
        assert "Premium" in call_args[0][0] or "premium" in call_args[0][0].lower()
        assert "unlimited" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_premium_command_premium_user(self, session, premium_user, mock_telegram_update, mock_telegram_context, mock_db_connection):
        """Test /premium command for premium user."""
        mock_telegram_update.effective_user.id = premium_user.telegram_id
        mock_telegram_update.message.reply_text = AsyncMock()
        
        await AdditionalHandlers.premium(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should show already premium message
        assert "already" in call_args[0][0].lower() or "active" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_submit_command_no_args(self, session, mock_telegram_update, mock_telegram_context):
        """Test /submit command without arguments."""
        mock_telegram_update.message.reply_text = AsyncMock()
        mock_telegram_context.args = []
        
        await AdditionalHandlers.submit(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should show usage
        assert "Usage" in call_args[0][0] or "usage" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_submit_command_valid(self, session, sample_user, mock_telegram_update, mock_telegram_context, mock_db_connection):
        """Test /submit command with valid arguments."""
        mock_telegram_update.effective_user.id = sample_user.telegram_id
        mock_telegram_update.message.reply_text = AsyncMock()
        mock_telegram_context.args = [
            "climate", "change", "pro",
            "Global", "warming", "is", "real", "according", "to", "scientific", "consensus"
        ]
        
        await AdditionalHandlers.submit(mock_telegram_update, mock_telegram_context)
        
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        # Should confirm submission
        assert "submitted" in call_args[0][0].lower() or "success" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_submit_command_rate_limited(self, session, sample_user, mock_telegram_update, mock_telegram_context, mock_db_connection, mock_settings):
        """Test /submit command when rate limited."""
        mock_telegram_update.effective_user.id = sample_user.telegram_id
        mock_telegram_update.message.reply_text = AsyncMock()
        mock_telegram_context.args = ["topic", "pro", "argument", "text", "here"]
        
        # Exhaust rate limit
        from src.services.user_service import UserService
        user_service = UserService(session)
        for _ in range(5):
            user_service.record_action(sample_user, "submission")
        
        await AdditionalHandlers.submit(mock_telegram_update, mock_telegram_context)
        
        # Should show rate limit error
        mock_telegram_update.message.reply_text.assert_called_once()
        call_args = mock_telegram_update.message.reply_text.call_args
        
        assert "limit" in call_args[0][0].lower()


class TestCallbackHandlers:
    """Tests for inline keyboard callback handlers."""
    
    @pytest.mark.asyncio
    async def test_profile_callback(self, session, sample_user, mock_telegram_context, mock_db_connection):
        """Test profile button callback."""
        # Create mock callback query
        query = MagicMock(spec=CallbackQuery)
        query.from_user = MagicMock(spec=TgUser)
        query.from_user.id = sample_user.telegram_id
        query.data = "profile"
        query.answer = AsyncMock()
        query.edit_message_text = AsyncMock()
        
        update = MagicMock(spec=Update)
        update.callback_query = query
        
        await CallbackHandlers.profile_callback(update, mock_telegram_context)
        
        # Should answer the callback
        query.answer.assert_called_once()
        query.edit_message_text.assert_called_once()
        
        call_args = query.edit_message_text.call_args
        assert "Profile" in call_args[0][0] or str(sample_user.balance_points) in call_args[0][0]
    
    @pytest.mark.asyncio
    async def test_help_callback(self, session, mock_telegram_context):
        """Test help button callback."""
        query = MagicMock(spec=CallbackQuery)
        query.data = "help"
        query.answer = AsyncMock()
        query.edit_message_text = AsyncMock()
        
        update = MagicMock(spec=Update)
        update.callback_query = query
        
        await CallbackHandlers.help_callback(update, mock_telegram_context)
        
        query.answer.assert_called_once()
        query.edit_message_text.assert_called_once()
        
        call_args = query.edit_message_text.call_args
        assert "/debate" in call_args[0][0]
    
    @pytest.mark.asyncio
    async def test_topics_callback(self, session, sample_topics, mock_telegram_context, mock_db_connection):
        """Test topics button callback."""
        query = MagicMock(spec=CallbackQuery)
        query.data = "topics"
        query.answer = AsyncMock()
        query.edit_message_text = AsyncMock()
        
        update = MagicMock(spec=Update)
        update.callback_query = query
        
        await CallbackHandlers.topics_callback(update, mock_telegram_context)
        
        query.answer.assert_called_once()
        query.edit_message_text.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_premium_callback_free_user(self, session, sample_user, mock_telegram_context, mock_db_connection):
        """Test premium button callback for free user."""
        query = MagicMock(spec=CallbackQuery)
        query.from_user = MagicMock(spec=TgUser)
        query.from_user.id = sample_user.telegram_id
        query.data = "premium"
        query.answer = AsyncMock()
        query.edit_message_text = AsyncMock()
        
        update = MagicMock(spec=Update)
        update.callback_query = query
        
        await CallbackHandlers.premium_callback(update, mock_telegram_context)
        
        query.answer.assert_called_once()
        query.edit_message_text.assert_called_once()
        
        call_args = query.edit_message_text.call_args
        assert "Premium" in call_args[0][0] or "upgrade" in call_args[0][0].lower()
    
    @pytest.mark.asyncio
    async def test_leaderboard_callback(self, session, sample_user, premium_user, mock_telegram_context, mock_db_connection):
        """Test leaderboard button callback."""
        query = MagicMock(spec=CallbackQuery)
        query.data = "leaderboard"
        query.answer = AsyncMock()
        query.edit_message_text = AsyncMock()
        
        update = MagicMock(spec=Update)
        update.callback_query = query
        
        await CallbackHandlers.leaderboard_callback(update, mock_telegram_context)
        
        query.answer.assert_called_once()
        query.edit_message_text.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_callback_router(self, session, mock_telegram_context):
        """Test callback query router."""
        query = MagicMock(spec=CallbackQuery)
        query.data = "help"
        query.answer = AsyncMock()
        query.edit_message_text = AsyncMock()
        
        update = MagicMock(spec=Update)
        update.callback_query = query
        
        await CallbackHandlers.handle_callback(update, mock_telegram_context)
        
        # Should have routed to appropriate handler
        query.answer.assert_called()


class TestBotHandlersIntegration:
    """Integration tests for bot handlers."""
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_full_user_journey(self, session, mock_telegram_update, mock_telegram_context, mock_db_connection, sample_topic, sample_counters):
        """Test complete user journey through bot commands."""
        mock_telegram_update.message.reply_text = AsyncMock()
        
        # 1. User starts bot
        await BotHandlers.start(mock_telegram_update, mock_telegram_context)
        assert mock_telegram_update.message.reply_text.called
        
        # 2. User checks profile
        await AdditionalHandlers.profile(mock_telegram_update, mock_telegram_context)
        assert mock_telegram_update.message.reply_text.called
        
        # 3. User views topics
        await AdditionalHandlers.topics(mock_telegram_update, mock_telegram_context)
        assert mock_telegram_update.message.reply_text.called
        
        # 4. User starts a debate
        mock_telegram_context.args = [sample_topic.name]
        await BotHandlers.debate(mock_telegram_update, mock_telegram_context)
        assert mock_telegram_update.message.reply_text.called
