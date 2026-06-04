#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Virtual Number Bot for Telegram
# Service: OnlineSim.io

import random
from typing import ClassVar, NoReturn, Any, Union, List, Dict

import telebot
import phonenumbers
import countryflag

from src import utils
from src.utils import User
from src.vneng import VNEngine

# ── Bot Token ──────────────────────────────────────────────────
bot: ClassVar[Any] = telebot.TeleBot(
    "8795431157:AAGDVq_sSSQ4MBj8CYFj-Am3nK7f_bgt_I8"
)
print(f"\33[1;36m::\33[m Bot is running with ID: {bot.get_me().id}")


# ══════════════════════════════════════════════════════════════
#  Message Templates
# ══════════════════════════════════════════════════════════════

WELCOME_MSG = (
    "⚡ *Virtual Number Bot*\n"
    "─────────────────────────\n\n"
    "👋 Hello *{name}*\\!\n\n"
    "Get free virtual numbers instantly\\.\n"
    "Check SMS inbox in real\\-time\\.\n\n"
    "─────────────────────────\n"
    "🚀 /start  ➜  Get 3\\-4 numbers at once\n"
    "💎 /number ➜  Get 1 number \\+ inbox\n"
    "❓ /help   ➜  How to use\n"
    "─────────────────────────\n\n"
    "👇 *Tap /start to get numbers now\\!*"
)

HELP_MSG = (
    "📖 *How To Use*\n"
    "─────────────────────────\n\n"
    "🚀 */start*\n"
    "└ Get 3\\-4 active numbers at once\n\n"
    "💎 */number*\n"
    "└ Get 1 number \\+ see its inbox automatically\n\n"
    "📥 *Inbox Button*\n"
    "└ Manually refresh inbox anytime\n\n"
    "🔄 *Renew Button*\n"
    "└ Get a completely new number\n\n"
    "👤 *Profile Button*\n"
    "└ Check if number has Telegram account\n\n"
    "─────────────────────────\n"
    "⚡ _Powered by OnlineSim\\.io_"
)

SEARCHING_STEP1 = (
    "⏳ *Finding numbers for you\\.\\.\\.*\n\n"
    "📡 Connecting to server\\.\\.\\."
)

SEARCHING_STEP2 = (
    "⏳ *Finding numbers for you\\.\\.\\.*\n\n"
    "🌍 *{count}* countries online\n"
    "🔎 Scanning active numbers\\.\\.\\."
)

SEARCHING_STEP3 = (
    "⏳ *Finding numbers for you\\.\\.\\.*\n\n"
    "🌍 *{count}* countries online\n"
    "📍 Testing: *{country}* \\— `{number}`"
)

# Single number card (used in /number command)
NUMBER_CARD = (
    "✅ *Number Ready\\!*\n"
    "━━━━━━━━━━━━━━━━━━━━━\n"
    "{flag} *{country}* 🟢 WhatsApp\n"
    "━━━━━━━━━━━━━━━━━━━━━\n"
    "📞 `+{number}`\n"
    "🕒 Updated: {last_update}\n"
    "━━━━━━━━━━━━━━━━━━━━━\n\n"
    "📩 *Inbox messages below* 👇"
)

# Multi number card (used in /start — one card per number)
MULTI_NUMBER_CARD = (
    "📲 *New Numbers Available\\!*\n"
    "━━━━━━━━━━━━━━━━━━━━━\n"
    "{flag} *{country}* 🟢 WhatsApp\n\n"
    "➕ Total Added: *{total}*\n\n"
    "Use /number to get your numbers\\!"
)

FAILURE_MSG = (
    "❌ *No Numbers Found*\n"
    "━━━━━━━━━━━━━━━━━━━━━\n\n"
    "😔 Scanned *{count}* countries\\.\n"
    "No active numbers available right now\\.\n\n"
    "⏳ Try again in a few minutes\\!"
)

INBOX_FOUND = (
    "📥 *SMS Inbox*\n"
    "━━━━━━━━━━━━━━━━━━━━━\n"
    "🕒 `{time}`\n\n"
    "💬 {text}\n"
    "━━━━━━━━━━━━━━━━━━━━━"
)

INBOX_EMPTY = (
    "📭 *No Messages Yet*\n\n"
    "No SMS received on this number\\.\n"
    "⏳ Wait 1 minute and tap Inbox again\\!"
)

RENEW_TOAST   = "🔄 Getting a new number..."
SUCCESS_TOAST = "✅ New number found!"


# ══════════════════════════════════════════════════════════════
#  Helpers
# ══════════════════════════════════════════════════════════════

def escape_md(text: str) -> str:
    """Escape special chars for MarkdownV2."""
    special = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in str(text))


