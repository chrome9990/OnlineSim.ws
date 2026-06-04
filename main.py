#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# ╔══════════════════════════════════════════════╗
# ║     Virtual Number Bot - Full Enhanced       ║
# ║  Admin Panel + Broadcast + Fast Forwarding   ║
# ╚══════════════════════════════════════════════╝

import json
import os
import time
import threading
from typing import ClassVar, Any

import telebot
import phonenumbers
import countryflag
from telebot import types

# ─────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────
BOT_TOKEN  = "8795431157:AAGDVq_sSSQ4MBj8CYFj-Am3nK7f_bgt_I8"   # ← আপনার Bot Token
ADMIN_IDS  = [8291158922]             # ← আপনার Telegram User ID

# ─────────────────────────────────────────
#  FILES
# ─────────────────────────────────────────
NUMBERS_FILE = "numbers.json"
BANNED_FILE  = "banned.json"
FORWARD_FILE = "forward.json"
USERS_FILE   = "users.json"      # সকল ইউজার ট্র্যাক

# ─────────────────────────────────────────
#  JSON HELPERS
# ─────────────────────────────────────────
def load_json(path: str, default):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default

def save_json(path: str, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_numbers()       -> dict: return load_json(NUMBERS_FILE, {})
def get_banned()        -> list: return load_json(BANNED_FILE, [])
def get_forward_config()-> dict: return load_json(FORWARD_FILE, {"source": None, "target": None, "active": False})
def get_users()         -> dict: return load_json(USERS_FILE, {})

def register_user(user):
    """প্রতিটি ইউজারকে ট্র্যাক করুন।"""
    users = get_users()
    uid = str(user.id)
    if uid not in users:
        users[uid] = {
            "id":         user.id,
            "first_name": user.first_name or "",
            "username":   user.username or "",
            "joined":     int(time.time()),
        }
        save_json(USERS_FILE, users)

# ─────────────────────────────────────────
#  BOT INIT
# ─────────────────────────────────────────
bot: ClassVar[Any] = telebot.TeleBot(BOT_TOKEN, threaded=True)
print(f"\33[1;36m::\33[m Bot running — ID: {bot.get_me().id}")

# ─────────────────────────────────────────
#  COUNTRY HELPERS
# ─────────────────────────────────────────
def get_flag_and_country(number_str: str) -> tuple:
    try:
        parsed = phonenumbers.parse(f"+{number_str.lstrip('+')}")
        region = phonenumbers.region_code_for_country_code(parsed.country_code)
        flag   = countryflag.getflag([region])
        try:
            import pycountry
            country = pycountry.countries.get(alpha_2=region)
            name = country.name if country else region
        except ImportError:
            name = region
        return flag, name, region
    except Exception:
        return "🌐", "Unknown", "XX"

# ─────────────────────────────────────────
#  DECORATORS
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
#  KEYBOARDS
#  ★ persistent bottom-bar — সবসময় দেখাবে
# ─────────────────────────────────────────
def main_menu_keyboard(is_admin: bool = False):
    """
    ReplyKeyboardMarkup সবসময় visible থাকে।
    Admin হলে 'Admin Panel' বাটন দেখাবে।
    """
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        one_time_keyboard=False,   # ★ কখনো সরবে না
        row_width=2
    )
    markup.add(
        types.KeyboardButton("🔍 নম্বর খুঁজুন"),
        types.KeyboardButton("📋 দেশের তালিকা"),
        types.KeyboardButton("ℹ️ সাহায্য"),
    )
    if is_admin:
        markup.add(types.KeyboardButton("🔐 Admin Panel"))
    return markup

def _is_admin(message) -> bool:
    return message.from_user.id in ADMIN_IDS

