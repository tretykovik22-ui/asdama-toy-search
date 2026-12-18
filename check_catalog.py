import csv
from pathlib import Path

rows = list(csv.DictReader(open("data/catalog.csv", encoding="utf-8-sig"), delimiter=";"))
print("Товаров в каталоге:", len(rows))

for r in rows:
    folder = Path("data/images") / r["article"]
    photos = sorted(folder.glob("*.jpg")) if folder.exists() else []
    problems = []
    if not r["name"].strip():
        problems.append("нет названия")
    if len(photos) != 3:
        problems.append(f"фото: {len(photos)}")
    if problems:
        print(r["article"], "|", "; ".join(problems))

print("Проверка завершена")