def build_number_markup(country_name: str, number: str) -> ClassVar[Any]:
    """Inline keyboard for a number card."""
    return telebot.util.quick_markup(
        {
            "📥 Inbox":          {"callback_data": f"msg&{country_name}&{number}"},
            "🔄 Renew":          {"callback_data": "new_phone_number"},
            "👤 Telegram Profile": {"url": f"tg://resolve?phone=+{number}"}
        },
        row_width=2
    )


def parse_number_info(number_raw: str):
    """Returns (parsed, formatted, flag) for a raw number string."""
    parsed    = phonenumbers.parse(f"+{number_raw}")
    formatted = phonenumbers.format_number(
        parsed, phonenumbers.PhoneNumberFormat.NATIONAL
    )
    region = phonenumbers.region_code_for_country_code(parsed.country_code)
    flag   = countryflag.getflag([region])
    return parsed, formatted, flag


# ══════════════════════════════════════════════════════════════
#  /start  →  Send 3-4 number cards at once
# ══════════════════════════════════════════════════════════════

def send_multi_numbers(chat_id: int, message_id: int) -> int:
    """
    Finds up to 4 valid numbers and sends each as a separate card.
    Returns count of numbers sent.
    """
    engine    = VNEngine()
    countries = engine.get_online_countries()
    random.shuffle(countries)
    count     = len(countries)

    bot.edit_message_text(
        chat_id=chat_id,
        message_id=message_id,
        text=SEARCHING_STEP2.format(count=count),
        parse_mode="MarkdownV2"
    )

    found = []

    for country in countries:
        if len(found) >= 4:
            break

        numbers      = engine.get_country_numbers(country=country['name'])
        country_name = country["name"].replace("_", " ").title()

        for number in numbers:
            if len(found) >= 4:
                break

            try:
                _, formatted, flag = parse_number_info(number[1])
            except Exception:
                continue

            bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=SEARCHING_STEP3.format(
                    count=count,
                    country=country_name,
                    number=formatted
                ),
                parse_mode="MarkdownV2"
            )

            inbox = engine.get_number_inbox(country['name'], number[1])
            if inbox:
                found.append({
                    "country_raw":  country['name'],
                    "country_name": country_name,
                    "number":       number[1],
                    "last_update":  number[0],
                    "flag":         flag,
                    "inbox":        inbox,
                    "total":        len(numbers)
                })

    if not found:
        bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=FAILURE_MSG.format(count=count),
            parse_mode="MarkdownV2"
        )
        return 0

    # Delete the searching prompt
    try:
        bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        pass

    # Send one card per number
    for item in found:
        markup = build_number_markup(item['country_raw'], item['number'])
        bot.send_message(
            chat_id=chat_id,
            text=MULTI_NUMBER_CARD.format(
                flag=item['flag'],
                country=escape_md(item['country_name'].upper()),
                total=item['total'],
                number=escape_md(item['number'])
            ),
            reply_markup=markup,
            parse_mode="MarkdownV2"
        )

    return len(found)


# ══════════════════════════════════════════════════════════════
#  /number  →  1 number + auto inbox
# ══════════════════════════════════════════════════════════════

def find_and_send_number(chat_id: int, message_id: int) -> int:
    """
    Finds 1 valid number, shows it, then immediately shows inbox messages.
    Returns 1 on success, 0 on failure.
    """
    engine    = VNEngine()
    countries = engine.get_online_countries()
    random.shuffle(countries)
    count     = len(countries)

    bot.edit_message_text(
        chat_id=chat_id,
        message_id=message_id,
        text=SEARCHING_STEP2.format(count=count),
        parse_mode="MarkdownV2"
    )

    for country in countries:
        numbers      = engine.get_country_numbers(country=country['name'])
        country_name = country["name"].replace("_", " ").title()

        for number in numbers:
            try:
                _, formatted, flag = parse_number_info(number[1])
            except Exception:
                continue

            bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=SEARCHING_STEP3.format(
                    count=count,
                    country=country_name,
                    number=formatted
                ),
                parse_mode="MarkdownV2"
            )

            inbox = engine.get_number_inbox(country['name'], number[1])
            if inbox:
                markup = build_number_markup(country['name'], number[1])

                # Show number card
                bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=NUMBER_CARD.format(
                        flag=flag,
                        country=escape_md(country_name.upper()),
                        number=escape_md(number[1]),
                        last_update=escape_md(number[0])
                    ),
                    reply_markup=markup,
                    parse_mode="MarkdownV2"
                )

                # Auto-show inbox messages below
                for msg in inbox[:5]:
                    for key, value in msg.items():
                        clean = value.split('received from OnlineSIM.io')[0].strip()
                        bot.send_message(
                            chat_id=chat_id,
                            reply_to_message_id=message_id,
                            text=INBOX_FOUND.format(
                                time=escape_md(key),
                                text=escape_md(clean)
                            ),
                            parse_mode="MarkdownV2"
                        )

                return 1

    # Nothing found
    bot.edit_message_text(
        chat_id=chat_id,
        message_id=message_id,
        text=FAILURE_MSG.format(count=count),
        parse_mode="MarkdownV2"
    )
    return 0


