import numpy as np
from PIL import Image
from rembg import new_session, remove

_session = None


def cutout(img, size=448):
    """Вырезает главный объект и ставит его на нейтральный серый квадрат."""
    global _session
    if _session is None:
        _session = new_session("u2net")
    rgba = remove(img, session=_session)
    alpha = np.array(rgba)[:, :, 3]
    ys, xs = np.where(alpha > 20)
    # если объект не нашёлся или слишком мал, возвращаем исходное фото
    if len(xs) == 0 or (xs.max() - xs.min()) * (ys.max() - ys.min()) < 0.02 * alpha.size:
        return img

    bg = Image.new("RGB", rgba.size, (128, 128, 128))
    bg.paste(rgba, mask=rgba.split()[3])

    mx = int((xs.max() - xs.min()) * 0.08)
    my = int((ys.max() - ys.min()) * 0.08)
    box = (max(xs.min() - mx, 0), max(ys.min() - my, 0),
           min(xs.max() + mx, bg.width), min(ys.max() + my, bg.height))
    obj = bg.crop(box)

    side = max(obj.size)
    square = Image.new("RGB", (side, side), (128, 128, 128))
    square.paste(obj, ((side - obj.width) // 2, (side - obj.height) // 2))
    return square.resize((size, size))