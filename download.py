import os
import sys
from urllib.parse import quote
import requests
import psycopg

NC_URL = "http://localhost:8080"

DB = dict(
    host="localhost",
    port=5433,
    dbname="edu_platform",
    user="cloudadmin",
    password=os.environ["DB_PASSWORD"],
)

PASSWORDS = {
    "teacher1": os.environ.get("TEACHER_PASS"),
    "student1": os.environ.get("STUDENT_PASS"),
}


def download(nc_login, file_id):
    conn = psycopg.connect(**DB)
    with conn.cursor() as cur:
        cur.execute(
            "SELECT u.id, r.permissions FROM users u "
            "JOIN roles r ON r.id = u.role_id WHERE u.email = %s",
            (f"{nc_login}@school.local",),
        )
        user_id, perms = cur.fetchone()
        cur.execute(
            "SELECT filename, cloud_path FROM files WHERE id = %s", (file_id,)
        )
        row = cur.fetchone()

    if row is None:
        print("Файл не найден в БД")
        return
    filename, cloud_path = row

    if "download" not in perms and perms != "all":
        print("Отказ: у роли нет права скачивания")
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO access_logs (user_id, file_id, action) VALUES (%s, %s, %s)",
                (user_id, file_id, "download_denied"),
            )
        conn.commit()
        return

    url = f"{NC_URL}/remote.php/dav/files/{nc_login}/{quote(cloud_path)}"
    r = requests.get(url, auth=(nc_login, PASSWORDS[nc_login]))
    print("WebDAV статус:", r.status_code)
    if r.status_code != 200:
        print("Ошибка скачивания")
        return

    out = "downloaded_" + filename
    with open(out, "wb") as f:
        f.write(r.content)
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO access_logs (user_id, file_id, action) VALUES (%s, %s, %s)",
            (user_id, file_id, "download"),
        )
    conn.commit()
    conn.close()
    print("Сохранено как", out)


if __name__ == "__main__":
    download(sys.argv[1], int(sys.argv[2]))