# ─────────────────────────────────────────
#  /start
# ─────────────────────────────────────────
@bot.message_handler(commands=["start", "restart"])
@not_banned
def start_handler(message):
    register_user(message.from_user)
    name     = message.from_user.first_name or "বন্ধু"
    is_admin = _is_admin(message)

    text = (
        f"╔══════════════════════╗\n"
        f"║  📱 Virtual Number Bot  ║\n"
        f"╚══════════════════════╝\n\n"
        f"👋 স্বাগতম, <b>{name}</b>!\n\n"
        f"এই বট দিয়ে আপনি ভার্চুয়াল নম্বর খুঁজে পাবেন।\n"
        f"নিচের মেনু থেকে অপশন বেছে নিন 👇"
    )
    if is_admin:
        text += "\n\n🔑 <b>Admin হিসেবে লগইন আছেন।</b>"

    bot.send_message(
        message.chat.id, text,
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(is_admin)
    )

# ─────────────────────────────────────────
#  /help  &  ℹ️ বাটন
# ─────────────────────────────────────────
@bot.message_handler(commands=["help"])
@bot.message_handler(func=lambda m: m.text == "ℹ️ সাহায্য")
@not_banned
def help_handler(message):
    register_user(message.from_user)
    text = (
        "📖 <b>ব্যবহারের নির্দেশিকা</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "🔍 <b>নম্বর খুঁজুন</b>\n"
        "   প্রথম কয়েকটি সংখ্যা দিয়ে সার্চ করুন\n\n"
        "📋 <b>দেশের তালিকা</b>\n"
        "   কোন কোন দেশের নম্বর আছে দেখুন\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "💡 যেকোনো সমস্যায় Admin-এ যোগাযোগ করুন।"
    )
    bot.send_message(
        message.chat.id, text,
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(_is_admin(message))
    )

# ─────────────────────────────────────────
#  📋 দেশের তালিকা
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: m.text == "📋 দেশের তালিকা")
@not_banned
def country_list_handler(message):
    register_user(message.from_user)
    numbers_db = get_numbers()
    if not numbers_db:
        bot.send_message(message.chat.id, "📭 এখনো কোনো নম্বর যোগ করা হয়নি।",
                         reply_markup=main_menu_keyboard(_is_admin(message)))
        return

    country_counts = {}
    for num in numbers_db:
        flag, country_name, _ = get_flag_and_country(num)
        key = f"{flag} {country_name}"
        country_counts[key] = country_counts.get(key, 0) + 1

    lines = ["🌍 <b>উপলব্ধ নম্বরের তালিকা</b>\n━━━━━━━━━━━━━━━━━━\n"]
    for country, count in sorted(country_counts.items()):
        lines.append(f"{country}  —  <b>{count}টি</b> নম্বর")
    lines.append(f"\n━━━━━━━━━━━━━━━━━━\n📊 মোট: <b>{len(numbers_db)}টি</b> নম্বর")

    bot.send_message(message.chat.id, "\n".join(lines),
                     parse_mode="HTML",
                     reply_markup=main_menu_keyboard(_is_admin(message)))

# ─────────────────────────────────────────
#  🔍 নম্বর খুঁজুন
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: m.text == "🔍 নম্বর খুঁজুন")
@not_banned
def search_prompt_handler(message):
    register_user(message.from_user)
    msg = bot.send_message(
        message.chat.id,
        "🔍 <b>নম্বর সার্চ</b>\n\n"
        "নম্বরের প্রথম <b>কয়েকটি সংখ্যা</b> টাইপ করুন:\n"
        "<i>(উদাহরণ: 01712 বা 88017)</i>",
        parse_mode="HTML",
        reply_markup=types.ForceReply(selective=True)
    )
    bot.register_next_step_handler(msg, do_number_search)

