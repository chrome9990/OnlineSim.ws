#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ╔═══════════════════════════════════════╗
# ║     Virtual Number Bot - Enhanced     ║
# ║     Admin Panel + Menu + Search       ║
# ╚═══════════════════════════════════════╝

import json
import os
import time
import random
from typing import ClassVar, NoReturn, Any, Union, List, Dict

import telebot
import phonenumbers
import countryflag
from telebot import types

# ─────────────────────────────────────────
#  CONFIG — টোকেন এবং অ্যাডমিন ID দিন
# ─────────────────────────────────────────
BOT_TOKEN = "8795431157:AAGDVq_sSSQ4MBj8CYFj-Am3nK7f_bgt_I8"          # ← আপনার নতুন token
ADMIN_IDS = [6433664077]                    # ← আপনার Telegram user ID

# ─────────────────────────────────────────
#  FILES
# ─────────────────────────────────────────
NUMBERS_FILE  = "numbers.json"   # push করা নম্বর সংরক্ষণ
BANNED_FILE   = "banned.json"    # banned users
FORWARD_FILE  = "forward.json"   # forwarding config

# ─────────────────────────────────────────
#  HELPERS — ফাইল লোড/সেভ
# ─────────────────────────────────────────
def load_json(path: str, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path: str, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_numbers() -> dict:
    return load_json(NUMBERS_FILE, {})

def get_banned() -> list:
    return load_json(BANNED_FILE, [])

def get_forward_config() -> dict:
    return load_json(FORWARD_FILE, {"source": None, "target": None, "active": False})

# ─────────────────────────────────────────
#  BOT INIT
# ─────────────────────────────────────────
bot: ClassVar[Any] = telebot.TeleBot(BOT_TOKEN)
print(f"\33[1;36m::\33[m Bot running — ID: {bot.get_me().id}")

# ─────────────────────────────────────────
#  COUNTRY FLAG + NAME HELPER
# ─────────────────────────────────────────
def get_flag_and_country(number_str: str) -> tuple:
    """নম্বর থেকে দেশের নাম ও পতাকা বের করে।"""
    try:
        parsed = phonenumbers.parse(f"+{number_str.lstrip('+')}")
        region = phonenumbers.region_code_for_country_code(parsed.country_code)
        flag   = countryflag.getflag([region])
        name   = region  # fallback
        # pycountry ব্যবহার করলে আরও সুন্দর নাম পাওয়া যায়
        try:
            import pycountry
            country = pycountry.countries.get(alpha_2=region)
            if country:
                name = country.name
        except ImportError:
            pass
        return flag, name, region
    except Exception:
        return "🌐", "Unknown", "XX"

def country_from_code(code: str) -> tuple:
    """Country code থেকে flag ও name।"""
    try:
        flag = countryflag.getflag([code.upper()])
        try:
            import pycountry
            country = pycountry.countries.get(alpha_2=code.upper())
            name = country.name if country else code.upper()
        except ImportError:
            name = code.upper()
        return flag, name
    except Exception:
        return "🌐", code.upper()

# ─────────────────────────────────────────
#  DECORATORS — ban check
# ─────────────────────────────────────────
def not_banned(func):
    def wrapper(message, *args, **kwargs):
        if message.from_user.id in get_banned():
            bot.reply_to(message, "🚫 আপনাকে এই বট থেকে ban করা হয়েছে।")
            return
        return func(message, *args, **kwargs)
    return wrapper

def admin_only(func):
    def wrapper(message, *args, **kwargs):
        if message.from_user.id not in ADMIN_IDS:
            bot.reply_to(message, "⛔ এই কমান্ড শুধু Admin ব্যবহার করতে পারবে।")
            return
        return func(message, *args, **kwargs)
    return wrapper

# ─────────────────────────────────────────
#  MAIN MENU KEYBOARD
# ─────────────────────────────────────────
def main_menu_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("🔍 নম্বর খুঁজুন"),
        types.KeyboardButton("📋 দেশের তালিকা"),
        types.KeyboardButton("📨 SMS ফরওয়ার্ড"),
        types.KeyboardButton("ℹ️ সাহায্য"),
    )
    return markup

