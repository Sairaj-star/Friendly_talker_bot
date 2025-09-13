import random
import asyncio
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ContextTypes, ConversationHandler, filters
)

# ---------------- Tokens ----------------
# ⚠️ Put your bot token here
TELEGRAM_TOKEN = "8103282296:AAGVqyd7fITYFOPpGZF2W6LnUQZBXinDwxU"

# ---------------- States ----------------
ASK_NAME, ASK_PHONE, VERIFY_OTP, CHAT_MODE = range(4)

# ---------------- Store User Data ----------------
user_data_store = {}
reply_queue = {}  # queue to send manual replies


# ---------------- Start ----------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 *Welcome!* 🎉\n\n"
        "I am your smart assistant 🤖\n"
        "But first, let’s get you registered!\n\n"
        "👉 What’s your *name*?",
        parse_mode="Markdown"
    )
    return ASK_NAME


# ---------------- Ask Name ----------------
async def ask_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_data_store[user_id] = {"name": update.message.text}

    print(f"[NEW USER] Name entered: {update.message.text} (user_id={user_id})")

    await update.message.reply_text(
        f"Nice to meet you, *{update.message.text}*! 😃\n\n"
        "📱 Please share your *mobile number*: ",
        parse_mode="Markdown"
    )
    return ASK_PHONE


# ---------------- Ask Phone ----------------
async def ask_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_data_store[user_id]["phone"] = update.message.text

    print(f"[USER PHONE] {user_data_store[user_id]['name']} ({user_id}) → {update.message.text}")

    otp = str(random.randint(1000, 9999))
    user_data_store[user_id]["otp"] = otp

    await update.message.reply_text(
        f"🔒 To verify your number, here’s your OTP:\n\n"
        f"👉 *{otp}*\n\n"
        "Please enter this OTP below 👇",
        parse_mode="Markdown"
    )
    return VERIFY_OTP


# ---------------- Verify OTP ----------------
async def verify_otp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    entered_otp = update.message.text.strip()

    if entered_otp == user_data_store[user_id]["otp"]:
        user_data_store[user_id]["verified"] = True

        print("\n===== USER REGISTERED =====")
        print(f"👤 Name: {user_data_store[user_id]['name']}")
        print(f"📱 Phone: {user_data_store[user_id]['phone']}")
        print(f"✅ OTP Verified: {entered_otp}")
        print(f"🆔 Telegram user_id: {user_id}")
        print("===========================\n")

        await update.message.reply_text(
            "✅ *Verification successful!*\n\n"
            "🎉 You are now registered.\n"
            "Chat with me and I’ll respond 😉",
            parse_mode="Markdown"
        )
        return CHAT_MODE
    else:
        await update.message.reply_text("❌ Wrong OTP! Try again:")
        return VERIFY_OTP


# ---------------- Chat Mode ----------------
async def chat_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    msg = update.message.text

    if not user_data_store.get(user_id, {}).get("verified"):
        await update.message.reply_text("⚠️ Please register first using /start")
        return

    print(f"\n💬 Message from {user_data_store[user_id]['name']} (user_id={user_id}): {msg}")
    print("👉 Type your reply below in format: user_id: your_message")

    # Check if you queued a manual reply for this user
    if user_id in reply_queue:
        reply_text = reply_queue.pop(user_id)
        await update.message.reply_text(reply_text)


# ---------------- Terminal Reply System ----------------
async def terminal_reply(app: Application):
    loop = asyncio.get_event_loop()
    while True:
        text = await loop.run_in_executor(None, input, "")
        if ":" in text:
            try:
                uid, msg = text.split(":", 1)
                uid = int(uid.strip())
                msg = msg.strip()
                if uid in user_data_store:
                    await app.bot.send_message(chat_id=uid, text=msg)
                    print(f"✅ Sent to {user_data_store[uid]['name']} ({uid}): {msg}")
                else:
                    print("⚠️ Unknown user_id")
            except Exception as e:
                print(f"⚠️ Error: {e}")
        else:
            print("⚠️ Use format: user_id: message")


# ---------------- Cancel ----------------
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🚪 Registration canceled. Type /start to try again.")
    return ConversationHandler.END


# ---------------- Main ----------------
def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_name)],
            ASK_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_phone)],
            VERIFY_OTP: [MessageHandler(filters.TEXT & ~filters.COMMAND, verify_otp)],
            CHAT_MODE: [MessageHandler(filters.TEXT & ~filters.COMMAND, chat_mode)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv_handler)

    print("🚀 Bot is running... waiting for users")

    loop = asyncio.get_event_loop()
    loop.create_task(terminal_reply(app))
    app.run_polling()


if __name__ == "__main__":
    main()
