import os
import sys
import requests
import psycopg

NC_URL = "http://localhost:8080"
FOLDER = "Учебные материалы"

DB = dict(
    host="localhost",
    port=5433,
    dbname="edu_platform",
    user="cloudadmin",
    password=os.environ["DB_PASSWORD"],
)

USERS = {
    "teacher1": os.environ.get("TEACHER_PASS"),
    "student1": os.environ.get("STUDENT_PASS"),
}


def get_db_user(conn, email):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT u.id, r.permissions FROM users u "
            "JOIN roles r ON r.id = u.role_id WHERE u.email = %s",
            (email,),
        )
        return cur.fetchone()


def log(conn, user_id, file_id, action):
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO access_logs (user_id, file_id, action) VALUES (%s, %s, %s)",
            (user_id, file_id, action),
        )


def upload(nc_login, local_path, subject, tags, description):
    conn = psycopg.connect(**DB)
    user_id, perms = get_db_user(conn, f"{nc_login}@school.local")

    # Проверка роли (RBAC)
    if "upload" not in perms and perms != "all":
        print("Отказ: у роли нет права загрузки")
        log(conn, user_id, None, "upload_denied")
        conn.commit()
        return

    filename = os.path.basename(local_path)
    url = f"{NC_URL}/remote.php/dav/files/{nc_login}/{FOLDER}/{filename}"

    with open(local_path, "rb") as f:
        r = requests.put(url, data=f, auth=(nc_login, USERS[nc_login]))
    print("WebDAV статус:", r.status_code)  # 201 создан, 204 перезаписан
    if r.status_code not in (201, 204):
        print("Ошибка загрузки:", r.text[:200])
        return

    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO files (filename, cloud_path, owner_id) "
            "VALUES (%s, %s, %s) RETURNING id",
            (filename, f"{FOLDER}/{filename}", user_id),
        )
        file_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO file_metadata (file_id, subject, tags, description) "
            "VALUES (%s, %s, %s, %s)",
            (file_id, subject, tags, description),
        )
    log(conn, user_id, file_id, "upload")
    conn.commit()
    conn.close()
    print("Готово, file_id =", file_id)


if __name__ == "__main__":
    upload(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])