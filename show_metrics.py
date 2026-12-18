import json

r = json.load(open("data/metrics_dinocut.json", encoding="utf-8"))

print(f"Модель: {r['model']}")
print(f"Пороги: {r['thresholds']}\n")
for key, title in [("test", "ЧЕСТНАЯ ПРОВЕРКА (TEST)"), ("dev", "ПОДБОР ПОРОГОВ (DEV)")]:
    m = r[key]
    print(f"=== {title} ===")
    print(f"Фото игрушек из базы: {m['photos_in_base']}, не из базы: {m['photos_not_in_base']}")
    print(f"Нужная карточка на 1-м месте: {m['top1']:.0%}, в первых трёх: {m['top3']:.0%}")
    print(f"Игрушка из базы найдена правильно: {m['found_ok']:.0%}")
    print(f"Уверенно названа не та игрушка: {m['wrong_single']:.0%}")
    print(f"Игрушки не из базы: правильно 'не найдено' {m['reject_ok']:.0%}\n")