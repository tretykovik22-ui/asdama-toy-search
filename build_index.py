import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from embedder import Embedder

kind = sys.argv[1] if len(sys.argv) > 1 else "clip"
use_cut = kind.endswith("cut")
if use_cut:
    from preprocess import cutout
emb = Embedder(kind)


def variants(img):
    w, h = img.size
    cw, ch = int(w * 0.8), int(h * 0.8)
    left, top = (w - cw) // 2, (h - ch) // 2
    return [img, ImageOps.mirror(img), img.crop((left, top, left + cw, top + ch))]


rows = list(csv.DictReader(open("data/catalog.csv", encoding="utf-8-sig"), delimiter=";"))
vectors, articles = [], []

for n, r in enumerate(rows, 1):
    article = r["article"]
    for path in sorted((Path("data/images") / article).glob("*.jpg")):
        img = Image.open(path).convert("RGB")
        if use_cut:
            img = cutout(img)
            out = Path("data/cutouts") / article
            out.mkdir(parents=True, exist_ok=True)
            img.save(out / path.name)  # сохраняем, чтобы можно было посмотреть глазами
        vecs = emb.embed(variants(img))
        vectors.append(vecs)
        articles += [article] * len(vecs)
    print(f"{n}/{len(rows)} {article}")

vectors = np.concatenate(vectors)
np.savez(f"data/index_{kind}.npz", vectors=vectors, articles=np.array(articles))
print("Сохранено:", vectors.shape, f"-> data/index_{kind}.npz")