def admin_menu_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("📤 নম্বর পুশ করুন (.txt)"),
        types.KeyboardButton("🚫 User Ban করুন"),
        types.KeyboardButton("✅ User Unban করুন"),
        types.KeyboardButton("📡 ফরওয়ার্ড সেটআপ"),
        types.KeyboardButton("📊 স্ট্যাটাস"),
        types.KeyboardButton("🏠 মেইন মেনু"),
    )
    return markup

# ─────────────────────────────────────────
#  /start
# ─────────────────────────────────────────
@bot.message_handler(commands=["start", "restart"])
@not_banned
def start_handler(message):
    name = message.from_user.first_name or "বন্ধু"
    is_admin = message.from_user.id in ADMIN_IDS

    text = (
        f"╔══════════════════════╗\n"
        f"║  📱 Virtual Number Bot  ║\n"
        f"╚══════════════════════╝\n\n"
        f"👋 স্বাগতম, <b>{name}</b>!\n\n"
        f"এই বট দিয়ে আপনি ভার্চুয়াল নম্বর খুঁজে পাবেন।\n\n"
        f"নিচের মেনু থেকে অপশন বেছে নিন 👇"
    )

    if is_admin:
        text += "\n\n🔑 <b>Admin হিসেবে লগইন আছেন</b> — /admin দিয়ে প্যানেল খুলুন।"

    bot.send_message(
        message.chat.id,
        text,
        parse_mode="HTML",
        reply_markup=main_menu_keyboard()
    )

# ─────────────────────────────────────────
#  /help  &  ℹ️ বাটন
# ─────────────────────────────────────────
@bot.message_handler(commands=["help"])
@bot.message_handler(func=lambda m: m.text == "ℹ️ সাহায্য")
@not_banned
def help_handler(message):
    text = (
        "📖 <b>ব্যবহারের নির্দেশিকা</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "🔍 <b>নম্বর খুঁজুন</b>\n"
        "   প্রথম ৫ সংখ্যা দিয়ে নম্বর সার্চ করুন\n\n"
        "📋 <b>দেশের তালিকা</b>\n"
        "   কোন কোন দেশের নম্বর আছে দেখুন\n\n"
        "📨 <b>SMS ফরওয়ার্ড</b>\n"
        "   SMS ফরওয়ার্ডিং স্ট্যাটাস দেখুন\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "💡 যেকোনো সমস্যায় Admin-এ যোগাযোগ করুন।"
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=main_menu_keyboard())

# ─────────────────────────────────────────
#  📋 দেশের তালিকা
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: m.text == "📋 দেশের তালিকা")
@not_banned
def country_list_handler(message):
    numbers_db = get_numbers()
    if not numbers_db:
        bot.send_message(message.chat.id, "📭 এখনো কোনো নম্বর যোগ করা হয়নি।")
        return

    # দেশ অনুযায়ী গ্রুপ করুন
    country_counts = {}
    for num in numbers_db:
        flag, country_name, region = get_flag_and_country(num)
        key = f"{flag} {country_name}"
        country_counts[key] = country_counts.get(key, 0) + 1

    lines = ["🌍 <b>উপলব্ধ নম্বরের তালিকা</b>\n━━━━━━━━━━━━━━━━━━\n"]
    for country, count in sorted(country_counts.items()):
        lines.append(f"{country}  —  <b>{count}টি</b> নম্বর")

    total = len(numbers_db)
    lines.append(f"\n━━━━━━━━━━━━━━━━━━\n📊 মোট: <b>{total}টি</b> নম্বর")

    bot.send_message(message.chat.id, "\n".join(lines), parse_mode="HTML", reply_markup=main_menu_keyboard())

# ─────────────────────────────────────────
#  🔍 নম্বর খুঁজুন
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: m.text == "🔍 নম্বর খুঁজুন")
@not_banned
def search_prompt_handler(message):
    msg = bot.send_message(
        message.chat.id,
        "🔍 <b>নম্বর সার্চ</b>\n\n"
        "নম্বরের প্রথম <b>৫ সংখ্যা</b> টাইপ করুন:\n"
        "<i>(উদাহরণ: 01712 বা 88017)</i>",
        parse_mode="HTML",
        reply_markup=types.ForceReply(selective=True)
    )
    bot.register_next_step_handler(msg, do_number_search)

