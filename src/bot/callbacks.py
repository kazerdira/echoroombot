"""Callback query handlers for inline keyboard buttons."""
from telegram import Update
from telegram.ext import ContextTypes
from loguru import logger

from src.database.connection import db
from src.services.user_service import UserService
from src.services.debate_service import DebateService
from src.bot.handlers import BotHandlers
from src.bot.additional_handlers import AdditionalHandlers


class CallbackHandlers:
    """Handlers for inline keyboard button callbacks."""
    
    @staticmethod
    async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Main callback query router."""
        query = update.callback_query
        await query.answer()
        
        callback_data = query.data
        
        # Route to appropriate handler
        if callback_data == "daily_challenge":
            await CallbackHandlers.daily_challenge_callback(update, context)
        elif callback_data == "profile":
            await CallbackHandlers.profile_callback(update, context)
        elif callback_data == "topics":
            await CallbackHandlers.topics_callback(update, context)
        elif callback_data == "help":
            await CallbackHandlers.help_callback(update, context)
        elif callback_data == "premium":
            await CallbackHandlers.premium_callback(update, context)
        elif callback_data == "leaderboard":
            await CallbackHandlers.leaderboard_callback(update, context)
        elif callback_data == "new_debate":
            await CallbackHandlers.new_debate_callback(update, context)
        elif callback_data.startswith("skip_counter_"):
            await CallbackHandlers.skip_counter_callback(update, context)
        elif callback_data == "end_debate":
            await CallbackHandlers.end_debate_callback(update, context)
        elif callback_data == "subscribe_premium":
            await CallbackHandlers.subscribe_premium_callback(update, context)
        elif callback_data == "my_submissions":
            await CallbackHandlers.my_submissions_callback(update, context)
        elif callback_data == "history":
            await CallbackHandlers.history_callback(update, context)
        else:
            await query.edit_message_text("⚠️ Unknown action")
    
    @staticmethod
    async def daily_challenge_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle daily challenge button."""
        query = update.callback_query
        user = query.from_user
        
        with db.session_scope() as session:
            user_service = UserService(session)
            debate_service = DebateService(session)
            
            try:
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                
                challenge_topic = debate_service.get_daily_challenge()
                
                if not challenge_topic:
                    await query.edit_message_text(
                        "❌ No daily challenge available yet.\n"
                        "Check back later!"
                    )
                    return
                
                debate, counters = debate_service.participate_in_daily_challenge(db_user)
                
                context.user_data["active_debate_id"] = debate.id
                context.user_data["debate_counter_index"] = 0
                context.user_data["debate_counters"] = [c.id for c in counters]
                
                await query.message.reply_text(
                    f"🎯 **Daily Challenge: {challenge_topic.name}**\n\n"
                    "Get ready to challenge your views!",
                    parse_mode="Markdown"
                )
                
                # Send first counter
                await BotHandlers._send_counter(
                    update, context, counters[0], 0, len(counters)
                )
                
            except Exception as e:
                logger.error(f"Error starting daily challenge: {e}")
                await query.edit_message_text("❌ Error starting challenge.")
    
    @staticmethod
    async def profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle profile button."""
        query = update.callback_query
        user = query.from_user
        
        with db.session_scope() as session:
            user_service = UserService(session)
            
            try:
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                
                profile_msg = (
                    f"👤 **Your Profile**\n\n"
                    f"**Name:** {user.first_name or 'Unknown'}\n"
                    f"**Username:** @{user.username or 'None'}\n"
                    f"**Status:** {'Premium 💎' if db_user.is_premium_active else 'Free'}\n\n"
                    f"**📊 Statistics:**\n"
                    f"• Balance Points: **{db_user.balance_points}**\n"
                    f"• Debates Participated: **{db_user.debates_participated}**\n"
                    f"• Submissions Made: **{db_user.submissions_made}**\n"
                    f"• Member Since: **{db_user.created_at.strftime('%Y-%m-%d')}**\n"
                )
                
                if db_user.is_premium_active:
                    profile_msg += f"\n💎 Premium until: **{db_user.premium_until.strftime('%Y-%m-%d')}**"
                
                await query.edit_message_text(profile_msg, parse_mode="Markdown")
                
            except Exception as e:
                logger.error(f"Error showing profile: {e}")
                await query.edit_message_text("❌ Error loading profile")
    
    @staticmethod
    async def topics_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle topics button."""
        query = update.callback_query
        
        with db.session_scope() as session:
            debate_service = DebateService(session)
            
            try:
                topics = debate_service.topic_repo.get_popular_topics(limit=10)
                
                if not topics:
                    await query.edit_message_text(
                        "📚 **No Topics Yet**\n\n"
                        "Be the first to add counter-arguments!\n"
                        "Use `/submit <topic> <pro/anti> <argument>`"
                    )
                    return
                
                topics_msg = "📚 **Popular Topics**\n\n"
                for i, topic in enumerate(topics, 1):
                    total_counters = topic.pro_count + topic.anti_count
                    topics_msg += (
                        f"{i}. **{topic.name}**\n"
                        f"   💬 {total_counters} arguments • 🎯 {topic.debate_count} debates\n\n"
                    )
                
                topics_msg += "\nStart a debate: `/debate <topic name>`"
                
                await query.edit_message_text(topics_msg, parse_mode="Markdown")
                
            except Exception as e:
                logger.error(f"Error loading topics: {e}")
                await query.edit_message_text("❌ Error loading topics")
    
    @staticmethod
    async def help_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle help button."""
        query = update.callback_query
        
        help_msg = (
            "ℹ️ **Echo Chamber Buster Help**\n\n"
            "**🎯 Commands:**\n"
            "• `/start` - Welcome message\n"
            "• `/debate <topic>` - Start a debate\n"
            "• `/submit <topic> <pro/anti> <argument>` - Add counter-argument\n"
            "• `/challenge` - Join daily challenge\n"
            "• `/topics` - Browse topics\n"
            "• `/profile` - Your stats\n"
            "• `/leaderboard` - Top contributors\n"
            "• `/premium` - Upgrade account\n"
            "• `/help` - Show this help\n\n"
            "**🎮 How to Play:**\n"
            "1. Start a debate on any topic\n"
            "2. Respond thoughtfully to counter-arguments\n"
            "3. Earn points for quality engagement\n"
            "4. Submit your own arguments to help others\n\n"
            "**💎 Premium Benefits:**\n"
            "• Unlimited debates & submissions\n"
            "• Auto-approved submissions\n"
            "• No rate limits\n"
            "• Premium badge\n\n"
            "**📊 Points System:**\n"
            "• +5 points per response (10+ words)\n"
            "• +5 bonus for 50+ word responses\n"
            "• +10 bonus for 100+ word responses\n"
            "• +20 completion bonus\n"
        )
        
        await query.edit_message_text(help_msg, parse_mode="Markdown")
    
    @staticmethod
    async def premium_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle premium button."""
        query = update.callback_query
        user = query.from_user
        
        with db.session_scope() as session:
            user_service = UserService(session)
            
            try:
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                
                if db_user.is_premium_active:
                    await query.edit_message_text(
                        f"💎 **You're Already Premium!**\n\n"
                        f"Premium until: **{db_user.premium_until.strftime('%Y-%m-%d')}**\n\n"
                        "Enjoy unlimited access to all features!"
                    )
                    return
                
                from src.config import settings
                
                premium_msg = (
                    "💎 **Upgrade to Premium**\n\n"
                    f"**Price:** ${settings.premium_price_usd}/{settings.premium_subscription_days} days\n\n"
                    "**Premium Benefits:**\n"
                    "✅ Unlimited debates (vs 10/day free)\n"
                    "✅ Unlimited submissions (vs 5/day free)\n"
                    "✅ Auto-approved submissions\n"
                    "✅ No rate limits\n"
                    "✅ Premium badge 💎\n"
                    "✅ Priority support\n\n"
                    "Payment integration coming soon!\n"
                    "Contact admin for early access."
                )
                
                await query.edit_message_text(premium_msg, parse_mode="Markdown")
                
            except Exception as e:
                logger.error(f"Error showing premium: {e}")
                await query.edit_message_text("❌ Error loading premium info")
    
    @staticmethod
    async def leaderboard_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle leaderboard button."""
        query = update.callback_query
        
        with db.session_scope() as session:
            user_service = UserService(session)
            
            try:
                top_users = user_service.user_repo.get_top_users(limit=10)
                
                if not top_users:
                    await query.edit_message_text(
                        "🏆 **Leaderboard**\n\n"
                        "No users yet! Be the first to earn points!"
                    )
                    return
                
                leaderboard_msg = "🏆 **Top Contributors**\n\n"
                
                medals = ["🥇", "🥈", "🥉"]
                for i, user in enumerate(top_users, 1):
                    medal = medals[i-1] if i <= 3 else f"{i}."
                    premium_badge = " 💎" if user.is_premium_active else ""
                    username = f"@{user.username}" if user.username else user.first_name or "Anonymous"
                    
                    leaderboard_msg += (
                        f"{medal} **{username}**{premium_badge}\n"
                        f"   {user.balance_points} points • {user.debates_participated} debates\n\n"
                    )
                
                await query.edit_message_text(leaderboard_msg, parse_mode="Markdown")
                
            except Exception as e:
                logger.error(f"Error loading leaderboard: {e}")
                await query.edit_message_text("❌ Error loading leaderboard")
    
    @staticmethod
    async def new_debate_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle new debate button."""
        query = update.callback_query
        
        await query.message.reply_text(
            "🎯 **Start a New Debate**\n\n"
            "Type: `/debate <topic>`\n\n"
            "**Examples:**\n"
            "• `/debate climate change`\n"
            "• `/debate artificial intelligence`\n"
            "• `/debate universal basic income`\n\n"
            "Or browse topics with `/topics`",
            parse_mode="Markdown"
        )
    
    @staticmethod
    async def skip_counter_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle skip counter button."""
        query = update.callback_query
        user = query.from_user
        
        if "active_debate_id" not in context.user_data:
            await query.edit_message_text("⚠️ No active debate found.")
            return
        
        counter_index = context.user_data.get("debate_counter_index", 0)
        counter_ids = context.user_data.get("debate_counters", [])
        
        # Move to next counter
        counter_index += 1
        context.user_data["debate_counter_index"] = counter_index
        
        with db.session_scope() as session:
            debate_service = DebateService(session)
            user_service = UserService(session)
            
            try:
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                debate = debate_service.debate_repo.get_by_id(
                    context.user_data["active_debate_id"]
                )
                
                if counter_index >= len(counter_ids):
                    # Debate complete
                    await BotHandlers._complete_debate(
                        update, context, debate, db_user, debate_service
                    )
                else:
                    # Send next counter
                    counter = debate_service.counter_repo.get_by_id(counter_ids[counter_index])
                    await query.message.reply_text("⏭️ Skipped to next counter...")
                    await BotHandlers._send_counter(
                        update, context, counter, counter_index, len(counter_ids)
                    )
                
            except Exception as e:
                logger.error(f"Error skipping counter: {e}")
                await query.message.reply_text("❌ Error processing skip.")
    
    @staticmethod
    async def end_debate_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle end debate button."""
        query = update.callback_query
        user = query.from_user
        
        if "active_debate_id" not in context.user_data:
            await query.edit_message_text("⚠️ No active debate found.")
            return
        
        with db.session_scope() as session:
            user_service = UserService(session)
            debate_service = DebateService(session)
            
            try:
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                debate = debate_service.debate_repo.get_by_id(
                    context.user_data["active_debate_id"]
                )
                
                # Complete debate early
                await BotHandlers._complete_debate(
                    update, context, debate, db_user, debate_service
                )
                
            except Exception as e:
                logger.error(f"Error ending debate: {e}")
                await query.message.reply_text("❌ Error ending debate.")
    
    @staticmethod
    async def subscribe_premium_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle premium subscription button."""
        query = update.callback_query
        user = query.from_user
        
        from src.config import settings
        from telegram import LabeledPrice
        
        if not settings.telegram_payment_provider_token:
            await query.message.reply_text(
                "⚠️ Payment system is not configured yet.\n"
                "Please contact an admin for manual premium activation."
            )
            return
        
        try:
            # Create invoice
            await query.message.reply_invoice(
                title="Echo Chamber Buster Premium",
                description=(
                    f"Premium subscription for {settings.premium_subscription_days} days. "
                    "Unlimited debates, auto-approved submissions, and more!"
                ),
                payload=f"premium_sub_{user.id}",
                provider_token=settings.telegram_payment_provider_token,
                currency=settings.premium_currency,
                prices=[
                    LabeledPrice(
                        "Premium Subscription",
                        int(settings.premium_price_usd * 100)  # Convert to cents
                    )
                ],
                start_parameter="premium-subscription",
            )
            
        except Exception as e:
            logger.error(f"Error creating invoice: {e}")
            await query.message.reply_text(
                "❌ Error processing payment. Please try again later."
            )
    
    @staticmethod
    async def my_submissions_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle my submissions button."""
        query = update.callback_query
        user = query.from_user
        
        with db.session_scope() as session:
            user_service = UserService(session)
            debate_service = DebateService(session)
            
            try:
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                submissions = debate_service.counter_repo.get_user_submissions(db_user, limit=10)
                
                if not submissions:
                    await query.message.reply_text(
                        "📝 You haven't made any submissions yet.\n\n"
                        "Submit your first counter-argument with:\n"
                        "`/submit <topic> <pro/anti> <argument>`",
                        parse_mode="Markdown"
                    )
                    return
                
                msg = "**✍️ Your Recent Submissions**\n\n"
                
                for sub in submissions:
                    topic = debate_service.topic_repo.get_by_id(sub.topic_id)
                    status_emoji = {
                        "approved": "✅",
                        "pending": "⏳",
                        "rejected": "❌"
                    }
                    
                    msg += (
                        f"{status_emoji.get(sub.status.value, '•')} **{topic.name}** "
                        f"({sub.side.value})\n"
                        f"   Status: {sub.status.value.title()}\n"
                        f"   Votes: 👍 {sub.upvotes} | 👎 {sub.downvotes}\n\n"
                    )
                
                await query.message.reply_text(msg, parse_mode="Markdown")
                
            except Exception as e:
                logger.error(f"Error showing submissions: {e}")
                await query.message.reply_text("❌ Error loading submissions.")
    
    @staticmethod
    async def history_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle debate history button."""
        query = update.callback_query
        user = query.from_user
        
        with db.session_scope() as session:
            user_service = UserService(session)
            debate_service = DebateService(session)
            
            try:
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                history = debate_service.get_debate_history(db_user, limit=10)
                
                if not history:
                    await query.message.reply_text(
                        "📜 No debate history yet.\n\n"
                        "Start your first debate with `/debate <topic>`!",
                        parse_mode="Markdown"
                    )
                    return
                
                msg = "**📜 Your Debate History**\n\n"
                
                for debate in history:
                    from datetime import datetime
                    started = datetime.fromisoformat(debate["started_at"])
                    
                    msg += (
                        f"**{debate['topic']}**\n"
                        f"   Date: {started.strftime('%b %d, %Y')}\n"
                        f"   Score: {debate['engagement_score']:.1f}/100\n"
                        f"   Points: +{debate['points_awarded']}\n\n"
                    )
                
                await query.message.reply_text(msg, parse_mode="Markdown")
                
            except Exception as e:
                logger.error(f"Error showing history: {e}")
                await query.message.reply_text("❌ Error loading history.")
