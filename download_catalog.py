import csv
import re
import time
from io import BytesIO
from pathlib import Path

import requests
from PIL import Image

URLS_FILE = Path("urls.txt")
IMAGES_DIR = Path("data/images")
CATALOG_CSV = Path("data/catalog.csv")
MAX_PHOTOS = 3
HEADERS = {"User-Agent": "Mozilla/5.0"}

basket_cache = {}  # vol -> номер сервера


def base_url(nm: int, basket: int) -> str:
    vol, part = nm // 100000, nm // 1000
    return f"https://mns-basket-cdn-{basket:02d}.geobasket.net/vol{vol}/part{part}/{nm}"


def find_basket(nm: int):
    """Ищем номер сервера по первому фото товара."""
    vol = nm // 100000
    if vol in basket_cache:
        return basket_cache[vol]
    for basket in range(1, 40):
        url = base_url(nm, basket) + "/images/big/1.webp"
        try:
            r = requests.get(url, headers=HEADERS, timeout=5)
        except requests.RequestException:
            continue
        if r.status_code == 200:
            basket_cache[vol] = basket
            return basket
    return None


def get_name(base: str, nm: int) -> str:
    """Пробуем достать название из card.json. Если не вышло, вернём пустую строку."""
    try:
        r = requests.get(base + "/info/ru/card.json", headers=HEADERS, timeout=10)
        if r.status_code == 200:
            return r.json().get("imt_name", "")
        print(f"[{nm}] card.json: статус {r.status_code}")
    except Exception as e:
        print(f"[{nm}] card.json: {type(e).__name__}")
    return ""


def process(nm: int, rows: list):
    basket = find_basket(nm)
    if basket is None:
        print(f"[{nm}] не нашёл фото товара")
        return
    base = base_url(nm, basket)
    name = get_name(base, nm)

    folder = IMAGES_DIR / str(nm)
    folder.mkdir(parents=True, exist_ok=True)
    saved = 0
    for i in range(1, MAX_PHOTOS + 1):
        path = folder / f"{i}.jpg"
        if path.exists():
            saved += 1
            continue
        r = requests.get(f"{base}/images/big/{i}.webp", headers=HEADERS, timeout=10)
        if r.status_code != 200:
            break
        Image.open(BytesIO(r.content)).convert("RGB").save(path, quality=92)
        saved += 1
        time.sleep(0.2)

    print(f"[{nm}] название: {name or '(пусто, заполни вручную)'} | фото: {saved}")
    rows.append({
        "article": nm,
        "name": name,
        "url": f"https://www.wildberries.ru/catalog/{nm}/detail.aspx",
    })


def main():
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    articles = []
    for line in URLS_FILE.read_text(encoding="utf-8").splitlines():
        m = re.search(r"/catalog/(\d+)", line)
        if m and int(m.group(1)) not in articles:
            articles.append(int(m.group(1)))

    rows = []
    for nm in articles:
        process(nm, rows)

    with open(CATALOG_CSV, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["article", "name", "url"], delimiter=";")
        w.writeheader()
        w.writerows(rows)
    print(f"Готово: {len(rows)} товаров -> {CATALOG_CSV}")


if __name__ == "__main__":
    main()