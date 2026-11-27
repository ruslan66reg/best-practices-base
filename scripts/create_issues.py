"""Создать задачи на GitHub из бэклога (docs/Бэклог.csv).

Нужен GitHub CLI: https://cli.github.com/  →  gh auth login
Запуск из корня репозитория:
    python scripts/create_issues.py            # посмотреть, что будет создано
    python scripts/create_issues.py --apply    # создать метки и задачи

Потом: вкладка Projects → New project → Board → «Add items» → выбрать все задачи репозитория.
Колонки доски: Todo / In Progress / Done. Задачи со статусом «Готово» закрываются сразу.
"""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "docs" / "Бэклог.csv"
COLORS = {"role": "1F5FBF", "prio": "D23C3C", "iter": "1E9E5A"}


def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout.strip()


def main(apply: bool):
    rows = list(csv.DictReader(CSV_PATH.open(encoding="utf-8-sig"), delimiter=";"))
    labels = set()
    for r in rows:
        labels |= {("role", f"роль: {r['Роль']}"), ("prio", f"приоритет: {r['Приоритет']}"),
                   ("iter", f"итерация {r['Итерация']}")}
    print(f"Задач: {len(rows)}, меток: {len(labels)}")
    if not apply:
        for r in rows[:5]:
            print(" -", r["ID"], r["Задача"], "→", r["Ответственный"], r["Срок"])
        print("…  Добавьте --apply, чтобы создать.")
        return
    for kind, name in sorted(labels):
        gh("label", "create", name, "--color", COLORS[kind], "--force")
    for r in rows:
        body = (f"**Ответственный:** {r['Ответственный']}\n**Срок:** {r['Срок']}\n"
                f"**Оценка:** {r['Оценка, ч']} ч\n**Критерий готовности:** {r['Критерий готовности']}\n")
        url = gh("issue", "create", "--title", f"[{r['ID']}] {r['Задача']}", "--body", body,
                 "--label", f"роль: {r['Роль']}", "--label", f"приоритет: {r['Приоритет']}",
                 "--label", f"итерация {r['Итерация']}")
        if r["Статус"].startswith("Готово"):
            gh("issue", "close", url, "--reason", "completed")
        print("создано:", url)


if __name__ == "__main__":
    main("--apply" in sys.argv)
