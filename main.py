import re
import asyncio
import os
import json
import logging
from datetime import datetime
from telethon import TelegramClient, events, Button, errors

# ==========================================
# --- ⚙️ CONFIGURATION & SECURITY ---
# ==========================================
API_ID = 30884288
API_HASH = "5d6a0065aca041de939646fbf6a6f947"
BOT_TOKEN = "7970781445:AAGKB-rxlS5K8RTZ5EFXe_Eexq-3okxkjBo"
ADMIN_ID = 6236188588
LOG_CHANNEL = -1003583418972
BOT_NAME = "Yuta Nun"

# ==========================================
# --- 📂 ADVANCED DATABASE SYSTEM ---
# ==========================================
DB_FILE = "yuta_master_db.json"

def init_db():
    if os.path.exists(DB_FILE):
        return json.load(open(DB_FILE, "r", encoding="utf-8"))
    return {
        "stock": {},
        "users": {}, # {uid: {"lang": "en", "balance": 0, "orders": 0, "banned": False}}
        "orders": {},
        "stats": {"total_sales": 0, "total_revenue": 0},
        "settings": {"maintenance": False, "welcome_msg": "Default"}
    }

db = init_db()
def save_db():
    json.dump(db, open(DB_FILE, "w", encoding="utf-8"), indent=4)

# ==========================================
# --- 🌐 MULTI-LANGUAGE ENGINE ---
# ==========================================
STRINGS = {
    "ar": {
        "welcome": "👑 **مرحباً بك في نظام {0}**\n\n🔹 نظام سحب الأرقام العالمي الأكثر استقراراً.\n🔹 يمكنك اختيار الدولة وسحب الرقم وانتظار الكود.",
        "status": "📊 الإحصائيات",
        "stock": "📦 المخزن",
        "lang_btn": "🇺🇸 Switch to English",
        "get_num": "🎲 سحب رقم جديد",
        "wait_code": "⏳ جاري انتظار وصول الكود للرقم `{0}`...\n\n🆔 رقم الطلب: `#{1}`",
        "no_stock": "⚠️ عذراً، هذه الدولة غير متوفرة حالياً.",
        "admin_p": "🛠 لوحة تحكم الإدارة",
        "order_done": "🎉 تم استلام الكود!\n📱 الرقم: `{0}`\n🔑 الكود: `{1}`",
        "order_log": "💎 **تفعيل جديد بنجاح**\n━━━━━━━━━━━━━━\n✅ الحالة: تم التفعيل\n📱 الرقم: `{0}`\n🔑 الكود: `{1}`\n━━━━━━━━━━━━━━"
    },
    "en": {
        "welcome": "👑 **Welcome to {0} System**\n\n🔹 The most stable global SMS activation system.\n🔹 Select your country, get a number, and wait for the code.",
        "status": "📊 Statistics",
        "stock": "📦 Stock",
        "lang_btn": "🇪🇬 التغيير للعربية",
        "get_num": "🎲 Get New Number",
        "wait_code": "⏳ Waiting for SMS for `{0}`...\n\n🆔 Order ID: `#{1}`",
        "no_stock": "⚠️ Sorry, this country is out of stock!",
        "admin_p": "🛠 Admin Control Panel",
        "order_done": "🎉 SMS Received!\n📱 Number: `{0}`\n🔑 Code: `{1}`",
        "order_log": "💎 **New Activation Success**\n━━━━━━━━━━━━━━\n✅ Status: Activated\n📱 Number: `{0}`\n🔑 Code: `{1}`\n━━━━━━━━━━━━━━"
    }
}

COUNTRIES = {
    "us": {"name": "Jm", "flag": "🇯🇲"},
    "uk": {"name": "is", "flag": "🇮🇱"},
    "ru": {"name": "Russia", "flag": "🇷🇺"},
    "eg": {"name": "Egypt", "flag": "🇪🇬"},
    "fr": {"name": "Li", "flag": "🇱🇾"},
    "de": {"name": "Germany", "flag": "🇩🇪"}
}

# ==========================================
# --- 🚀 CLIENT INITIALIZATION ---
# ==========================================
bot = TelegramClient('yuta_session_pro', API_ID, API_HASH).start(bot_token=BOT_TOKEN)

# ==========================================
# --- 🛠 HELPERS ---
# ==========================================
def get_user(uid):
    uid = str(uid)
    if uid not in db["users"]:
        db["users"][uid] = {"lang": "ar", "balance": 0, "orders": 0, "banned": False}
        save_db()
    return db["users"][uid]

# ==========================================
# --- 🎭 CORE HANDLERS ---
# ==========================================