def do_number_search(message):
    query = message.text.strip().replace("+", "").replace(" ", "")

    if not query.isdigit():
        bot.send_message(message.chat.id, "❌ শুধু সংখ্যা দিন!", reply_markup=main_menu_keyboard())
        return

    if len(query) < 3:
        bot.send_message(message.chat.id, "❌ কমপক্ষে ৩টি সংখ্যা দিন!", reply_markup=main_menu_keyboard())
        return

    numbers_db = get_numbers()
    # সার্চ করুন — যেকোনো জায়গায় match
    results = [n for n in numbers_db if query in n.replace("+", "")]

    if not results:
        bot.send_message(
            message.chat.id,
            f"😔 <b>'{query}'</b> দিয়ে কোনো নম্বর পাওয়া যায়নি।\n\n"
            "অন্য সংখ্যা দিয়ে চেষ্টা করুন।",
            parse_mode="HTML",
            reply_markup=main_menu_keyboard()
        )
        return

    # সর্বোচ্চ ৫টি দেখান
    shown = results[:5]
    lines = [f"✅ <b>{len(results)}টি</b> নম্বর পাওয়া গেছে:\n━━━━━━━━━━━━━━━━\n"]

    for num in shown:
        flag, country_name, region = get_flag_and_country(num)
        lines.append(f"{flag} <code>+{num}</code>  —  {country_name}")

    if len(results) > 5:
        lines.append(f"\n<i>...এবং আরও {len(results)-5}টি নম্বর</i>")

    # ইনলাইন বাটন — নম্বর নিন
    markup = types.InlineKeyboardMarkup(row_width=1)
    for num in shown:
        flag, country_name, _ = get_flag_and_country(num)
        markup.add(types.InlineKeyboardButton(
            f"{flag} +{num}",
            callback_data=f"pick_{num}"
        ))

    bot.send_message(
        message.chat.id,
        "\n".join(lines),
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda c: c.data.startswith("pick_"))
def pick_number_handler(call):
    num = call.data.replace("pick_", "")
    flag, country_name, region = get_flag_and_country(num)

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📱 Telegram-এ দেখুন", url=f"tg://resolve?phone=+{num}"),
        types.InlineKeyboardButton("🔄 নতুন সার্চ", callback_data="new_search")
    )

    bot.edit_message_text(
        f"╔══════════════════╗\n"
        f"║  {flag}  আপনার নম্বর  ║\n"
        f"╚══════════════════╝\n\n"
        f"📞 <code>+{num}</code>\n"
        f"🌍 দেশ: <b>{country_name}</b>\n"
        f"🏳️ কোড: <b>{region}</b>\n\n"
        f"✨ নম্বরটি কপি করতে ট্যাপ করুন।",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="HTML",
        reply_markup=markup
    )
    bot.answer_callback_query(call.id, f"✅ নম্বর নির্বাচন করা হয়েছে!")

@bot.callback_query_handler(func=lambda c: c.data == "new_search")
def new_search_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(
        call.message.chat.id,
        "🔍 নম্বরের প্রথম <b>৫ সংখ্যা</b> টাইপ করুন:",
        parse_mode="HTML",
        reply_markup=types.ForceReply(selective=True)
    )
    bot.register_next_step_handler(msg, do_number_search)

# ─────────────────────────────────────────
#  📨 SMS ফরওয়ার্ড স্ট্যাটাস
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: m.text == "📨 SMS ফরওয়ার্ড")
@not_banned
def forward_status_handler(message):
    cfg = get_forward_config()
    status = "✅ সক্রিয়" if cfg["active"] else "❌ নিষ্ক্রিয়"
    source = cfg.get("source") or "সেট করা হয়নি"
    target = cfg.get("target") or "সেট করা হয়নি"

    text = (
        "📨 <b>SMS ফরওয়ার্ডিং</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"⚡ স্ট্যাটাস: <b>{status}</b>\n"
        f"📥 সোর্স চ্যাট: <code>{source}</code>\n"
        f"📤 টার্গেট চ্যাট: <code>{target}</code>\n\n"
        "<i>ফরওয়ার্ডিং সেটআপ করতে Admin-এ যোগাযোগ করুন।</i>"
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=main_menu_keyboard())

