import os
from urllib.parse import quote
import requests

BASE = "http://localhost:8080/remote.php/dav/files/teacher1/"
ROOT = "Учебные материалы"
AUTH = ("teacher1", os.environ["TEACHER_PASS"])

TREE = {
    "Лекции": ["01_Презентации", "02_Конспекты",
               "03_Дополнительные_материалы", "04_Видеоматериалы_и_ссылки"],
    "Лабораторные_работы": ["01_Задания", "02_Исходные_файлы",
                            "03_Шаблоны_отчётов", "04_Критерии_оценивания"],
    "Проекты": ["Проект_01_Анализ_облачных_сервисов",
                "Проект_02_Образовательное_облако"],
    "Отчёты": ["Группа_1", "Группа_2", "Проверенные_работы",
               "Замечания_преподавателя"],
    "Архив": ["Архив_лекций", "Архив_лабораторных",
              "Архив_проектов", "Архив_отчётов"],
}

for top, subs in TREE.items():
    for path in [top] + [f"{top}/{s}" for s in subs]:
        url = BASE + quote(f"{ROOT}/{path}")
        r = requests.request("MKCOL", url, auth=AUTH)
        print(r.status_code, path)