# ══════════════════════════════════════════════════════════════
#  Command Handlers
# ══════════════════════════════════════════════════════════════

@bot.message_handler(commands=["start", "restart"])
def start_command_handler(message: ClassVar[Any]) -> NoReturn:
    """
    /start → show welcome + send 3-4 number cards
    """
    user = User(message.from_user)

    bot.send_chat_action(chat_id=message.chat.id, action="typing")

    # Welcome message
    bot.send_message(
        chat_id=message.chat.id,
        text=WELCOME_MSG.format(name=escape_md(user.pn)),
        parse_mode="MarkdownV2"
    )

    # Loading prompt then multi-number cards
    prompt = bot.send_message(
        chat_id=message.chat.id,
        text=SEARCHING_STEP1,
        parse_mode="MarkdownV2"
    )

    send_multi_numbers(
        chat_id=message.chat.id,
        message_id=prompt.message_id
    )


@bot.message_handler(commands=["help", "usage"])
def help_command_handler(message: ClassVar[Any]) -> NoReturn:
    bot.send_chat_action(chat_id=message.chat.id, action="typing")
    bot.reply_to(
        message=message,
        text=HELP_MSG,
        parse_mode="MarkdownV2"
    )


@bot.message_handler(commands=["number"])
def number_command_handler(message: ClassVar[Any]) -> NoReturn:
    """
    /number → 1 number + auto inbox below
    """
    bot.send_chat_action(chat_id=message.chat.id, action="typing")

    prompt = bot.reply_to(
        message=message,
        text=SEARCHING_STEP1,
        parse_mode="MarkdownV2"
    )

    find_and_send_number(
        chat_id=message.chat.id,
        message_id=prompt.message_id
    )


# ══════════════════════════════════════════════════════════════
#  Callback Query Handlers
# ══════════════════════════════════════════════════════════════

@bot.callback_query_handler(func=lambda x: x.data.startswith("msg"))
def number_inbox_handler(call: ClassVar[Any]) -> NoReturn:
    """Manual inbox refresh via button."""
    engine = VNEngine()
    _, country, number = call.data.split("&")

    messages = engine.get_number_inbox(country=country, number=number)[:5]

    if not messages:
        bot.send_message(
            chat_id=call.message.chat.id,
            reply_to_message_id=call.message.message_id,
            text=INBOX_EMPTY,
            parse_mode="MarkdownV2"
        )
        bot.answer_callback_query(
            callback_query_id=call.id,
            text="📭 No messages yet. Try again in 1 minute!",
            show_alert=True
        )
        return

    for msg in messages:
        for key, value in msg.items():
            clean = value.split('received from OnlineSIM.io')[0].strip()
            bot.send_message(
                chat_id=call.message.chat.id,
                reply_to_message_id=call.message.message_id,
                text=INBOX_FOUND.format(
                    time=escape_md(key),
                    text=escape_md(clean)
                ),
                parse_mode="MarkdownV2"
            )

    bot.answer_callback_query(
        callback_query_id=call.id,
        text="📥 Last 5 messages sent!\n\nNot received? Try again in 1 minute.",
        show_alert=True
    )


@bot.callback_query_handler(func=lambda x: x.data == "new_phone_number")
def new_number_handler(call: ClassVar[Any]) -> NoReturn:
    """Renew button — find a new number."""
    chat_id    = call.message.chat.id
    message_id = call.message.message_id

    bot.answer_callback_query(
        callback_query_id=call.id,
        text=RENEW_TOAST,
        show_alert=False
    )

    bot.edit_message_text(
        chat_id=chat_id,
        message_id=message_id,
        text=SEARCHING_STEP1,
        parse_mode="MarkdownV2"
    )

    result = find_and_send_number(chat_id=chat_id, message_id=message_id)

    if result:
        bot.answer_callback_query(
            callback_query_id=call.id,
            text=SUCCESS_TOAST,
            show_alert=False
        )


# ══════════════════════════════════════════════════════════════
#  Entry Point
# ══════════════════════════════════════════════════════════════

if __name__ == '__main__':
    try:
        print("\33[1;32m::\33[m Polling started. Press Ctrl+C to stop.")
        bot.infinity_polling(skip_pending=True)
    except KeyboardInterrupt:
        raise SystemExit("\n\33[1;31m::\33[m Terminated by user")