def do_number_search(message):
    query = message.text.strip().replace("+", "").replace(" ", "")
    is_admin = _is_admin(message)

    if not query.isdigit():
        bot.send_message(message.chat.id, "❌ শুধু সংখ্যা দিন!",
                         reply_markup=main_menu_keyboard(is_admin))
        return
    if len(query) < 3:
        bot.send_message(message.chat.id, "❌ কমপক্ষে ৩টি সংখ্যা দিন!",
                         reply_markup=main_menu_keyboard(is_admin))
        return

    numbers_db = get_numbers()
    results    = [n for n in numbers_db if query in n.replace("+", "")]

    if not results:
        bot.send_message(
            message.chat.id,
            f"😔 <b>'{query}'</b> দিয়ে কোনো নম্বর পাওয়া যায়নি।\n\nঅন্য সংখ্যা দিয়ে চেষ্টা করুন।",
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(is_admin)
        )
        return

    shown = results[:5]
    lines = [f"✅ <b>{len(results)}টি</b> নম্বর পাওয়া গেছে:\n━━━━━━━━━━━━━━━━\n"]
    for num in shown:
        flag, country_name, _ = get_flag_and_country(num)
        lines.append(f"{flag} <code>+{num}</code>  —  {country_name}")
    if len(results) > 5:
        lines.append(f"\n<i>...এবং আরও {len(results)-5}টি নম্বর</i>")

    markup = types.InlineKeyboardMarkup(row_width=1)
    for num in shown:
        flag, country_name, _ = get_flag_and_country(num)
        markup.add(types.InlineKeyboardButton(
            f"{flag} +{num}",
            callback_data=f"pick_{num}"
        ))

    bot.send_message(message.chat.id, "\n".join(lines),
                     parse_mode="HTML", reply_markup=markup)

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
        call.message.chat.id, call.message.message_id,
        parse_mode="HTML", reply_markup=markup
    )
    bot.answer_callback_query(call.id, "✅ নম্বর নির্বাচন করা হয়েছে!")

@bot.callback_query_handler(func=lambda c: c.data == "new_search")
def new_search_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(
        call.message.chat.id,
        "🔍 নম্বরের প্রথম কয়েকটি সংখ্যা টাইপ করুন:",
        parse_mode="HTML",
        reply_markup=types.ForceReply(selective=True)
    )
    bot.register_next_step_handler(msg, do_number_search)

# ═══════════════════════════════════════════════
#  🔐 ADMIN PANEL
# ═══════════════════════════════════════════════

def admin_panel_markup():
    """Admin panel inline keyboard।"""
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📤 নম্বর পুশ (.txt)", callback_data="adm_push"),
        types.InlineKeyboardButton("🚫 User Ban",          callback_data="adm_ban"),
        types.InlineKeyboardButton("✅ User Unban",         callback_data="adm_unban"),
        types.InlineKeyboardButton("📢 Broadcast",          callback_data="adm_broadcast"),
        types.InlineKeyboardButton("📡 Forward সেটআপ",     callback_data="adm_fwd_setup"),
        types.InlineKeyboardButton("📊 স্ট্যাটাস",          callback_data="adm_status"),
    )
    return markup

def send_admin_panel(chat_id, edit_msg=None):
    numbers_db = get_numbers()
    banned     = get_banned()
    users      = get_users()
    cfg        = get_forward_config()
    fwd_status = "✅ চালু" if cfg["active"] else "❌ বন্ধ"

    text = (
        "🔐 <b>Admin Panel</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 মোট ইউজার:  <b>{len(users)}</b>\n"
        f"📦 মোট নম্বর:  <b>{len(numbers_db)}</b>\n"
        f"🚫 Banned:      <b>{len(banned)}</b>\n"
        f"📡 Forwarding:  <b>{fwd_status}</b>\n\n"
        "একটি অপশন বেছে নিন 👇"
    )
    if edit_msg:
        try:
            bot.edit_message_text(text, edit_msg.chat.id, edit_msg.message_id,
                                  parse_mode="HTML", reply_markup=admin_panel_markup())
        except Exception:
            pass
    else:
        bot.send_message(chat_id, text, parse_mode="HTML",
                         reply_markup=admin_panel_markup())

# ── Admin Panel বাটন (keyboard থেকে) ──
@bot.message_handler(func=lambda m: m.text == "🔐 Admin Panel")
def admin_panel_button_handler(message):
    if message.from_user.id not in ADMIN_IDS:
        bot.reply_to(message, "⛔ এই অপশন শুধু Admin-এর জন্য।")
        return
    send_admin_panel(message.chat.id)