# ─────────────────────────────────────────
#  AUTO FORWARD — যেকোনো চ্যানেল/গ্রুপ থেকে
# ─────────────────────────────────────────
@bot.channel_post_handler()
@bot.message_handler(content_types=["text"], func=lambda m: m.chat.type in ["group", "supergroup"])
def auto_forward_handler(message):
    cfg = get_forward_config()
    if not cfg["active"]:
        return
    source = cfg.get("source")
    target = cfg.get("target")
    if not source or not target:
        return
    if str(message.chat.id) != str(source):
        return
    try:
        bot.forward_message(target, message.chat.id, message.message_id)
    except Exception as e:
        print(f"Forward error: {e}")

# ─────────────────────────────────────────
#  /admin — Admin Panel
# ─────────────────────────────────────────
@bot.message_handler(commands=["admin"])
@admin_only
def admin_panel_handler(message):
    numbers_db = get_numbers()
    banned = get_banned()
    cfg = get_forward_config()
    fwd_status = "✅ চালু" if cfg["active"] else "❌ বন্ধ"

    text = (
        "🔐 <b>Admin Panel</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"📦 মোট নম্বর: <b>{len(numbers_db)}</b>\n"
        f"🚫 Banned users: <b>{len(banned)}</b>\n"
        f"📡 ফরওয়ার্ডিং: <b>{fwd_status}</b>\n\n"
        "নিচের মেনু থেকে কাজ করুন 👇"
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=admin_menu_keyboard())

@bot.message_handler(func=lambda m: m.text == "🏠 মেইন মেনু" and m.from_user.id in ADMIN_IDS)
def back_to_main(message):
    bot.send_message(message.chat.id, "🏠 মেইন মেনুতে ফিরে এলেন।", reply_markup=main_menu_keyboard())

# ─────────────────────────────────────────
#  📤 নম্বর পুশ (.txt ফাইল)
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: m.text == "📤 নম্বর পুশ করুন (.txt)")
@admin_only
def push_number_prompt(message):
    bot.send_message(
        message.chat.id,
        "📤 <b>নম্বর পুশ</b>\n\n"
        "একটি <b>.txt ফাইল</b> পাঠান।\n"
        "প্রতি লাইনে একটি করে নম্বর রাখুন:\n\n"
        "<code>8801711234567\n8801812345678\n...</code>",
        parse_mode="HTML"
    )

@bot.message_handler(content_types=["document"])
@admin_only
def handle_txt_push(message):
    doc = message.document
    if not doc.file_name.endswith(".txt"):
        bot.reply_to(message, "❌ শুধু .txt ফাইল পাঠান!")
        return

    # ফাইল ডাউনলোড করুন
    file_info = bot.get_file(doc.file_id)
    downloaded = bot.download_file(file_info.file_path)
    content = downloaded.decode("utf-8", errors="ignore")

    lines = [l.strip().replace("+", "") for l in content.splitlines() if l.strip()]
    valid = [l for l in lines if l.isdigit() and 7 <= len(l) <= 15]

    if not valid:
        bot.reply_to(message, "❌ কোনো বৈধ নম্বর পাওয়া যায়নি!")
        return

    # পুরনো নম্বর লোড করে নতুন যোগ করুন
    numbers_db = get_numbers()
    old_count = len(numbers_db)

    for num in valid:
        numbers_db[num] = {"added": int(time.time())}

    save_json(NUMBERS_FILE, numbers_db)
    new_count = len(numbers_db) - old_count

    # দেশ অনুযায়ী কাউন্ট করুন
    country_counts = {}
    for num in valid:
        _, country_name, _ = get_flag_and_country(num)
        country_counts[country_name] = country_counts.get(country_name, 0) + 1

    country_lines = []
    for country, cnt in sorted(country_counts.items()):
        flag_val, _ = country_from_code("XX")
        try:
            parsed = phonenumbers.parse(f"+{valid[0]}")
            region = phonenumbers.region_code_for_country_code(parsed.country_code)
            flag_val = countryflag.getflag([region])
        except:
            pass
        # Better: get flag per country
        for num in valid:
            fl, cn, _ = get_flag_and_country(num)
            if cn == country:
                flag_val = fl
                break
        country_lines.append(f"  {flag_val} {country}: <b>{cnt}টি</b>")

    text = (
        f"✅ <b>নম্বর পুশ সফল!</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n\n"
        f"📥 মোট পাঠানো: <b>{len(valid)}</b>\n"
        f"🆕 নতুন যোগ: <b>{new_count}</b>\n"
        f"📦 ডেটাবেজে মোট: <b>{len(numbers_db)}</b>\n\n"
        f"🌍 <b>দেশ অনুযায়ী:</b>\n"
        + "\n".join(country_lines)
    )

    bot.reply_to(message, text, parse_mode="HTML", reply_markup=admin_menu_keyboard())

