import os
import requests

BASE = "http://localhost:8080/ocs/v2.php/apps/forms/api/v3"
AUTH = ("teacher1", os.environ["TEACHER_PASS"])
HEAD = {"OCS-APIRequest": "true", "Accept": "application/json"}

QUIZ = [
    ("Какая модель облака подходит, если Nextcloud развёрнут на собственном сервере университета?",
     ["Публичное", "Частное", "Гибридное", "Community cloud"]),
    ("Чем контейнер Docker отличается от виртуальной машины?",
     ["Контейнер включает полную гостевую ОС со своим ядром",
      "Контейнер использует ядро хостовой системы и потребляет меньше ресурсов",
      "Контейнер работает только на Linux-серверах",
      "Контейнер нельзя запустить на Windows"]),
    ("Какую роль выполняет PostgreSQL в связке с Nextcloud?",
     ["Хранит служебные данные и метаданные (пользователи, группы, записи о файлах)",
      "Заменяет веб-интерфейс Nextcloud",
      "Шифрует трафик между клиентом и сервером",
      "Создаёт резервные копии файлов автоматически"]),
    ("Что означает RBAC (ролевая модель доступа)?",
     ["Все пользователи получают одинаковые права",
      "Права выдаются каждому пользователю отдельно вручную",
      "Права привязаны к роли (администратор, преподаватель, студент), а не к человеку",
      "Права определяются только паролем"]),
    ("Какую меру безопасности даёт двухфакторная аутентификация (2FA)?",
     ["Шифрует файлы на диске",
      "Требует кроме пароля второй фактор, поэтому украденный пароль сам по себе не даёт вход",
      "Ускоряет вход в систему",
      "Автоматически удаляет старые файлы"]),
]


def call(method, path, **kw):
    r = requests.request(method, BASE + path, auth=AUTH, headers=HEAD, **kw)
    print(method, path, r.status_code)
    r.raise_for_status()
    return r.json()["ocs"]["data"]


form = call("POST", "/forms", json={})
fid = form["id"]
call("PATCH", f"/forms/{fid}", json={"keyValuePairs": {
    "title": "Тест по облачным технологиям",
    "description": "5 вопросов по темам курса"}})

for text, options in QUIZ:
    q = call("POST", f"/forms/{fid}/questions",
             json={"type": "multiple_unique", "text": text, "isRequired": True})
    call("POST", f"/forms/{fid}/questions/{q['id']}/options",
         json={"optionTexts": options})

print("Готово. Форма id =", fid)