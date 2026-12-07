import os
import asyncio
import sqlite3
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, WebAppInfo

# --- SOZLAMALAR (SHU 3 QATORNI O'ZGARTIRING) ---
BOT_TOKEN = "9119458069:AAEgGFWFGMMl6vWEMiAeZBF_f0pYd9h0HnM"
ADMIN_ID = 8777364477
KARTA_RAQAM = "6262910222888828 (CH X)"
WEBAPP_URL = "https://onrender.com"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- MA'LUMOTLAR BAZASI ---
conn = sqlite3.connect("shop.db")
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    balance INTEGER DEFAULT 0,
    referrer_id INTEGER
)
""")
conn.commit()

# --- MAHSULOTLAR RO'YXATI ---
PRODUCTS = [
    {"id": 1, "name": "VIP Kurs (To'liq)", "price": 15000, "content": "📦 Mana sizning mahsulotingiz: https://t.me"},
    {"id": 2, "name": "Maxsus Shablon", "price": 10000, "content": "📄 Shablon fayli kodi: VIP2026"},
    {"id": 3, "name": "Bepul Qo'llanma", "price": 0, "content": "🎁 Bepul qo'llanma muvaffaqiyatli olindi!"},
    {"id": 4, "name": "Premium Obuna", "price": 25000, "content": "🔑 Sizning kalitingiz: KEY-9988-7766"}
]

def get_user(user_id):
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    return cursor.fetchone()

def add_user(user_id, referrer_id=None):
    if not get_user(user_id):
        cursor.execute("INSERT INTO users (user_id, balance, referrer_id) VALUES (?, 0, ?)", (user_id, referrer_id))
        conn.commit()
        return True
    return False

def update_balance(user_id, amount):
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()

# --- ASOSIY MENYU ---
def main_menu():
    kb = [
        [KeyboardButton(text="🛒 Xarid qilish", web_app=WebAppInfo(url=WEBAPP_URL))],
        [KeyboardButton(text="💳 Balans to'ldirish"), KeyboardButton(text="🆔 TG ID")],
        [KeyboardButton(text="📜 Xarid qoidasi"), KeyboardButton(text="👨‍💻 Adminga murojaat")],
        [KeyboardButton(text="👥 Referal")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

@dp.message(Command("start"))
async def start_cmd(message: types.Message):
    user_id = message.from_user.id
    args = message.text.split()
    ref_id = int(args[1]) if len(args) > 1 and args[1].isdigit() and int(args[1]) != user_id else None

    if add_user(user_id, ref_id) and ref_id and get_user(ref_id):
        update_balance(ref_id, 1000)
        try:
            await bot.send_message(ref_id, "🎉 Yangi referal! Balansingizga +1 000 so'm qo'shildi.")
        except:
            pass
    await message.answer("👋 Xush kelibsiz! Kerakli bo'limni tanlang:", reply_markup=main_menu())

@dp.message(F.text == "🆔 TG ID")
async def show_id(message: types.Message):
    user = get_user(message.from_user.id)
    balans = user[1] if user else 0
    await message.answer(f"🆔 Sizning ID: <code>{message.from_user.id}</code>\n💰 Balansingiz: <b>{balans:,} so'm</b>", parse_mode="HTML")

@dp.message(F.text == "💳 Balans to'ldirish")
async def top_up(message: types.Message):
    await message.answer(f"💳 Karta:\n<code>{KARTA_RAQAM}</code>\n\nTo'lov chekini shu yerga yuboring.", parse_mode="HTML")

@dp.message(F.text == "👥 Referal")
async def referral_link(message: types.Message):
    bot_info = await bot.get_me()
    link = f"https://t.me{bot_info.username}?start={message.from_user.id}"
    await message.answer(f"👥 Har bir do'st uchun <b>1 000 so'm</b>!\n🔗 Havola:\n<code>{link}</code>", parse_mode="HTML")

@dp.message(F.text == "📜 Xarid qoidasi")
async def rules(message: types.Message):
    await message.answer("📜 1. Balansni to'ldiring.\n2. 'Xarid qilish' orqali tanlang.\n3. Tovar avtomatik keladi.")

@dp.message(F.text == "👨‍💻 Adminga murojaat")
async def support(message: types.Message):
    await message.answer("👨‍💻 Savollar uchun adminga murojaat qiling.")

@dp.message(F.photo)
async def handle_receipt(message: types.Message):
    uid = message.from_user.id
    caption = f"🧾 Yangi chek!\n👤 {message.from_user.full_name}\n🆔 ID: <code>{uid}</code>\n<code>/add {uid} 20000</code>"
    await bot.send_photo(ADMIN_ID, photo=message.photo[-1].file_id, caption=caption, parse_mode="HTML")
    await message.answer("✅ Chek adminga yuborildi!")

@dp.message(Command("add"))
async def admin_add(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        _, tid, amt = message.text.split()
        tid, amt = int(tid), int(amt)
        if not get_user(tid):
            add_user(tid)
        update_balance(tid, amt)
        await message.answer(f"✅ ID <code>{tid}</code> hisobiga +{amt:,} so'm qo'shildi!", parse_mode="HTML")
        await bot.send_message(tid, f"💰 Hisobingiz <b>+{amt:,} so'm</b>ga to'ldirildi!", parse_mode="HTML")
    except:
        await message.answer("❌ Format: <code>/add ID SUMMA</code>", parse_mode="HTML")

# --- MINI APP VEB-DO'KON SAHIFASI ---
HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://telegram.org"></script>
<style>
body{background:#0f0c1d;color:#fff;font-family:sans-serif;margin:0;padding:15px}
.header{background:#1b1633;padding:15px;border-radius:15px;display:flex;justify-content:space-between;align-items:center;margin-bottom:15px}
.bal{background:#7c3aed;padding:8px 14px;border-radius:10px;font-weight:bold}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.card{background:#1b1633;padding:14px;border-radius:15px;text-align:center}
.btn{background:#7c3aed;color:#fff;border:none;padding:10px;width:100%;border-radius:10px;margin-top:10px;font-weight:bold}
</style>
</head>
<body>
<div class="header"><div><b>🛍 Do'kon</b></div><div class="bal" id="bal">Yuklanmoqda...</div></div>
<div class="grid" id="list"></div>
<script>
const tg = window.Telegram.WebApp; tg.expand();
const uid = tg.initDataUnsafe?.user?.id || 0;
async function load(){
  const r = await fetch('/api/data?uid='+uid);
  const d = await r.json();
  document.getElementById('bal').innerText = d.balance.toLocaleString() + " so'm";
  document.getElementById('list').innerHTML = d.products.map(p => `
    <div class="card"><h4>${p.name}</h4><p>${p.price.toLocaleString()} so'm</p>
    <button class="btn" onclick="buy(${p.id})">Sotib olish</button></div>`).join('');
}
async function buy(pid){
  const r = await fetch('/api/buy', {method:'POST', body:JSON.stringify({uid, pid})});
  const d = await r.json();
  alert(d.msg); load();
}
load();
</script>
</body>
</html>
"""

async def index(request):
    return web.Response(text=HTML_PAGE, content_type='text/html')

async def api_data(request):
    uid = int(request.query.get('uid', 0))
    user = get_user(uid)
    bal = user[1] if user else 0
    return web.json_response({"balance": bal, "products": PRODUCTS})

async def api_buy(request):
    data = await request.json()
    uid, pid = int(data['uid']), int(data['pid'])
    user = get_user(uid)
    prod = next((p for p in PRODUCTS if p['id'] == pid), None)
    if not user or not prod:
        return web.json_response({"msg": "❌ Avval botga /start bosing!"})
    if user[1] < prod['price']:
        return web.json_response({"msg": "❌ Mablag' yetarli emas! Balansni to'ldiring."})
    update_balance(uid, -prod['price'])
    await bot.send_message(uid, f"✅ <b>Xaridingiz uchun rahmat!</b>\n📦 {prod['name']}\n\n{prod['content']}", parse_mode="HTML")
    return web.json_response({"msg": "✅ Sotib olindi! Mahsulot botga yuborildi."})

async def main():
    app = web.Application()
    app.router.add_get('/', index)
    app.router.add_get('/api/data', api_data)
    app.router.add_post('/api/buy', api_buy)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
    
  
