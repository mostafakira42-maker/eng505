import requests
from bs4 import BeautifulSoup
import json
import telegram
from telegram.ext import Application, CommandHandler
import asyncio
import schedule
import time
import threading
from datetime import datetime

# إعدادات تيليجرام (عدلها ببياناتك)
TELEGRAM_TOKEN = '8051584200:AAFdS85uWJSMVBffj2gGEhOUXsonK-QveTI'  # حط الـ Token من @BotFather
SITE_URL = 'https://scu.eg/الأخبار/'
STATE_FILE = 'last_articles.json'

# إعداد البوت
application = Application.builder().token(TELEGRAM_TOKEN).build()

def load_last_articles():
    """تحميل آخر مقالات من الملف"""
    try:
        with open(STATE_FILE, 'r', encoding='utf-8') as f:
            return set(json.load(f))
    except FileNotFoundError:
        return set()

def save_last_articles(articles):
    """حفظ المقالات في الملف"""
    with open(STATE_FILE, 'w', encoding='utf-8') as f:
        json.dump(list(articles), f, ensure_ascii=False, indent=4)

def fetch_articles():
    """جلب المقالات من الصفحة"""
    try:
        response = requests.get(SITE_URL)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        
        articles = []
        # افترض العناوين في <h3> أو <h2> (عدل لو لازم بناءً على بنية الصفحة)
        title_elements = soup.find_all('h3')  # أو 'h2'، أو 'div.post-title a'
        for elem in title_elements[:10]:  # أحدث 10 مقالات
            title = elem.get_text(strip=True)
            link = elem.find('a')
            if link:
                full_link = link.get('href')
                if full_link.startswith('/'):
                    full_link = 'https://scu.eg' + full_link
                articles.append({'title': title, 'url': full_link})
        
        # لو مفيش h3، جرب selector آخر
        if not articles:
            links = soup.find_all('a', href=True)
            for link in links[:10]:
                if 'news' in link.get('href', '').lower() or len(link.get_text(strip=True)) > 10:
                    articles.append({'title': link.get_text(strip=True), 'url': link['href']})
        
        return [(a['title'], a['url']) for a in articles]
    except Exception as e:
        print(f'خطأ في جلب الأخبار: {e}')
        return []

async def send_notification(chat_id, new_articles):
    """إرسال إشعار عبر تيليجرام"""
    if not new_articles:
        return
    
    message = f'أخبار جديدة من SCU - {datetime.now().strftime("%Y-%m-%d %H:%M")}:\n\n'
    for title, url in new_articles:
        message += f'- {title}\n  رابط: {url}\n\n'
    
    try:
        await application.bot.send_message(chat_id=chat_id, text=message)
        print(f'تم إرسال إشعار بـ {len(new_articles)} خبر جديد إلى {chat_id}.')
    except Exception as e:
        print(f'خطأ في الإرسال إلى {chat_id}: {e}')

async def start(update, context):
    """معالجة أمر /start"""
    chat_id = update.message.chat_id
    articles = fetch_articles()
    
    if articles:
        latest_article = articles[0]  # أول خبر (الأحدث)
        message = f'آخر خبر من SCU:\n\n- {latest_article[0]}\n  رابط: {latest_article[1]}'
        await context.bot.send_message(chat_id=chat_id, text=message)
    else:
        await context.bot.send_message(chat_id=chat_id, text='مفيش أخبار متاحة حاليًا.')

def check_for_new_articles():
    """التحقق من الأخبار الجديدة"""
    print(f'التحقق في {datetime.now().strftime("%Y-%m-%d %H:%M")}')
    last_articles = load_last_articles()
    current_articles = fetch_articles()
    current_set = set(current_articles)
    
    new_articles = [(title, url) for title, url in current_articles if (title, url) not in last_articles]
    
    if new_articles:
        print(f'وجد {len(new_articles)} خبر جديد!')
        # إرسال إشعار لكل مستخدم (في الوقت الحالي، افترض مستخدم واحد، يمكن تخزين chat_ids في ملف لاحقًا)
        asyncio.run_coroutine_threadsafe(
            send_notification(CHAT_ID, new_articles), 
            application.loop
        )
        last_articles.update(new_articles)
        save_last_articles(last_articles)
    else:
        print('مفيش أخبار جديدة.')

def run_scheduler():
    """تشغيل المجدول في خيط منفصل"""
    schedule.every(1).hours.do(check_for_new_articles)  # تحقق كل ساعة
    while True:
        schedule.run_pending()
        time.sleep(60)

async def main():
    """تشغيل البوت والمجدول"""
    # إضافة معالج أمر /start
    application.add_handler(CommandHandler('start', start))
    
    # بدء البوت
    await application.initialize()
    await application.start()
    await application.updater.start_polling()
    
    # تشغيل المجدول في خيط منفصل
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    
    # إبقاء البوت يعمل
    try:
        while True:
            await asyncio.sleep(3600)  # انتظار ساعة
    except KeyboardInterrupt:
        await application.stop()
        await application.updater.stop()

if __name__ == '__main__':
    # تعريف CHAT_ID (حط الـ Chat ID بتاعك هنا بعد ما تجيبه)
    CHAT_ID = '6297126864'  # عدله بعد ما تجيب الـ Chat ID
    
    # تشغيل الكود
    asyncio.run(main())