# ─────────────────────────────────────────
#  🚫 User Ban
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: m.text == "🚫 User Ban করুন")
@admin_only
def ban_prompt(message):
    msg = bot.send_message(
        message.chat.id,
        "🚫 <b>User Ban</b>\n\nYযে user-কে ban করতে চান তার <b>User ID</b> দিন:",
        parse_mode="HTML",
        reply_markup=types.ForceReply(selective=True)
    )
    bot.register_next_step_handler(msg, do_ban)

def do_ban(message):
    try:
        uid = int(message.text.strip())
        banned = get_banned()
        if uid in banned:
            bot.send_message(message.chat.id, f"⚠️ User <code>{uid}</code> আগেই ban করা আছে।", parse_mode="HTML", reply_markup=admin_menu_keyboard())
            return
        banned.append(uid)
        save_json(BANNED_FILE, banned)
        bot.send_message(message.chat.id, f"✅ User <code>{uid}</code> সফলভাবে ban করা হয়েছে।", parse_mode="HTML", reply_markup=admin_menu_keyboard())
        # ব্যান হওয়া ইউজারকে জানান
        try:
            bot.send_message(uid, "🚫 আপনাকে এই বট থেকে ban করা হয়েছে।")
        except:
            pass
    except ValueError:
        bot.send_message(message.chat.id, "❌ বৈধ User ID দিন!", reply_markup=admin_menu_keyboard())

# ─────────────────────────────────────────
#  ✅ User Unban
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: m.text == "✅ User Unban করুন")
@admin_only
def unban_prompt(message):
    msg = bot.send_message(
        message.chat.id,
        "✅ <b>User Unban</b>\n\nকোন user-কে unban করতে চান তার <b>User ID</b> দিন:",
        parse_mode="HTML",
        reply_markup=types.ForceReply(selective=True)
    )
    bot.register_next_step_handler(msg, do_unban)

def do_unban(message):
    try:
        uid = int(message.text.strip())
        banned = get_banned()
        if uid not in banned:
            bot.send_message(message.chat.id, f"⚠️ User <code>{uid}</code> ban তালিকায় নেই।", parse_mode="HTML", reply_markup=admin_menu_keyboard())
            return
        banned.remove(uid)
        save_json(BANNED_FILE, banned)
        bot.send_message(message.chat.id, f"✅ User <code>{uid}</code> unban করা হয়েছে।", parse_mode="HTML", reply_markup=admin_menu_keyboard())
        try:
            bot.send_message(uid, "✅ আপনার ban তুলে নেওয়া হয়েছে। বট ব্যবহার করতে পারবেন।")
        except:
            pass
    except ValueError:
        bot.send_message(message.chat.id, "❌ বৈধ User ID দিন!", reply_markup=admin_menu_keyboard())

# ─────────────────────────────────────────
#  📡 ফরওয়ার্ড সেটআপ
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: m.text == "📡 ফরওয়ার্ড সেটআপ")
@admin_only
def forward_setup_handler(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("✅ চালু করুন", callback_data="fwd_on"),
        types.InlineKeyboardButton("❌ বন্ধ করুন", callback_data="fwd_off"),
        types.InlineKeyboardButton("📥 সোর্স সেট করুন", callback_data="fwd_set_source"),
        types.InlineKeyboardButton("📤 টার্গেট সেট করুন", callback_data="fwd_set_target"),
    )
    cfg = get_forward_config()
    status = "✅ চালু" if cfg["active"] else "❌ বন্ধ"
    bot.send_message(
        message.chat.id,
        f"📡 <b>ফরওয়ার্ডিং সেটআপ</b>\n\n"
        f"বর্তমান স্ট্যাটাস: <b>{status}</b>\n"
        f"সোর্স: <code>{cfg.get('source', 'সেট নেই')}</code>\n"
        f"টার্গেট: <code>{cfg.get('target', 'সেট নেই')}</code>",
        parse_mode="HTML",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda c: c.data.startswith("fwd_"))
