"""Payment handlers for premium subscriptions."""
from telegram import Update
from telegram.ext import ContextTypes
from loguru import logger

from src.database.connection import db
from src.services.user_service import UserService


class PaymentHandlers:
    """Handlers for Telegram payments."""
    
    @staticmethod
    async def precheckout_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle pre-checkout query."""
        query = update.pre_checkout_query
        
        try:
            # Validate payment
            if not query.invoice_payload.startswith("premium_sub_"):
                await query.answer(ok=False, error_message="Invalid payment")
                return
            
            # Answer OK to proceed with payment
            await query.answer(ok=True)
            
        except Exception as e:
            logger.error(f"Pre-checkout error: {e}")
            await query.answer(
                ok=False,
                error_message="Payment validation failed. Please try again."
            )
    
    @staticmethod
    async def successful_payment_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle successful payment."""
        user = update.effective_user
        payment = update.message.successful_payment
        
        logger.info(
            f"Payment received: {payment.total_amount} {payment.currency} "
            f"from user {user.id}"
        )
        
        with db.session_scope() as session:
            user_service = UserService(session)
            
            try:
                db_user, _ = user_service.register_or_login(
                    telegram_id=user.id,
                    username=user.username,
                    first_name=user.first_name,
                    last_name=user.last_name,
                )
                
                # Activate premium
                premium_until = user_service.activate_premium_subscription(db_user)
                
                success_msg = (
                    "🎉 **Premium Activated!**\n\n"
                    f"Welcome to Premium, {user.first_name}!\n\n"
                    f"**Active until:** {premium_until.strftime('%B %d, %Y')}\n\n"
                    "**Your new benefits:**\n"
                    "✅ Unlimited debates\n"
                    "✅ Unlimited submissions\n"
                    "✅ Auto-approved submissions\n"
                    "✅ Advanced analytics\n"
                    "✅ Custom debate rooms\n"
                    "✅ Priority support\n\n"
                    "Thank you for supporting Echo Chamber Buster! 💎\n\n"
                    "Ready to debate with no limits? Try `/debate <topic>`!"
                )
                
                await update.message.reply_text(
                    success_msg,
                    parse_mode="Markdown"
                )
                
                # Award bonus points for subscribing
                user_service.award_points(db_user, 100, "premium subscription")
                
            except Exception as e:
                logger.error(f"Error activating premium: {e}")
                await update.message.reply_text(
                    "⚠️ Payment received but there was an error activating premium. "
                    "Please contact support with your payment details."
                )