@bot.on(events.NewMessage(pattern='/start'))
async def start_handler(event):
    user = get_user(event.sender_id)
    if user["banned"]: return
    
    lang = user["lang"]
    text = STRINGS[lang]["welcome"].format(BOT_NAME)
    
    # بناء الأزرار بشكل احترافي
    buttons = []
    row = []
    for code, info in COUNTRIES.items():
        count = len(db["stock"].get(code, []))
        row.append(Button.inline(f"{info['flag']} {info['name']} ({count})", f"get_{code}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row: buttons.append(row)
    
    buttons.append([Button.inline(STRINGS[lang]["lang_btn"], "toggle_lang")])
    
    if event.sender_id == ADMIN_ID:
        buttons.append([Button.inline(STRINGS[lang]["admin_p"], "admin_main")])
        
    await event.respond(text, buttons=buttons)

@bot.on(events.CallbackQuery)
async def callback_handler(event):
    uid = str(event.sender_id)
    user = get_user(uid)
    if user["banned"]: return
    
    data = event.data.decode()
    lang = user["lang"]

    if data == "toggle_lang":
        user["lang"] = "en" if lang == "ar" else "ar"
        save_db()
        await start_handler(event)

    elif data.startswith("get_"):
        code = data.split("_")[1]
        if not db["stock"].get(code):
            return await event.answer(STRINGS[lang]["no_stock"], alert=True)
        
        num = db["stock"][code].pop(0)
        order_id = str(len(db["orders"]) + 10000)
        db["orders"][order_id] = {"uid": uid, "num": num, "time": str(datetime.now())}
        save_db()
        
        await event.edit(STRINGS[lang]["wait_code"].format(num, order_id), 
                         buttons=[Button.inline("❌ Cancel / Cancel", f"cancel_{order_id}")])
        
        # إشعار الأدمن فوراً
        await bot.send_message(ADMIN_ID, f"🆕 **طلب جديد**\n\nرقم الطلب: `{order_id}`\nالرقم: `{num}`\nالمستخدم: `{uid}`\n\nللإرسال: `/send {order_id} كود`",
                               buttons=[Button.inline("✅ إرسال كود", f"input_{order_id}")])

    elif data == "admin_main" and event.sender_id == ADMIN_ID:
        await event.edit("🛠 **لوحة تحكم النظام العملاق**", buttons=[
            [Button.inline("➕ إضافة أرقام (Bulk)", "adm_add"), Button.inline("📢 إذاعة", "adm_cast")],
            [Button.inline("📊 إحصائيات", "adm_stats"), Button.inline("🚫 حظر مستخدم", "adm_ban")],
            [Button.inline("⬅️ رجوع", "back_home")]
        ])

    elif data == "back_home":
        await start_handler(event)

# ==========================================
# --- ⚡️ ADMIN COMMANDS & LOGIC ---
# ==========================================

@bot.on(events.NewMessage(pattern='/send'))
async def send_code_cmd(event):
    if event.sender_id != ADMIN_ID: return
    try:
        args = event.text.split()
        oid = args[1]
        code = args[2]
        if oid in db["orders"]:
            order = db["orders"][oid]
            u_id = int(order["uid"])
            num = order["num"]
            u_lang = db["users"][str(u_id)]["lang"]
            
            # إرسال للمستخدم
            await bot.send_message(u_id, STRINGS[u_lang]["order_done"].format(num, code))
            
            # إرسال للقناة
            log = STRINGS["en"]["order_log"].format(num, code)
            await bot.send_message(LOG_CHANNEL, log)
            
            db["stats"]["total_sales"] += 1
            del db["orders"][oid]
            save_db()
            await event.respond("✅ تم إرسال الكود بنجاح.")
    except Exception as e:
        await event.respond(f"❌ خطأ: {e}")

@bot.on(events.CallbackQuery(data=re.compile(b"adm_add")))
async def add_stock_process(event):
    if event.sender_id != ADMIN_ID: return
    async with bot.conversation(ADMIN_ID) as conv:
        await conv.send_message("📥 أرسل الأرقام الآن بصيغة `الدولة:الرقم`\nمثال:\n`us:+12345` \n`eg:+20123` \n(كل رقم في سطر)")
        msg = await conv.get_response()
        lines = msg.text.splitlines()
        count = 0
        for line in lines:
            if ":" in line:
                c, n = line.split(":", 1)
                c = c.strip().lower()
                if c in COUNTRIES:
                    if c not in db["stock"]: db["stock"][c] = []
                    db["stock"][c].append(n.strip())
                    count += 1
        save_db()
        await conv.send_message(f"✅ تمت إضافة {count} رقم بنجاح!")

# ==========================================
# --- 🛡 ERROR HANDLING & AUTO-RESTART ---
# ==========================================
async def main():
    print(f"✅ {BOT_NAME} System Started Successfully.")
    await bot.run_until_disconnected()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        logging.error(f"Fatal Error: {e}")
