import asyncio
import sqlite3
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, WebAppInfo

# --- SOZLAMALAR (SHU YERNI O'ZGARTIRING) ---
BOT_TOKEN = "9119458069:AAEgGFWFGMMl6vWEMiAeZBF_f0pYd9h0HnM"
ADMIN_ID = 8777364477
KARTA_RAQAM = "6262910222888828 (CH X)"
WEBAPP_URL = "https://google.com"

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

# --- /START VA REFERAL ---
@dp.message(Command("start"))
async def start_cmd(message: types.Message):
    user_id = message.from_user.id
    args = message.text.split()
    ref_id = int(args[1]) if len(args) > 1 and args[1].isdigit() and int(args[1]) != user_id else None

    is_new = add_user(user_id, ref_id)
    if is_new and ref_id and get_user(ref_id):
        update_balance(ref_id, 1000)
        try:
            await bot.send_message(
                ref_id,
                f"🎉 <b>Yangi referal!</b>\n{message.from_user.full_name} sizning havolangiz orqali botga qo'shildi.\n💰 Balansingizga <b>+1 000 so'm</b> qo'shildi.",
                parse_mode="HTML"
            )
        except:
            pass

    await message.answer("👋 Xush kelibsiz! Kerakli bo'limni tanlang:", reply_markup=main_menu())

# --- TUGMALAR ---
@dp.message(F.text == "🆔 TG ID")
async def show_id(message: types.Message):
    user = get_user(message.from_user.id)
    balans = user[1] if user else 0
    await message.answer(
        f"🆔 Sizning ID: <code>{message.from_user.id}</code>\n💰 Balansingiz: <b>{balans:,} so'm</b>",
        parse_mode="HTML"
    )

@dp.message(F.text == "💳 Balans to'ldirish")
async def top_up(message: types.Message):
    await message.answer(
        f"💳 To'lov uchun karta:\n<code>{KARTA_RAQAM}</code>\n\n"
        f"To'lov qilgach, <b>chek rasmini</b> shu yerga yuboring. Admin tekshirib balansingizni to'ldirib beradi.",
        parse_mode="HTML"
    )

@dp.message(F.text == "👥 Referal")
async def referral_link(message: types.Message):
    bot_info = await bot.get_me()
    link = f"https://t.me{bot_info.username}?start={message.from_user.id}"
    await message.answer(
        f"👥 Do'stlaringizni taklif qiling va har bir do'stingiz uchun <b>1 000 so'm</b> ishlang!\n\n"
        f"🔗 Sizning havolangiz:\n<code>{link}</code>",
        parse_mode="HTML"
    )

@dp.message(F.text == "📜 Xarid qoidasi")
async def rules(message: types.Message):
    await message.answer("📜 <b>Xarid qoidasi:</b>\n1. Balansingizni to'ldiring.\n2. 'Xarid qilish' tugmasi orqali mahsulotni tanlang.\n3. Fayl avtomatik tarzda yuboriladi.", parse_mode="HTML")

@dp.message(F.text == "👨‍💻 Adminga murojaat")
async def support(message: types.Message):
    await message.answer("👨‍💻 Savol va takliflar uchun adminga yozing: @admin_username")

# --- CHEK RASMINI ADMINGA YUBORISH ---
@dp.message(F.photo)
async def handle_receipt(message: types.Message):
    user_id = message.from_user.id
    caption = (
        f"🧾 <b>Yangi to'lov cheki!</b>\n"
        f"👤 Foydalanuvchi: {message.from_user.full_name}\n"
        f"🆔 ID: <code>{user_id}</code>\n\n"
        f"Hisobni to'ldirish uchun nusxalab yuboring:\n<code>/add {user_id} 20000</code>"
    )
    await bot.send_photo(ADMIN_ID, photo=message.photo[-1].file_id, caption=caption, parse_mode="HTML")
    await message.answer("✅ Chek adminga yuborildi. Tez orada hisobingiz to'ldiriladi!")

# --- ADMIN BALANS TO'LDIRISHI ---
@dp.message(Command("add"))
async def admin_add_balance(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        _, target_id, amount = message.text.split()
        target_id = int(target_id)
        amount = int(amount)
        if not get_user(target_id):
            add_user(target_id)
        update_balance(target_id, amount)
        await message.answer(f"✅ ID <code>{target_id}</code> hisobiga <b>{amount:,} so'm</b> qo'shildi!", parse_mode="HTML")
        await bot.send_message(target_id, f"💰 Hisobingiz admin tomonidan <b>+{amount:,} so'm</b>ga to'ldirildi!", parse_mode="HTML")
    except Exception:
        await message.answer("❌ Xato format! To'g'ri yozish: <code>/add 123456789 20000</code>", parse_mode="HTML")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
  
