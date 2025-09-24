import logging
import requests
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ========================
# 1. Настройки
# ========================
TELEGRAM_TOKEN = "8207736184:AAGImYPAk6_2nKRFDgk_pDhS_mJ1xh3zUeE"
BASE_URL = "https://www.goofish.com/search?q="

# ========================
# 2. Логирование
# ========================
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

# ========================
# 3. Парсер Goofish
# ========================
def parse_goofish(query="", max_price=None):
    url = f"{BASE_URL}{query}"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        resp.encoding = "utf-8"
    except Exception as e:
        logging.error(f"Ошибка при запросе: {e}")
        return []

    soup = BeautifulSoup(resp.text, "html.parser")
    results = []

    # Ищем все ссылки на товары
    for item in soup.select("a[href*='/item/']"):
        title = item.get_text(strip=True)
        if not title or len(title) < 3:
            continue

        price = "Не указана"
        price_tag = item.find(string=lambda t: "¥" in t)
        if price_tag:
            price = price_tag.strip()

        link = item["href"]
        if link.startswith("/"):
            link = "https://www.goofish.com" + link

        img_url = None
        img_tag = item.find("img")
        if img_tag and img_tag.get("src"):
            img_url = img_tag["src"]
            if img_url.startswith("/"):
                img_url = "https:" + img_url

        if max_price:
            try:
                price_num = int("".join(filter(str.isdigit, price)))
                if price_num > max_price:
                    continue
            except:
                pass

        results.append({
            "title": title,
            "price": price,
            "url": link,
            "image": img_url
        })

    return results[:15]

# ========================
# 4. Команды бота
# ========================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Я бот для поиска товаров на Goofish.\n\n"
        "📌 Отправь мне текстовый запрос (например: gucci, iphone).\n"
        "🛍 Я найду до 15 товаров и пришлю с фото, ценой и ссылкой."
    )

async def search_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.strip()
    if not query:
        await update.message.reply_text("❌ Введите запрос для поиска.")
        return

    await update.message.reply_text(f"🔎 Ищу товары по запросу: {query} ...")

    items = parse_goofish(query)
    if not items:
        await update.message.reply_text("❌ Ничего не найдено.")
        return

    for item in items:
        caption = f"🛒 {item['title']}\n💲 {item['price']}\n🔗 {item['url']}"
        if item["image"]:
            try:
                await update.message.reply_photo(photo=item["image"], caption=caption)
            except:
                await update.message.reply_text(caption)
        else:
            await update.message.reply_text(caption)

# ========================
# 5. Основной запуск
# ========================
def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_text))

    print("✅ Бот запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()