@bot.message_handler(commands=["admin"])
@admin_only
def admin_command_handler(message):
    send_admin_panel(message.chat.id)

# ═══════════════════════════════════════════════
#  ADMIN INLINE CALLBACKS
# ═══════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: c.data.startswith("adm_"))
def admin_callback_router(call):
    if call.from_user.id not in ADMIN_IDS:
        bot.answer_callback_query(call.id, "⛔ Admin only!")
        return

    action = call.data

    # ── স্ট্যাটাস ──
    if action == "adm_status":
        numbers_db = get_numbers()
        banned     = get_banned()
        users      = get_users()
        cfg        = get_forward_config()
        text = (
            "📊 <b>বট স্ট্যাটাস</b>\n"
            "━━━━━━━━━━━━━━━━━━\n\n"
            f"👥 মোট ইউজার:   <b>{len(users)}</b>\n"
            f"📦 মোট নম্বর:   <b>{len(numbers_db)}</b>\n"
            f"🚫 Banned:       <b>{len(banned)}</b>\n"
            f"📡 Forwarding:   <b>{'✅ চালু' if cfg['active'] else '❌ বন্ধ'}</b>\n"
            f"🔗 Source:       <code>{cfg.get('source','সেট নেই')}</code>\n"
            f"🔗 Target:       <code>{cfg.get('target','সেট নেই')}</code>"
        )
        back_btn = types.InlineKeyboardMarkup()
        back_btn.add(types.InlineKeyboardButton("🔙 ফিরে যান", callback_data="adm_back"))
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                              parse_mode="HTML", reply_markup=back_btn)
        bot.answer_callback_query(call.id)

    # ── নম্বর পুশ ──
    elif action == "adm_push":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            "📤 <b>নম্বর পুশ</b>\n\n"
            "একটি <b>.txt ফাইল</b> পাঠান।\n"
            "প্রতি লাইনে একটি নম্বর:\n\n"
            "<code>8801711234567\n8801812345678</code>",
            parse_mode="HTML"
        )
        bot.register_next_step_handler(msg, _wait_for_txt_file)

    # ── Ban ──
    elif action == "adm_ban":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            "🚫 <b>User Ban</b>\n\nযে user-কে ban করতে চান তার <b>User ID</b> দিন:",
            parse_mode="HTML",
            reply_markup=types.ForceReply(selective=True)
        )
        bot.register_next_step_handler(msg, do_ban)

    # ── Unban ──
    elif action == "adm_unban":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            "✅ <b>User Unban</b>\n\nকোন user-কে unban করতে চান তার <b>User ID</b> দিন:",
            parse_mode="HTML",
            reply_markup=types.ForceReply(selective=True)
        )
        bot.register_next_step_handler(msg, do_unban)

    # ── Broadcast ──
    elif action == "adm_broadcast":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            "📢 <b>Broadcast</b>\n\n"
            "যে মেসেজটি সকল ইউজারকে পাঠাতে চান সেটি লিখুন\n"
            "(টেক্সট, ছবি, ভিডিও — যেকোনো কিছু):",
            parse_mode="HTML",
            reply_markup=types.ForceReply(selective=True)
        )
        bot.register_next_step_handler(msg, do_broadcast)

    # ── Forward Setup ──
    elif action == "adm_fwd_setup":
        bot.answer_callback_query(call.id)
        _show_forward_setup(call.message.chat.id)

    # ── Back ──
    elif action == "adm_back":
        bot.answer_callback_query(call.id)
        send_admin_panel(call.message.chat.id, edit_msg=call.message)

