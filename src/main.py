"""Main bot application."""
import asyncio
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    PreCheckoutQueryHandler,
    filters,
)
from loguru import logger
import sys

from src.config import settings
from src.database.connection import init_database, close_database
from src.bot.handlers import BotHandlers
from src.bot.additional_handlers import AdditionalHandlers
from src.bot.callbacks import CallbackHandlers
from src.bot.payments import PaymentHandlers


class EchoChamberBot:
    """Main bot application class."""
    
    def __init__(self):
        """Initialize the bot application."""
        self.application = None
        self._setup_logging()
    
    def _setup_logging(self):
        """Configure logging."""
        logger.remove()  # Remove default handler
        
        # Add console handler
        logger.add(
            sys.stderr,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
            level=settings.log_level,
            colorize=True,
        )
        
        # Add file handler
        logger.add(
            "logs/bot_{time:YYYY-MM-DD}.log",
            rotation="00:00",
            retention="30 days",
            compression="zip",
            level=settings.log_level,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} - {message}",
        )
        
        logger.info("Logging configured")
    
    def _setup_handlers(self):
        """Register all command and message handlers."""
        logger.info("Setting up bot handlers")
        
        # Command handlers
        self.application.add_handler(CommandHandler("start", BotHandlers.start))
        self.application.add_handler(CommandHandler("help", BotHandlers.help_command))
        self.application.add_handler(CommandHandler("debate", BotHandlers.debate))
        self.application.add_handler(CommandHandler("submit", AdditionalHandlers.submit))
        self.application.add_handler(CommandHandler("profile", AdditionalHandlers.profile))
        self.application.add_handler(CommandHandler("leaderboard", AdditionalHandlers.leaderboard))
        self.application.add_handler(CommandHandler("topics", AdditionalHandlers.topics))
        self.application.add_handler(CommandHandler("premium", AdditionalHandlers.premium))
        self.application.add_handler(CommandHandler("challenge", AdditionalHandlers.challenge))
        
        # Callback query handler for inline buttons
        self.application.add_handler(
            CallbackQueryHandler(CallbackHandlers.handle_callback)
        )
        
        # Payment handlers
        self.application.add_handler(
            PreCheckoutQueryHandler(PaymentHandlers.precheckout_callback)
        )
        self.application.add_handler(
            MessageHandler(
                filters.SUCCESSFUL_PAYMENT,
                PaymentHandlers.successful_payment_callback
            )
        )
        
        # Message handler for debate responses (must be last)
        self.application.add_handler(
            MessageHandler(
                filters.TEXT & ~filters.COMMAND,
                BotHandlers.handle_response
            )
        )
        
        # Error handler
        self.application.add_error_handler(BotHandlers.error_handler)
        
        logger.info("Bot handlers configured")
    
    async def _post_init(self, application: Application):
        """Post-initialization hook."""
        logger.info("Bot post-initialization")
        
        # Initialize database
        init_database()
        
        # Set bot commands in Telegram
        from telegram import BotCommand
        
        commands = [
            BotCommand("start", "Start the bot and see your stats"),
            BotCommand("help", "Show help and available commands"),
            BotCommand("debate", "Start a debate on any topic"),
            BotCommand("challenge", "Join today's daily challenge"),
            BotCommand("submit", "Submit a counter-argument"),
            BotCommand("topics", "Browse popular debate topics"),
            BotCommand("profile", "View your profile and stats"),
            BotCommand("leaderboard", "See top contributors"),
            BotCommand("premium", "Upgrade to premium"),
        ]
        
        await application.bot.set_my_commands(commands)
        logger.info("Bot commands set in Telegram")
    
    async def _post_shutdown(self, application: Application):
        """Post-shutdown hook."""
        logger.info("Bot shutting down")
        close_database()
    
    def build(self):
        """Build the bot application."""
        logger.info(f"Building bot application (environment: {settings.environment})")
        
        # Create application
        self.application = (
            Application.builder()
            .token(settings.telegram_bot_token)
            .post_init(self._post_init)
            .post_shutdown(self._post_shutdown)
            .build()
        )
        
        # Setup handlers
        self._setup_handlers()
        
        logger.info("Bot application built successfully")
        return self.application
    
    def run(self):
        """Run the bot."""
        if not self.application:
            self.build()
        
        logger.info("Starting bot polling...")
        logger.info(f"Bot configured for environment: {settings.environment}")
        logger.info(f"Premium price: ${settings.premium_price_usd}")
        logger.info(f"Rate limits: {settings.rate_limit_debates_per_day} debates, {settings.rate_limit_submissions_per_day} submissions per day")
        
        # Run the bot
        self.application.run_polling(
            allowed_updates=["message", "callback_query", "pre_checkout_query"],
            drop_pending_updates=True,
        )


def main():
    """Main entry point."""
    try:
        bot = EchoChamberBot()
        bot.run()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.exception(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
