import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from matcher import Matcher, decide, load_image, load_thresholds

KIND = "dinocut"


def show(m, article, score):
    r = m.catalog[article]
    print(f"  Название: {r['name']}")
    print(f"  Артикул:  {article}")
    print(f"  Ссылка:   {r['url']}")
    print(f"  Фото:     data/images/{article}/1.jpg")
    print(f"  Сходство: {score:.2f}")


def make_collage(query_path, shown):
    """Слева запрос, справа найденные карточки (до трёх)."""
    h = 420
    try:
        font = ImageFont.load_default(size=22)
    except TypeError:  # старая версия Pillow
        font = ImageFont.load_default()
    tiles = [("QUERY", load_image(query_path))]
    for article, score in shown:
        photo = Image.open(f"data/images/{article}/1.jpg").convert("RGB")
        tiles.append((f"{article}  {score:.2f}", photo))

    resized = []
    for label, im in tiles:
        w = int(im.width * h / im.height)
        resized.append((label, im.resize((w, h))))

    total_w = sum(im.width for _, im in resized) + 10 * (len(resized) + 1)
    canvas = Image.new("RGB", (total_w, h + 50), (30, 30, 30))
    draw = ImageDraw.Draw(canvas)
    x = 10
    for label, im in resized:
        canvas.paste(im, (x, 40))
        draw.text((x, 8), label, fill=(255, 255, 255), font=font)
        x += im.width + 10

    out = Path("result.jpg")
    canvas.save(out)
    if hasattr(os, "startfile"):
        os.startfile(out)


def process(m, th, path):
    ranked = m.rank(load_image(path))
    status, shown = decide(ranked, **th)

    print(f"\nЗапрос: {path.name}\n")
    if status == "found":
        print("НАЙДЕНО:")
        show(m, *shown[0])
    elif status == "ambiguous":
        print(f"Точный товар не определён. Возможные варианты (до {len(shown)}):")
        for i, (article, score) in enumerate(shown, 1):
            print(f"\n[{i}]")
            show(m, article, score)
    else:
        print("Товар не найден в тестовой базе.")
        print(f"(лучшее сходство {ranked[0][1]:.2f} ниже порога {th['t_low']:.2f})")

    if status in ("found", "ambiguous") and shown:
        make_collage(path, shown)


def main():
    paths = [Path(p) for p in sys.argv[1:]]
    if not paths:
        print("Использование: python search.py фото1.jpg [фото2.jpg ...]")
        return

    m = Matcher(KIND)
    th = load_thresholds(KIND)
    for i, p in enumerate(paths):
        process(m, th, p)
        if i < len(paths) - 1:
            input("\nEnter - следующее фото...")


if __name__ == "__main__":
    main()