# ─────────────────────────────────────────
#  TXT ফাইল push (next_step callback)
# ─────────────────────────────────────────
def _wait_for_txt_file(message):
    """Admin এর পাঠানো .txt ফাইল প্রসেস করুন।"""
    if not message.document:
        bot.reply_to(message, "❌ ফাইল পাঠানো হয়নি। /admin দিয়ে আবার চেষ্টা করুন।",
                     reply_markup=main_menu_keyboard(True))
        return

    doc = message.document
    if not doc.file_name.endswith(".txt"):
        bot.reply_to(message, "❌ শুধু .txt ফাইল পাঠান!",
                     reply_markup=main_menu_keyboard(True))
        return

    file_info  = bot.get_file(doc.file_id)
    downloaded = bot.download_file(file_info.file_path)
    content    = downloaded.decode("utf-8", errors="ignore")

    lines = [l.strip().replace("+", "") for l in content.splitlines() if l.strip()]
    valid = [l for l in lines if l.isdigit() and 7 <= len(l) <= 15]

    if not valid:
        bot.reply_to(message, "❌ কোনো বৈধ নম্বর পাওয়া যায়নি!",
                     reply_markup=main_menu_keyboard(True))
        return

    numbers_db = get_numbers()
    old_count  = len(numbers_db)
    for num in valid:
        numbers_db[num] = {"added": int(time.time())}
    save_json(NUMBERS_FILE, numbers_db)
    new_count = len(numbers_db) - old_count

    # দেশ অনুযায়ী কাউন্ট
    country_counts = {}
    for num in valid:
        _, country_name, _ = get_flag_and_country(num)
        country_counts[country_name] = country_counts.get(country_name, 0) + 1

    country_lines = []
    for country, cnt in sorted(country_counts.items()):
        flag_val = "🌐"
        for num in valid:
            fl, cn, _ = get_flag_and_country(num)
            if cn == country:
                flag_val = fl
                break
        country_lines.append(f"  {flag_val} {country}: <b>{cnt}টি</b>")

    text = (
        "✅ <b>নম্বর পুশ সফল!</b>\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        f"📥 মোট পাঠানো:     <b>{len(valid)}</b>\n"
        f"🆕 নতুন যোগ:       <b>{new_count}</b>\n"
        f"📦 ডেটাবেজে মোট:  <b>{len(numbers_db)}</b>\n\n"
        "🌍 <b>দেশ অনুযায়ী:</b>\n"
        + "\n".join(country_lines)
    )
    bot.reply_to(message, text, parse_mode="HTML",
                 reply_markup=main_menu_keyboard(True))

# ─────────────────────────────────────────
#  BAN / UNBAN
# ─────────────────────────────────────────
def do_ban(message):
    try:
        uid    = int(message.text.strip())
        banned = get_banned()
        if uid in banned:
            bot.send_message(message.chat.id,
                             f"⚠️ User <code>{uid}</code> আগেই ban করা আছে।",
                             parse_mode="HTML", reply_markup=main_menu_keyboard(True))
            return
        banned.append(uid)
        save_json(BANNED_FILE, banned)
        bot.send_message(message.chat.id,
                         f"✅ User <code>{uid}</code> সফলভাবে ban করা হয়েছে।",
                         parse_mode="HTML", reply_markup=main_menu_keyboard(True))
        try:
            bot.send_message(uid, "🚫 আপনাকে এই বট থেকে ban করা হয়েছে।")
        except Exception:
            pass
    except ValueError:
        bot.send_message(message.chat.id, "❌ বৈধ User ID দিন!",
                         reply_markup=main_menu_keyboard(True))

def do_unban(message):
    try:
        uid    = int(message.text.strip())
        banned = get_banned()
        if uid not in banned:
            bot.send_message(message.chat.id,
                             f"⚠️ User <code>{uid}</code> ban তালিকায় নেই।",
                             parse_mode="HTML", reply_markup=main_menu_keyboard(True))
            return
        banned.remove(uid)
        save_json(BANNED_FILE, banned)
        bot.send_message(message.chat.id,
                         f"✅ User <code>{uid}</code> unban করা হয়েছে।",
                         parse_mode="HTML", reply_markup=main_menu_keyboard(True))
        try:
            bot.send_message(uid, "✅ আপনার ban তুলে নেওয়া হয়েছে। বট ব্যবহার করতে পারবেন।")
        except Exception:
            pass
    except ValueError:
        bot.send_message(message.chat.id, "❌ বৈধ User ID দিন!",
                         reply_markup=main_menu_keyboard(True))

