import json
import sys
from pathlib import Path

import numpy as np

from matcher import Matcher, decide, load_image

kind = sys.argv[1] if len(sys.argv) > 1 else "clip"
m = Matcher(kind)
EXT = {".jpg", ".jpeg", ".png", ".webp"}


def collect(folder, has_article):
    items = []
    for p in sorted(Path(folder).iterdir()):
        if p.suffix.lower() in EXT:
            art = p.stem.split("__")[0] if has_article else None
            items.append((p.name, art, m.rank(load_image(p))))
    return items


found = collect("data/test/found", True)
neg = collect("data/test/not_found", False)
dev = found[::2] + neg[::2]
test = found[1::2] + neg[1::2]


def outcome(item, t_low, t_high, gap):
    _, art, ranked = item
    status, shown = decide(ranked, t_low, t_high, gap)
    if art is None:
        return "ok_reject" if status == "not_found" else "false_found"
    if status == "found":
        return "ok_single" if shown[0][0] == art else "wrong_single"
    if status == "ambiguous":
        return "ok_amb" if any(a == art for a, _ in shown) else "wrong_amb"
    return "missed"


def stats(items, t_low, t_high, gap):
    outs = [(it, outcome(it, t_low, t_high, gap)) for it in items]
    f = [o for it, o in outs if it[1] is not None]
    n = [o for it, o in outs if it[1] is None]
    return {
        "found_ok": sum(o in ("ok_single", "ok_amb") for o in f) / max(len(f), 1),
        "wrong_single": sum(o == "wrong_single" for o in f) / max(len(f), 1),
        "reject_ok": sum(o == "ok_reject" for o in n) / max(len(n), 1),
        "counts": {k: [o for o in f + n].count(k) for k in
                   ["ok_single", "ok_amb", "wrong_single", "wrong_amb", "missed", "ok_reject", "false_found"]},
    }


def score(items, *params):
    s = stats(items, *params)
    return s["found_ok"] + s["reject_ok"] - s["wrong_single"]


# --- подбор порогов по dev-половине ---
tops = [r[0][1] for _, _, r in dev]
grid = np.arange(round(min(tops) - 0.02, 2), round(max(tops) + 0.02, 2), 0.01)
best = None
for tl in grid:
    for th in grid:
        if th < tl:
            continue
        for g in np.arange(0.03, 0.11, 0.01):
            s = score(dev, tl, th, g)
            if best is None or s > best[0]:
                best = (s, tl, th, g)

params = {"t_low": round(float(best[1]), 2), "t_high": round(float(best[2]), 2), "gap": round(float(best[3]), 2)}
Path(f"data/thresholds_{kind}.json").write_text(json.dumps(params))
print("Модель:", kind, "| пороги:", params)


def rank_metrics(items):
    f = [it for it in items if it[1] is not None]
    top1 = sum(it[2][0][0] == it[1] for it in f) / max(len(f), 1)
    top3 = sum(it[1] in [a for a, _ in it[2][:3]] for it in f) / max(len(f), 1)
    return top1, top3


for title, items in [("DEV (по ней подбирали пороги)", dev), ("TEST (честная проверка)", test)]:
    s = stats(items, **params)
    t1, t3 = rank_metrics(items)
    print(f"\n=== {title} ===")
    print(f"Чистый поиск: top-1 = {t1:.0%}, top-3 = {t3:.0%} (без порогов, только фото из базы)")
    print(f"Игрушка есть в базе: найдена правильно = {s['found_ok']:.0%}, уверенная ошибка = {s['wrong_single']:.0%}")
    print(f"Игрушки нет в базе: правильно 'не найдено' = {s['reject_ok']:.0%}")
    print("Детали:", s["counts"])

print("\nОшибки на TEST:")
for it in test:
    o = outcome(it, **params)
    if o not in ("ok_single", "ok_amb", "ok_reject"):
        top = ", ".join(f"{a}:{sc:.2f}" for a, sc in it[2][:3])
        print(f"  {it[0]} | ожидали {it[1]} | {o} | топ-3: {top}")

report = {"model": kind, "thresholds": params}
for key, items in [("dev", dev), ("test", test)]:
    s = stats(items, **params)
    t1, t3 = rank_metrics(items)
    report[key] = {
        "photos_in_base": sum(1 for it in items if it[1] is not None),
        "photos_not_in_base": sum(1 for it in items if it[1] is None),
        "top1": round(t1, 3),
        "top3": round(t3, 3),
        "found_ok": round(s["found_ok"], 3),
        "wrong_single": round(s["wrong_single"], 3),
        "reject_ok": round(s["reject_ok"], 3),
        "counts": s["counts"],
    }
Path(f"data/metrics_{kind}.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(f"\nМетрики сохранены: data/metrics_{kind}.json")

