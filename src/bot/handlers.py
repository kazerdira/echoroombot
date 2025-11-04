"""Telegram bot handlers for Echo Chamber Buster."""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice
from telegram.ext import ContextTypes
from loguru import logger

from src.database.connection import db
from src.services.user_service import UserService
from src.services.debate_service import DebateService
from src.config import settings


class BotHandlers:
    """Main bot command and message handlers."""
    
    @staticmethod
    async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors in the bot."""
        logger.error(f"Error handling update {update}: {context.error}")
        
        if update and update.effective_message:
            await update.effective_message.reply_text(
                "❌ An error occurred processing your request. "
                "Please try again or contact support if the issue persists."
            )
    
    @staticmethod
    async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        user = update.effective_user
        
        with db.session_scope() as session:
            user_service = UserService(session)
            
            try:
                db_user, is_new = user_service.register_or_login(
                    telegram_id=user.id,
                    username=user.username,
                    first_name=user.first_name,
                    last_name=user.last_name,
                )
                
                if is_new:
                    welcome_msg = (
                        "🎉 Welcome to **Echo Chamber Buster**!\n\n"
                        "Challenge your views and break free from echo chambers. "
                        "This bot helps you engage with diverse perspectives through structured debates.\n\n"
                        "**How it works:**\n"
                        "1️⃣ Start a debate on any topic with `/debate <topic>`\n"
                        "2️⃣ Respond to counter-arguments thoughtfully\n"
                        "3️⃣ Earn balance points for quality engagement\n"
                        "4️⃣ Submit your own counter-arguments with `/submit`\n\n"
                        "**Available commands:**\n"
                        "• `/debate <topic>` - Start a debate\n"
                        "• `/submit <topic> <pro/anti> <argument>` - Add counter-argument\n"
                        "• `/challenge` - Join today's daily challenge\n"
                        "• `/topics` - Browse popular topics\n"
                        "• `/profile` - View your stats\n"
                        "• `/leaderboard` - See top contributors\n"
                        "• `/premium` - Upgrade to premium\n"
                        "• `/help` - Show detailed help\n\n"
                        f"🎁 You've been awarded **{db_user.balance_points} points** to get started!"
                    )
                else:
                    welcome_msg = (
                        f"👋 Welcome back, {user.first_name or 'there'}!\n\n"
                        f"**Your stats:**\n"
                        f"• Balance Points: **{db_user.balance_points}**\n"
                        f"• Debates: **{db_user.debates_participated}**\n"
                        f"• Submissions: **{db_user.submissions_made}**\n"
                        f"• Status: **{'Premium 💎' if db_user.is_premium_active else 'Free'}**\n\n"
                        "Ready to challenge your views? Type `/debate <topic>` to start!"
                    )
                
                # Add keyboard with quick actions
                keyboard = [
                    [
                        InlineKeyboardButton("🎯 Daily Challenge", callback_data="daily_challenge"),
                        InlineKeyboardButton("📊 My Profile", callback_data="profile"),
                    ],
                    [
                        InlineKeyboardButton("📚 Popular Topics", callback_data="topics"),
                        InlineKeyboardButton("ℹ️ Help", callback_data="help"),
                    ],
                ]
                
                if not db_user.is_premium_active:
                    keyboard.append([
                        InlineKeyboardButton("💎 Upgrade to Premium", callback_data="premium")
                    ])
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(
                    welcome_msg,
                    parse_mode="Markdown",
                    reply_markup=reply_markup
                )
                
            except PermissionError as e:
                await update.message.reply_text(f"🚫 {str(e)}")
    
    @staticmethod
    async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        help_text = (
            "**📖 Echo Chamber Buster - Help Guide**\n\n"
            "**Core Commands:**\n\n"
            "🎯 **Debates**\n"
            "• `/debate <topic>` - Start a debate on any topic\n"
            "  Example: `/debate climate change`\n"
            "• `/challenge` - Join today's daily challenge\n"
            "• `/history` - View your debate history\n\n"
            "✍️ **Contributions**\n"
            "• `/submit <topic> <pro/anti> <argument>` - Add counter-argument\n"
            "  Example: `/submit climate change pro Rising temperatures prove it's real`\n"
            "• `/mysubmissions` - View your submissions\n\n"
            "📊 **Stats & Info**\n"
            "• `/profile` - View your profile and stats\n"
            "• `/leaderboard` - See top contributors\n"
            "• `/topics` - Browse popular debate topics\n\n"
            "💎 **Premium**\n"
            "• `/premium` - View premium benefits and upgrade\n"
            "• Unlimited debates & submissions\n"
            "• Auto-approved submissions\n"
            "• Advanced bias analytics\n"
            "• Custom debate rooms\n\n"
            "**How Debates Work:**\n"
            "1. Choose a topic and start a debate\n"
            "2. Bot presents counter-arguments from both sides\n"
            "3. Respond thoughtfully (10+ words)\n"
            "4. Earn points for quality engagement\n"
            "5. Complete debates for bonus points\n\n"
            "**Point System:**\n"
            "• +5 points per thoughtful response (10+ words)\n"
            "• +5-10 bonus for longer responses (50-100+ words)\n"
            "• +20 points for completing a debate\n"
            "• +10 points for approved submissions\n\n"
            "**Rate Limits (Free Users):**\n"
            f"• {settings.rate_limit_debates_per_day} debates per day\n"
            f"• {settings.rate_limit_submissions_per_day} submissions per day\n"
            "• Premium users get unlimited access!\n\n"
            "Need more help? Contact an admin or visit our FAQ!"
        )
        
        keyboard = [
            [
                InlineKeyboardButton("🎯 Start Debate", callback_data="help_debate"),
                InlineKeyboardButton("✍️ Submit Counter", callback_data="help_submit"),
            ],
            [
                InlineKeyboardButton("💎 Go Premium", callback_data="premium"),
            ],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            help_text,
            parse_mode="Markdown",
            reply_markup=reply_markup
        )
    
    @staticmethod
    async def debate(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /debate command."""
        user = update.effective_user
        
        # Get topic from command args
        if not context.args:
            await update.message.reply_text(
                "❌ Please specify a topic!\n\n"
                "Usage: `/debate <topic>`\n"
                "Example: `/debate artificial intelligence`\n\n"
                "Or browse topics with `/topics`",
                parse_mode="Markdown"
            )
            return
        
        topic_name = " ".join(context.args)
        
        with db.session_scope() as session:
            user_service = UserService(session)
            debate_service = DebateService(session)
            
            try:
                # Get user
                db_user, _ = user_service.register_or_login(
                    telegram_id=user.id,
                    username=user.username,
                    first_name=user.first_name,
                    last_name=user.last_name,
                )
                
                # Start debate
                await update.message.reply_text("🔄 Preparing your debate...")
                
                debate, counters = debate_service.start_debate(
                    user=db_user,
                    topic_name=topic_name,
                    counter_count=5
                )
                
                # Store debate ID in context
                context.user_data["active_debate_id"] = debate.id
                context.user_data["debate_counter_index"] = 0
                context.user_data["debate_counters"] = [c.id for c in counters]
                
                # Send first counter
                await BotHandlers._send_counter(update, context, counters[0], 0, len(counters))
                
            except PermissionError as e:
                await update.message.reply_text(f"⚠️ {str(e)}")
            except ValueError as e:
                await update.message.reply_text(f"❌ {str(e)}")
            except Exception as e:
                logger.error(f"Error starting debate: {e}")
                await update.message.reply_text(
                    "❌ An error occurred starting the debate. Please try again."
                )
    
    @staticmethod
    async def _send_counter(
        update: Update,
        context: ContextTypes.DEFAULT_TYPE,
        counter,
        index: int,
        total: int
    ):
        """Send a counter-argument to the user."""
        from src.database.models import Side
        
        side_emoji = {
            Side.PRO: "✅",
            Side.ANTI: "❌",
            Side.NEUTRAL: "⚪",
        }
        
        msg = (
            f"**Counter-Argument {index + 1}/{total}**\n\n"
            f"{side_emoji.get(counter.side, '•')} **{counter.side.value.upper()}**\n\n"
            f"_{counter.snippet}_\n\n"
            "💭 What's your response? Share your thoughts!"
        )
        
        if counter.source_url:
            msg += f"\n\n📎 [Source]({counter.source_url})"
        
        keyboard = [
            [
                InlineKeyboardButton("⏭️ Skip", callback_data=f"skip_counter_{index}"),
                InlineKeyboardButton("🚫 End Debate", callback_data="end_debate"),
            ],
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            msg,
            parse_mode="Markdown",
            reply_markup=reply_markup
        )
    
    @staticmethod
    async def handle_response(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle user text responses during debate."""
        user = update.effective_user
        
        # Check if user has active debate
        if "active_debate_id" not in context.user_data:
            return  # Not in a debate, ignore
        
        debate_id = context.user_data["active_debate_id"]
        counter_index = context.user_data.get("debate_counter_index", 0)
        counter_ids = context.user_data.get("debate_counters", [])
        
        response_text = update.message.text
        
        with db.session_scope() as session:
            user_service = UserService(session)
            debate_service = DebateService(session)
            
            try:
                # Get user and debate
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                debate = debate_service.debate_repo.get_by_id(debate_id)
                
                if not debate:
                    context.user_data.clear()
                    return
                
                # Add response
                points = debate_service.add_debate_response(debate, db_user, response_text)
                
                # Send feedback
                if points > 0:
                    await update.message.reply_text(f"✅ Great response! +{points} points")
                else:
                    await update.message.reply_text(
                        "📝 Try to write at least 10 words for meaningful engagement!"
                    )
                
                # Move to next counter or complete debate
                counter_index += 1
                context.user_data["debate_counter_index"] = counter_index
                
                if counter_index >= len(counter_ids):
                    # Debate complete
                    await BotHandlers._complete_debate(update, context, debate, db_user, debate_service)
                else:
                    # Send next counter
                    counter = debate_service.counter_repo.get_by_id(counter_ids[counter_index])
                    await BotHandlers._send_counter(
                        update, context, counter, counter_index, len(counter_ids)
                    )
                
            except Exception as e:
                logger.error(f"Error handling response: {e}")
                await update.message.reply_text(
                    "❌ Error processing your response. Please try `/debate` again."
                )
    
    @staticmethod
    async def _complete_debate(update, context, debate, user, debate_service):
        """Complete the debate and show results."""
        try:
            total_points, stats = debate_service.complete_debate(debate, user)
            
            # Clear debate from context
            context.user_data.clear()
            
            result_msg = (
                "🎉 **Debate Complete!**\n\n"
                f"**Performance:**\n"
                f"• Responses: {stats['responses']}/{stats['counters_shown']}\n"
                f"• Completion: {stats['completion_rate']}%\n"
                f"• Engagement Score: {stats['engagement_score']}/100\n"
                f"• Duration: {stats['duration_seconds']}s\n\n"
                f"**Rewards:**\n"
                f"• Points Earned: **+{total_points}** 🎯\n"
                f"• New Balance: **{user.balance_points}** points\n\n"
                "Ready for another challenge? Try `/challenge` for today's topic!"
            )
            
            keyboard = [
                [
                    InlineKeyboardButton("🎯 Daily Challenge", callback_data="daily_challenge"),
                    InlineKeyboardButton("🔄 New Debate", callback_data="new_debate"),
                ],
                [
                    InlineKeyboardButton("📊 My Profile", callback_data="profile"),
                    InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard"),
                ],
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                result_msg,
                parse_mode="Markdown",
                reply_markup=reply_markup
            )
            
        except Exception as e:
            logger.error(f"Error completing debate: {e}")
            await update.message.reply_text(
                "❌ Error completing debate. Points may not have been awarded."
            )