# ─────────────────────────────────────────
#  📢 BROADCAST — সকল ইউজারকে মেসেজ
# ─────────────────────────────────────────
def do_broadcast(message):
    """Admin এর মেসেজ সব ইউজারকে পাঠান।"""
    users = get_users()
    if not users:
        bot.reply_to(message, "📭 কোনো ইউজার নেই!",
                     reply_markup=main_menu_keyboard(True))
        return

    success = 0
    failed  = 0

    # প্রগ্রেস মেসেজ
    status_msg = bot.send_message(
        message.chat.id,
        f"📢 Broadcast শুরু হচ্ছে...\nমোট ইউজার: <b>{len(users)}</b>",
        parse_mode="HTML"
    )

    for uid_str, uinfo in users.items():
        uid = int(uid_str)
        if uid in get_banned():
            continue
        try:
            # যেকোনো ধরনের মেসেজ ফরওয়ার্ড করুন
            bot.copy_message(uid, message.chat.id, message.message_id)
            success += 1
        except Exception:
            failed += 1

    # রেজাল্ট আপডেট
    try:
        bot.edit_message_text(
            f"📢 <b>Broadcast সম্পন্ন!</b>\n"
            f"━━━━━━━━━━━━━━━━━━\n\n"
            f"✅ সফল:   <b>{success}</b>\n"
            f"❌ ব্যর্থ: <b>{failed}</b>\n"
            f"📊 মোট:   <b>{success + failed}</b>",
            status_msg.chat.id, status_msg.message_id,
            parse_mode="HTML",
            reply_markup=main_menu_keyboard(True)
        )
    except Exception:
        pass

# ═══════════════════════════════════════════════
#  📡 FAST SMS FORWARDING
#  মিলিসেকেন্ডে অন্য গ্রুপ/চ্যানেল থেকে ফরওয়ার্ড
# ═══════════════════════════════════════════════

def _show_forward_setup(chat_id):
    cfg    = get_forward_config()
    status = "✅ চালু" if cfg["active"] else "❌ বন্ধ"

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("✅ চালু করুন",         callback_data="fwd_on"),
        types.InlineKeyboardButton("❌ বন্ধ করুন",          callback_data="fwd_off"),
        types.InlineKeyboardButton("📥 Source Chat সেট",   callback_data="fwd_set_source"),
        types.InlineKeyboardButton("📤 Target Chat সেট",   callback_data="fwd_set_target"),
        types.InlineKeyboardButton("🔙 Admin Panel",        callback_data="adm_back"),
    )
    bot.send_message(
        chat_id,
        f"📡 <b>Fast SMS Forwarding</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n\n"
        f"⚡ স্ট্যাটাস: <b>{status}</b>\n"
        f"📥 Source:   <code>{cfg.get('source','সেট নেই')}</code>\n"
        f"📤 Target:   <code>{cfg.get('target','সেট নেই')}</code>\n\n"
        f"<i>Source চ্যাট এর যেকোনো মেসেজ মিলিসেকেন্ডে Target-এ ফরওয়ার্ড হবে।</i>",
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
        bot.answer_callback_query(call.id, "✅ Forwarding চালু হয়েছে!")

    elif call.data == "fwd_off":
        cfg["active"] = False
        save_json(FORWARD_FILE, cfg)
        bot.answer_callback_query(call.id, "❌ Forwarding বন্ধ করা হয়েছে!")

    elif call.data == "fwd_set_source":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            "📥 <b>Source Chat ID দিন</b>\n\n"
            "যে গ্রুপ/চ্যানেল থেকে ফরওয়ার্ড করবেন তার Chat ID:\n"
            "<i>(উদাহরণ: -1001234567890)</i>",
            parse_mode="HTML",
            reply_markup=types.ForceReply(selective=True)
        )
        bot.register_next_step_handler(msg, _set_source_chat)
        return

    elif call.data == "fwd_set_target":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(
            call.message.chat.id,
            "📤 <b>Target Chat ID দিন</b>\n\n"
            "যে গ্রুপ/চ্যানেলে ফরওয়ার্ড করবেন তার Chat ID:\n"
            "<i>(উদাহরণ: -1009876543210)</i>",
            parse_mode="HTML",
            reply_markup=types.ForceReply(selective=True)
        )
        bot.register_next_step_handler(msg, _set_target_chat)
        return