def forward_callback(call):
    if call.from_user.id not in ADMIN_IDS:
        bot.answer_callback_query(call.id, "⛔ Admin only!")
        return

    cfg = get_forward_config()

    if call.data == "fwd_on":
        cfg["active"] = True
        save_json(FORWARD_FILE, cfg)
        bot.answer_callback_query(call.id, "✅ ফরওয়ার্ডিং চালু হয়েছে!")

    elif call.data == "fwd_off":
        cfg["active"] = False
        save_json(FORWARD_FILE, cfg)
        bot.answer_callback_query(call.id, "❌ ফরওয়ার্ডিং বন্ধ হয়েছে!")

    elif call.data == "fwd_set_source":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(call.message.chat.id, "📥 সোর্স চ্যাটের <b>Chat ID</b> দিন:", parse_mode="HTML", reply_markup=types.ForceReply())
        bot.register_next_step_handler(msg, lambda m: set_fwd_field(m, "source"))

    elif call.data == "fwd_set_target":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(call.message.chat.id, "📤 টার্গেট চ্যাটের <b>Chat ID</b> দিন:", parse_mode="HTML", reply_markup=types.ForceReply())
        bot.register_next_step_handler(msg, lambda m: set_fwd_field(m, "target"))

def set_fwd_field(message, field):
    cfg = get_forward_config()
    cfg[field] = message.text.strip()
    save_json(FORWARD_FILE, cfg)
    label = "সোর্স" if field == "source" else "টার্গেট"
    bot.send_message(message.chat.id, f"✅ {label} সেট হয়েছে: <code>{message.text.strip()}</code>", parse_mode="HTML", reply_markup=admin_menu_keyboard())

# ─────────────────────────────────────────
#  📊 স্ট্যাটাস
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: m.text == "📊 স্ট্যাটাস")
@admin_only
def status_handler(message):
    numbers_db = get_numbers()
    banned = get_banned()
    cfg = get_forward_config()

    country_counts = {}
    for num in numbers_db:
        flag, name, _ = get_flag_and_country(num)
        key = f"{flag} {name}"
        country_counts[key] = country_counts.get(key, 0) + 1

    country_lines = [f"  {k}: <b>{v}টি</b>" for k, v in sorted(country_counts.items())]

    text = (
        "📊 <b>বট স্ট্যাটাস</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"📦 মোট নম্বর: <b>{len(numbers_db)}</b>\n"
        f"🚫 Banned users: <b>{len(banned)}</b>\n"
        f"📡 ফরওয়ার্ডিং: <b>{'✅ চালু' if cfg['active'] else '❌ বন্ধ'}</b>\n\n"
        "🌍 <b>দেশ অনুযায়ী নম্বর:</b>\n"
        + ("\n".join(country_lines) if country_lines else "  কোনো নম্বর নেই")
    )
    bot.send_message(message.chat.id, text, parse_mode="HTML", reply_markup=admin_menu_keyboard())

# ─────────────────────────────────────────
#  /myid — নিজের ID জানুন
# ─────────────────────────────────────────
@bot.message_handler(commands=["myid"])
def myid_handler(message):
    bot.reply_to(
        message,
        f"👤 আপনার User ID: <code>{message.from_user.id}</code>\n"
        f"💬 Chat ID: <code>{message.chat.id}</code>",
        parse_mode="HTML"
    )

# ─────────────────────────────────────────
#  RUN
# ─────────────────────────────────────────
if __name__ == "__main__":
    try:
        print("\33[1;32m::\33[m Polling started...")
        bot.infinity_polling(skip_pending=True)
    except KeyboardInterrupt:
        raise SystemExit("\n\33[1;31m::\33[m Stopped by user")
