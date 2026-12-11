import os
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import psycopg
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

TZ = ZoneInfo("Asia/Almaty")
REMIND_MIN = 10
DAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]

DB = dict(host=os.environ.get("DB_HOST", "localhost"),
          port=int(os.environ.get("DB_PORT", "5433")),
          dbname="edu_platform", user="cloudadmin",
          password=os.environ["DB_PASSWORD"])


def db(sql, params=()):
    with psycopg.connect(**DB) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() if cur.description else []
    return rows


def fmt(r):
    day, t, subject, room = r
    return f"{DAYS[day - 1]} {t.strftime('%H:%M')}  {subject}, ауд. {room}"


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db("INSERT INTO bot_subscribers (chat_id) VALUES (%s) "
       "ON CONFLICT DO NOTHING", (update.effective_chat.id,))
    await update.message.reply_text(
        "Привет! Я бот образовательной платформы.\n"
        "/schedule - расписание на неделю\n"
        "/today - расписание на сегодня\n"
        "/materials <предмет> - поиск материалов\n"
        "/stop - отключить уведомления\n\n"
        "Я напомню об уроке за 10 минут и сообщу о новых материалах.")


async def stop(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    db("DELETE FROM bot_subscribers WHERE chat_id = %s",
       (update.effective_chat.id,))
    await update.message.reply_text("Уведомления отключены. /start - включить.")


async def schedule(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    rows = db("SELECT weekday, start_time, subject, room FROM schedule "
              "ORDER BY weekday, start_time")
    await update.message.reply_text(
        "Расписание на неделю:\n" + "\n".join(fmt(r) for r in rows)
        if rows else "Расписание пока пустое.")


async def today(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    wd = datetime.now(TZ).isoweekday()
    rows = db("SELECT weekday, start_time, subject, room FROM schedule "
              "WHERE weekday = %s ORDER BY start_time", (wd,))
    await update.message.reply_text(
        "Сегодня:\n" + "\n".join(fmt(r) for r in rows)
        if rows else "Сегодня занятий нет.")


async def materials(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = " ".join(ctx.args)
    if not q:
        await update.message.reply_text("Пример: /materials Информатика")
        return
    rows = db("SELECT f.id, f.filename, m.subject FROM files f "
              "JOIN file_metadata m ON m.file_id = f.id "
              "WHERE m.subject ILIKE %s OR COALESCE(m.tags,'') ILIKE %s "
              "OR f.filename ILIKE %s ORDER BY f.id LIMIT 10",
              (f"%{q}%", f"%{q}%", f"%{q}%"))
    db("INSERT INTO access_logs (user_id, file_id, action) "
       "VALUES (NULL, NULL, 'bot_search')")
    await update.message.reply_text(
        "Найдено:\n" + "\n".join(f"{r[0]}. {r[1]} ({r[2]})" for r in rows)
        if rows else "Ничего не найдено.")


async def remind_job(ctx: ContextTypes.DEFAULT_TYPE):
    target = datetime.now(TZ) + timedelta(minutes=REMIND_MIN)
    rows = db("SELECT subject, room FROM schedule "
              "WHERE weekday = %s AND start_time = %s",
              (target.isoweekday(), time(target.hour, target.minute)))
    if not rows:
        return
    chats = [c[0] for c in db("SELECT chat_id FROM bot_subscribers")]
    for subject, room in rows:
        for chat in chats:
            await ctx.bot.send_message(
                chat, f"Через {REMIND_MIN} минут урок: {subject}, ауд. {room}")


async def files_job(ctx: ContextTypes.DEFAULT_TYPE):
    rows = db("SELECT f.id, f.filename, COALESCE(m.subject,'') FROM files f "
              "LEFT JOIN file_metadata m ON m.file_id = f.id "
              "WHERE f.id > %s ORDER BY f.id", (ctx.bot_data["last_file"],))
    if not rows:
        return
    ctx.bot_data["last_file"] = rows[-1][0]
    chats = [c[0] for c in db("SELECT chat_id FROM bot_subscribers")]
    for _, name, subject in rows:
        for chat in chats:
            await ctx.bot.send_message(
                chat, f"Новый материал: {name} ({subject})")


def main():
    db("CREATE TABLE IF NOT EXISTS bot_subscribers "
       "(chat_id BIGINT PRIMARY KEY)")
    app = Application.builder().token(os.environ["BOT_TOKEN"]).build()
    app.bot_data["last_file"] = db("SELECT COALESCE(MAX(id),0) FROM files")[0][0]
    for name, fn in [("start", start), ("stop", stop), ("schedule", schedule),
                     ("today", today), ("materials", materials)]:
        app.add_handler(CommandHandler(name, fn))
    first = 60 - datetime.now(TZ).second
    app.job_queue.run_repeating(remind_job, interval=60, first=first)
    app.job_queue.run_repeating(files_job, interval=60, first=first)
    print("Бот запущен. Остановка: Ctrl+C", flush=True)
    app.run_polling()


if __name__ == "__main__":
    main()