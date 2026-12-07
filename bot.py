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
cursor.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    price INTEGER,
    cat TEXT,
    content TEXT
)
""")
conn.commit()

# Boshlang'ich namunaviy mahsulotlar (bo'sh bo'lsa qo'shiladi)
cursor.execute("SELECT COUNT(*) FROM products")
if cursor.fetchone()[0] == 0:
    sample_products = [
        ("VIP Sozlamalar Paketi", 15000, "top", "📦 Fayl havolasi: https://t.me"),
        ("Yangi Pro Konfiguratsiya", 20000, "yangi", "📄 Maxsus kod: PRO-2026-VIP"),
        ("Bepul Sinov To'plami", 0, "tekin", "🎁 Bepul to'plam muvaffaqiyatli olindi!"),
        ("Tezkor VPN Kaliti (1 oy)", 25000, "vpn", "🔑 VLESS/Outline kalit: vless://namuna-kalit")
    ]
    cursor.executemany("INSERT INTO products (name, price, cat, content) VALUES (?, ?, ?, ?)", sample_products)
    conn.commit()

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
    await message.answer(f"👥 Har bir do'st uchun <b>1 000 so'm</b>!\n🔗 Havola:\n{link}", parse_mode="HTML")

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

# --- ADMIN BUYRUQLARI ---
@dp.message(Command("add"))
async def admin_add_balance(message: types.Message):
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

@dp.message(Command("addprod"))
async def admin_add_product(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        # Format: /addprod Nomi | Narxi | Kategoriya | Tovar matni yoki havolasi
        raw = message.text.replace("/addprod ", "", 1)
        name, price, cat, content = [x.strip() for x in raw.split("|")]
        cursor.execute("INSERT INTO products (name, price, cat, content) VALUES (?, ?, ?, ?)", (name, int(price), cat.lower(), content))
        conn.commit()
        await message.answer(f"✅ Yangi mahsulot qo'shildi!\n📦 <b>{name}</b> — {int(price):,} so'm", parse_mode="HTML")
    except:
        await message.answer("❌ Xato format!\nTo'g'ri yozish:\n<code>/addprod Tovar nomi | 15000 | top | Tovar havolasi yoki kodi</code>", parse_mode="HTML")

@dp.message(Command("delprod"))
async def admin_del_product(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        pid = int(message.text.split()[1])
        cursor.execute("DELETE FROM products WHERE id = ?", (pid,))
        conn.commit()
        await message.answer(f"🗑 ID {pid} mahsulot o'chirildi!")
    except:
        await message.answer("❌ Format: <code>/delprod ID</code>", parse_mode="HTML")

# --- MINI APP VEB-DO'KON SAHIFASI (1-RASMDAGI DIZAYN) ---
HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://telegram.org"></script>
<style>
body{background:#0b0914;color:#fff;font-family:sans-serif;margin:0;padding:14px}
.top{background:linear-gradient(135deg,#1d1636,#130f26);padding:16px;border-radius:18px;display:flex;justify-content:space-between;align-items:center;border:1px solid #2e2459;margin-bottom:14px}
.bal-box{background:#120e24;padding:8px 14px;border-radius:12px;border:1px solid #3b2d71;text-align:right}
.bal-val{color:#a78bfa;font-weight:bold;font-size:15px}
.cats{display:flex;gap:8px;overflow-x:auto;padding-bottom:10px;margin-bottom:10px}
.cat{background:#18132b;color:#ccc;border:1px solid #2b224f;padding:7px 14px;border-radius:20px;font-size:13px;white-space:nowrap}
.cat.active{background:#7c3aed;color:#fff;border-color:#7c3aed;font-weight:bold}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.card{background:#161129;padding:14px;border-radius:16px;border:1px solid #281f4a;display:flex;flex-direction:column;justify-content:space-between}
.badge{background:#2d1f5e;color:#c4b5fd;font-size:11px;padding:3px 8px;border-radius:8px;align-self:flex-start;margin-bottom:8px;text-transform:uppercase}
.title{font-weight:bold;font-size:14px;margin-bottom:6px}
.price{color:#34d399;font-weight:bold;font-size:14px;margin-bottom:10px}
.btn{background:linear-gradient(90deg,#7c3aed,#6d28d9);color:#fff;border:none;padding:10px;width:100%;border-radius:11px;font-weight:bold;font-size:13px}
</style>
</head>
<body>
<div class="top">
  <div><div style="font-size:18px;font-weight:bold">🛍 Do'kon</div><div style="font-size:12px;color:#9ca3af">Avtomatik yetkazish</div></div>
  <div class="bal-box"><div style="font-size:11px;color:#9ca3af">Balansingiz</div><div class="bal-val" id="bal">0 so'm</div></div>
</div>
<div class="cats">
  <button class="cat active" onclick="filterCat('all',this)">Barchasi</button>
  <button class="cat" onclick="filterCat('yangi',this)">Yangi</button>
  <button class="cat" onclick="filterCat('top',this)">Top</button>
  <button class="cat" onclick="filterCat('tekin',this)">Tekin</button>
  <button class="cat" onclick="filterCat('vpn',this)">VPN</button>
</div>
<div class="grid" id="list"></div>
<script>
const tg = window.Telegram.WebApp; tg.expand();
const uid = tg.initDataUnsafe?.user?.id || 0;
let allProducts = [];
async function load(){
  const r = await fetch('/api/data?uid='+uid);
  const d = await r.json();
  document.getElementById('bal').innerText = d.balance.toLocaleString() + " so'm";
  allProducts = d.products;
  render(allProducts);
}
function render(items){
  document.getElementById('list').innerHTML = items.map(p => `
    <div class="card">
      <div><div class="badge">#${p.id} • ${p.cat}</div><div class="title">${p.name}</div></div>
      <div><div class="price">${p.price === 0 ? 'BEPUL' : p.price.toLocaleString() + " so'm"}</div>
      <button class="btn" onclick="buy(${p.id})">Sotib olish</button></div>
    </div>`).join('');
}
function filterCat(c, el){
  document.querySelectorAll('.cat').forEach(b=>b.classList.remove('active'));
  el.classList.add('active');
  render(c === 'all' ? allProducts : allProducts.filter(p => p.cat === c));
    }
        
