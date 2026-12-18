import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from embedder import Embedder

def _norm(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)

def load_image(path):
    """Открывает фото и учитывает поворот из EXIF (важно для снимков с телефона)."""
    return ImageOps.exif_transpose(Image.open(path)).convert("RGB")


def query_variants(img):
    w, h = img.size
    cw, ch = int(w * 0.8), int(h * 0.8)
    left, top = (w - cw) // 2, (h - ch) // 2
    return [img, ImageOps.mirror(img), img.crop((left, top, left + cw, top + ch))]


class Matcher:
    def __init__(self, kind="clip"):
        self.kind = kind
        self.emb = Embedder(kind)
        self.use_cut = kind.endswith("cut")
        if self.use_cut:
            from preprocess import cutout
            self.cutout = cutout
        data = np.load(f"data/index_{kind}.npz")
        self.vectors = data["vectors"]
        self.articles = data["articles"].tolist()
        self.mean = self.vectors.mean(axis=0)
        self.vectors = _norm(self.vectors - self.mean)
        with open("data/catalog.csv", encoding="utf-8-sig") as f:
            self.catalog = {r["article"]: r for r in csv.DictReader(f, delimiter=";")}

    def rank(self, img, top=5):
        """Возвращает [(артикул, оценка), ...] по убыванию. Оценка карточки = лучшая среди её векторов."""
        if self.use_cut:
            img = self.cutout(img)
        q = _norm(self.emb.embed(query_variants(img)) - self.mean)
        best = (q @ self.vectors.T).max(axis=0)  # лучшая оценка по каждому вектору базы
        scores = {}
        for article, s in zip(self.articles, best):
            if s > scores.get(article, -1.0):
                scores[article] = float(s)
        return sorted(scores.items(), key=lambda x: -x[1])[:top]


def decide(ranked, t_low, t_high, gap):
    top1 = ranked[0][1]
    top2 = ranked[1][1] if len(ranked) > 1 else 0.0
    if top1 < t_low:
        return "not_found", []
    if top1 >= t_high and top1 - top2 >= gap:
        return "found", ranked[:1]
    return "ambiguous", [r for r in ranked[:3] if r[1] >= t_low and r[1] >= top1 - 0.10]


def load_thresholds(kind):
    p = Path(f"data/thresholds_{kind}.json")
    if p.exists():
        return json.loads(p.read_text())
    return {"t_low": 0.70, "t_high": 0.85, "gap": 0.03}