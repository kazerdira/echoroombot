"""Additional bot handlers for submissions, profile, premium, etc."""
import html
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice
from telegram.ext import ContextTypes
from loguru import logger

from src.database.connection import db
from src.services.user_service import UserService
from src.services.debate_service import DebateService
from src.config import settings


class AdditionalHandlers:
    """Additional command handlers."""
    
    @staticmethod
    async def submit(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /submit command for counter submissions."""
        user = update.effective_user
        
        if len(context.args) < 3:
            await update.message.reply_text(
                "❌ Invalid format!\n\n"
                "**Usage:** `/submit <topic> <pro/anti/neutral> <argument>`\n\n"
                "**Example:**\n"
                "`/submit climate change pro Global temperatures have risen 1.1°C since pre-industrial times`\n\n"
                "**Tips:**\n"
                f"• Argument must be {settings.min_snippet_length}-{settings.max_snippet_length} characters\n"
                "• Be factual and constructive\n"
                "• Include sources when possible\n"
                "• Premium users get auto-approval!",
                parse_mode="Markdown"
            )
            return
        
        # Parse arguments
        topic_name = context.args[0]
        side = context.args[1].lower()
        snippet = " ".join(context.args[2:])
        
        # Validate side
        if side not in ["pro", "anti", "neutral"]:
            await update.message.reply_text(
                f"❌ Invalid side: '{side}'\n"
                "Must be 'pro', 'anti', or 'neutral'"
            )
            return
        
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
                
                # Submit counter
                counter = debate_service.submit_counter(
                    user=db_user,
                    topic_name=topic_name,
                    side=side,
                    snippet=snippet,
                )
                
                # Escape HTML in user input
                safe_topic = html.escape(topic_name)
                safe_side = html.escape(side.upper())
                
                if counter.status.value == "approved":
                    msg = (
                        "✅ <b>Counter-Argument Approved!</b>\n\n"
                        f"<b>Topic:</b> {safe_topic}\n"
                        f"<b>Side:</b> {safe_side}\n\n"
                        "Your submission has been added to the debate pool. "
                        f"You've earned <b>10 points</b>!\n\n"
                        f"<b>New Balance:</b> {db_user.balance_points} points"
                    )
                else:
                    msg = (
                        "📝 <b>Submission Received!</b>\n\n"
                        f"<b>Topic:</b> {safe_topic}\n"
                        f"<b>Side:</b> {safe_side}\n"
                        f"<b>Status:</b> Pending Review\n\n"
                        "Your submission will be reviewed by the community. "
                        f"You've earned <b>5 points</b>!\n\n"
                        f"<b>New Balance:</b> {db_user.balance_points} points\n\n"
                        "💎 Premium users get instant approval!"
                    )
                
                keyboard = [
                    [
                        InlineKeyboardButton("➕ Submit Another", callback_data="submit_another"),
                        InlineKeyboardButton("📊 My Submissions", callback_data="my_submissions"),
                    ],
                ]
                
                if not db_user.is_premium_active:
                    keyboard.append([
                        InlineKeyboardButton("💎 Go Premium", callback_data="premium")
                    ])
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(
                    msg,
                    parse_mode="HTML",
                    reply_markup=reply_markup
                )
                
            except PermissionError as e:
                await update.message.reply_text(f"⚠️ {str(e)}")
            except ValueError as e:
                await update.message.reply_text(f"❌ {str(e)}")
            except Exception as e:
                logger.error(f"Error submitting counter: {e}")
                await update.message.reply_text(
                    "❌ An error occurred. Please check your submission and try again."
                )
    
    @staticmethod
    async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /profile command."""
        from datetime import datetime
        user = update.effective_user
        
        with db.session_scope() as session:
            user_service = UserService(session)
            
            try:
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                profile = user_service.get_user_profile(db_user)
                
                # Escape user name for HTML
                safe_name = html.escape(user.first_name or 'User')
                
                premium_status = "💎 Premium" if profile["is_premium"] else "Free"
                if profile["is_premium"] and profile["premium_until"]:
                    expiry = datetime.fromisoformat(profile["premium_until"])
                    premium_status += f" (until {expiry.strftime('%b %d, %Y')})"
                
                msg = (
                    f"<b>👤 Profile: {safe_name}</b>\n\n"
                    f"<b>Account Info:</b>\n"
                    f"• Status: {premium_status}\n"
                    f"• Balance Points: <b>{profile['balance_points']}</b> 🎯\n"
                    f"• Member Since: {datetime.fromisoformat(profile['member_since']).strftime('%b %Y')}\n\n"
                    f"<b>Activity:</b>\n"
                    f"• Debates: {profile['debates_participated']}\n"
                    f"• Submissions: {profile['submissions_made']}\n"
                    f"• Completion Rate: {profile['debate_stats']['completion_rate']:.1f}%\n"
                    f"• Avg Score: {profile['debate_stats']['average_score']:.1f}/100\n\n"
                )
                
                keyboard = [
                    [
                        InlineKeyboardButton("📜 History", callback_data="history"),
                        InlineKeyboardButton("✍️ My Submissions", callback_data="my_submissions"),
                    ],
                    [
                        InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard"),
                    ],
                ]
                
                if not profile["is_premium"]:
                    msg += (
                        "<b>💎 Upgrade to Premium:</b>\n"
                        "• Unlimited debates & submissions\n"
                        "• Auto-approved submissions\n"
                        "• Advanced analytics\n"
                        "• Priority support\n"
                    )
                    keyboard.append([
                        InlineKeyboardButton("💎 Upgrade Now", callback_data="premium")
                    ])
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(
                    msg,
                    parse_mode="HTML",
                    reply_markup=reply_markup
                )
                
            except Exception as e:
                logger.error(f"Error showing profile: {e}")
                await update.message.reply_text("❌ Error loading profile.")
    
    @staticmethod
    async def leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /leaderboard command."""
        with db.session_scope() as session:
            user_service = UserService(session)
            
            try:
                leaders = user_service.get_leaderboard(limit=10)
                
                if not leaders:
                    await update.message.reply_text(
                        "📊 No leaderboard data yet. Be the first to earn points!"
                    )
                    return
                
                msg = "**🏆 Top Contributors**\n\n"
                
                medal_emojis = ["🥇", "🥈", "🥉"]
                
                for leader in leaders:
                    rank = leader["rank"]
                    emoji = medal_emojis[rank - 1] if rank <= 3 else f"{rank}."
                    premium = " 💎" if leader["is_premium"] else ""
                    
                    msg += (
                        f"{emoji} **{leader['username']}**{premium}\n"
                        f"   Points: {leader['points']} | Debates: {leader['debates']}\n\n"
                    )
                
                keyboard = [
                    [
                        InlineKeyboardButton("📊 My Profile", callback_data="profile"),
                        InlineKeyboardButton("🎯 Start Debate", callback_data="new_debate"),
                    ],
                ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(
                    msg,
                    parse_mode="Markdown",
                    reply_markup=reply_markup
                )
                
            except Exception as e:
                logger.error(f"Error showing leaderboard: {e}")
                await update.message.reply_text("❌ Error loading leaderboard.")
    
    @staticmethod
    async def topics(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /topics command."""
        with db.session_scope() as session:
            debate_service = DebateService(session)
            
            try:
                suggestions = debate_service.get_topic_suggestions(limit=10)
                
                if not suggestions:
                    await update.message.reply_text(
                        "📚 No topics available yet. Start one with <code>/debate &lt;your topic&gt;</code>!",
                        parse_mode="HTML"
                    )
                    return
                
                msg = "<b>📚 Popular Debate Topics</b>\n\n"
                
                for idx, topic in enumerate(suggestions, 1):
                    # Escape HTML special characters in topic names
                    escaped_topic = html.escape(topic)
                    msg += f"{idx}. {escaped_topic}\n"
                
                msg += "\n💡 Start a debate: <code>/debate &lt;topic name&gt;</code>"
                
                # Limit callback_data to avoid Telegram's 64 byte limit
                # Use first topic if available
                keyboard = []
                if suggestions:
                    first_topic = suggestions[0][:30]  # Truncate if too long
                    keyboard.append([
                        InlineKeyboardButton(f"🎯 Debate: {html.escape(suggestions[0][:20])}", 
                                           callback_data=f"debate_{first_topic}")
                    ])
                
                keyboard.append([
                    InlineKeyboardButton("🔍 Search Topics", callback_data="search_topics"),
                ])
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(
                    msg,
                    parse_mode="HTML",
                    reply_markup=reply_markup
                )
                
            except Exception as e:
                logger.error(f"Error showing topics: {e}")
                await update.message.reply_text("❌ Error loading topics.")
    
    @staticmethod
    async def premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /premium command."""
        user = update.effective_user
        
        with db.session_scope() as session:
            user_service = UserService(session)
            
            try:
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                
                if db_user.is_premium_active:
                    from datetime import datetime
                    expiry = db_user.premium_until.strftime('%B %d, %Y')
                    
                    msg = (
                        "💎 **You are a Premium Member!**\n\n"
                        f"**Active until:** {expiry}\n\n"
                        "**Your benefits:**\n"
                        "✅ Unlimited debates\n"
                        "✅ Unlimited submissions\n"
                        "✅ Auto-approved submissions\n"
                        "✅ Advanced bias analytics\n"
                        "✅ Custom debate rooms\n"
                        "✅ Priority support\n"
                        "✅ No rate limits\n\n"
                        "Thank you for supporting Echo Chamber Buster!"
                    )
                    
                    keyboard = [
                        [
                            InlineKeyboardButton("🔄 Extend Subscription", 
                                               callback_data="extend_premium"),
                        ],
                    ]
                else:
                    msg = (
                        "💎 **Upgrade to Premium**\n\n"
                        f"**Price:** ${settings.premium_price_usd:.2f}/{settings.premium_subscription_days} days\n\n"
                        "**Premium Benefits:**\n"
                        "✅ **Unlimited** debates (vs {settings.rate_limit_debates_per_day}/day)\n"
                        f"✅ **Unlimited** submissions (vs {settings.rate_limit_submissions_per_day}/day)\n"
                        "✅ **Auto-approved** submissions\n"
                        "✅ **Advanced analytics** on your biases\n"
                        "✅ **Custom debate rooms** for groups\n"
                        "✅ **Priority support** from admins\n"
                        "✅ **No rate limits** whatsoever\n\n"
                        "Support the platform and unlock full potential!"
                    )
                    
                    keyboard = [
                        [
                            InlineKeyboardButton("💳 Subscribe Now", 
                                               callback_data="subscribe_premium"),
                        ],
                        [
                            InlineKeyboardButton("❓ FAQ", callback_data="premium_faq"),
                        ],
                    ]
                
                reply_markup = InlineKeyboardMarkup(keyboard)
                
                await update.message.reply_text(
                    msg,
                    parse_mode="Markdown",
                    reply_markup=reply_markup
                )
                
            except Exception as e:
                logger.error(f"Error showing premium info: {e}")
                await update.message.reply_text("❌ Error loading premium information.")
    
    @staticmethod
    async def challenge(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /challenge command for daily challenge."""
        user = update.effective_user
        
        with db.session_scope() as session:
            user_service = UserService(session)
            debate_service = DebateService(session)
            
            try:
                db_user, _ = user_service.register_or_login(telegram_id=user.id)
                
                # Get today's challenge
                challenge_topic = debate_service.get_daily_challenge()
                
                if not challenge_topic:
                    await update.message.reply_text(
                        "❌ No daily challenge available yet.\n"
                        "Check back later or start a debate with `/debate <topic>`!"
                    )
                    return
                
                # Participate in challenge
                debate, counters = debate_service.participate_in_daily_challenge(db_user)
                
                # Store debate context
                context.user_data["active_debate_id"] = debate.id
                context.user_data["debate_counter_index"] = 0
                context.user_data["debate_counters"] = [c.id for c in counters]
                
                await update.message.reply_text(
                    f"🎯 **Daily Challenge**\n\n"
                    f"**Topic:** {challenge_topic.name}\n\n"
                    "Ready to challenge your views? Let's begin!",
                    parse_mode="Markdown"
                )
                
                # Send first counter
                from src.bot.handlers import BotHandlers
                await BotHandlers._send_counter(
                    update, context, counters[0], 0, len(counters)
                )
                
            except PermissionError as e:
                await update.message.reply_text(f"⚠️ {str(e)}")
            except ValueError as e:
                await update.message.reply_text(f"❌ {str(e)}")
            except Exception as e:
                logger.error(f"Error starting daily challenge: {e}")
                await update.message.reply_text("❌ Error loading daily challenge.")