def _set_source_chat(message):
    cfg          = get_forward_config()
    cfg["source"] = message.text.strip()
    save_json(FORWARD_FILE, cfg)
    bot.send_message(message.chat.id,
                     f"✅ Source সেট হয়েছে: <code>{cfg['source']}</code>",
                     parse_mode="HTML", reply_markup=main_menu_keyboard(True))

def _set_target_chat(message):
    cfg          = get_forward_config()
    cfg["target"] = message.text.strip()
    save_json(FORWARD_FILE, cfg)
    bot.send_message(message.chat.id,
                     f"✅ Target সেট হয়েছে: <code>{cfg['target']}</code>",
                     parse_mode="HTML", reply_markup=main_menu_keyboard(True))

# ─────────────────────────────────────────
#  ⚡ FAST AUTO FORWARD — handler
#  Source চ্যাট থেকে Target-এ instant forward
# ─────────────────────────────────────────
def _should_fast_forward(message) -> bool:
    """এই মেসেজ forward করা দরকার কিনা চেক।"""
    cfg = get_forward_config()
    if not cfg.get("active"):
        return False
    source = cfg.get("source")
    if not source:
        return False
    return str(message.chat.id) == str(source)

@bot.channel_post_handler(func=_should_fast_forward)
def fast_forward_channel(message):
    _do_fast_forward(message)

@bot.message_handler(
    content_types=["text", "photo", "video", "audio", "document",
                   "sticker", "voice", "video_note", "location", "contact"],
    func=_should_fast_forward
)
def fast_forward_group(message):
    _do_fast_forward(message)

def _do_fast_forward(message):
    """মিলিসেকেন্ডে ফরওয়ার্ড — thread ব্লক না করে।"""
    cfg    = get_forward_config()
    target = cfg.get("target")
    if not target:
        return

    def _send():
        try:
            # copy_message: ফরওয়ার্ড মার্ক ছাড়া পাঠায় (স্বাভাবিক মেসেজের মতো)
            bot.copy_message(
                chat_id      = target,
                from_chat_id = message.chat.id,
                message_id   = message.message_id
            )
        except Exception as e:
            print(f"[FastForward] Error: {e}")

    # থ্রেডে পাঠান — কোনো delay নেই
    threading.Thread(target=_send, daemon=True).start()

# ─────────────────────────────────────────
#  Document handler (ব্যবহারকারীর ফাইল) —
#  শুধু admin-এর .txt push ছাড়া বাকিটা ignore
# ─────────────────────────────────────────
@bot.message_handler(content_types=["document"])
def handle_document(message):
    if message.from_user.id in ADMIN_IDS:
        _wait_for_txt_file(message)

# ─────────────────────────────────────────
#  Fallback — অন্য মেসেজ
# ─────────────────────────────────────────
@bot.message_handler(func=lambda m: True)
@not_banned
def fallback_handler(message):
    register_user(message.from_user)
    is_admin = _is_admin(message)
    bot.send_message(
        message.chat.id,
        "❓ বুঝতে পারিনি। নিচের মেনু ব্যবহার করুন 👇",
        reply_markup=main_menu_keyboard(is_admin)
    )

# ─────────────────────────────────────────
#  POLLING — infinite retry
# ─────────────────────────────────────────
if __name__ == "__main__":
    print("\33[1;32m✔ Bot started!\33[m")
    while True:
        try:
            bot.infinity_polling(
                timeout=20,
                long_polling_timeout=15,
                logger_level=None
            )
        except Exception as e:
            print(f"[Polling Error] {e} — Retrying in 3s...")
            time.sleep(3)
