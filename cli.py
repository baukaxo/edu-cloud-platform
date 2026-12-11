import os
import sys
import subprocess
import psycopg

DB = dict(
    host="localhost",
    port=5433,
    dbname="edu_platform",
    user="cloudadmin",
    password=os.environ["DB_PASSWORD"],
)

HELP = """Команды:
  upload <логин> <файл> <предмет> <теги> <описание>
  download <логин> <id файла>
  search <предмет> [тег]
  logs [количество]
"""


def search(subject, tag=""):
    with psycopg.connect(**DB) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT f.id, f.filename, m.subject, m.tags FROM files f "
            "JOIN file_metadata m ON m.file_id = f.id "
            "WHERE m.subject ILIKE %s AND COALESCE(m.tags,'') ILIKE %s",
            (f"%{subject}%", f"%{tag}%"),
        )
        for row in cur.fetchall():
            print(row)


def logs(limit=10):
    with psycopg.connect(**DB) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT l.log_id, u.name, l.file_id, l.action, l.timestamp "
            "FROM access_logs l JOIN users u ON u.id = l.user_id "
            "ORDER BY l.log_id DESC LIMIT %s",
            (limit,),
        )
        for row in cur.fetchall():
            print(row)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(HELP)
    elif sys.argv[1] == "upload":
        subprocess.run([sys.executable, "edu_platform_app.py"] + sys.argv[2:])
    elif sys.argv[1] == "download":
        subprocess.run([sys.executable, "download.py"] + sys.argv[2:])
    elif sys.argv[1] == "search":
        search(*sys.argv[2:4])
    elif sys.argv[1] == "logs":
        logs(int(sys.argv[2]) if len(sys.argv) > 2 else 10)
    else:
        print(HELP)