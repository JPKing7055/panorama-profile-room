"""產生暫代用的 360 度全景房間圖（equirectangular，2048×1024）。

用簡單的 3D 方盒房間做光線投射，輸出 assets/room.jpg，並印出各物件中心的
yaw/pitch，供 room.json 的熱點位置使用。正式版全景圖完成後，直接取代
assets/room.jpg 即可，熱點角度再依新圖調整。

座標：觀看者在原點、眼睛高度 0；yaw 0 = 正前方（-z），往右為正；pitch 往上為正。
"""
import json, math
import numpy as np
from PIL import Image

W, H = 4096, 2048
HALF, FLOOR, CEIL = 3.0, -1.3, 1.5

def hexc(s):
    s = s.lstrip('#'); return np.array([int(s[i:i+2], 16) for i in (0, 2, 4)], float)

PAL = dict(wall=hexc('#efe3cc'), wall2=hexc('#e8d9bd'), floor=hexc('#b98a5e'), ceil=hexc('#f7f0e2'),
           green=hexc('#1e3a2b'), gold=hexc('#e7b75f'), red=hexc('#6e3322'), wood=hexc('#8a5a3a'),
           sky=hexc('#a9d3e8'), dark=hexc('#2b2b2b'), screen=hexc('#2f6f8f'), rug=hexc('#c9a227'))

# (名稱, 最小角, 最大角, 顏色, 圖樣)
BOXES = [
    ('desk',      (-1.0, FLOOR, -3.0), (1.0, -0.55, -2.3), PAL['wood'], 'desk'),
    ('monitor',   (-0.15, -0.55, -2.86), (0.65, -0.05, -2.80), PAL['dark'], 'screen'),
    ('window',    (2.97, -0.2, -1.8), (3.0, 1.0, -0.2), PAL['sky'], 'window'),
    ('bookshelf', (2.55, FLOOR, 0.6), (3.0, 0.9, 2.2), PAL['wood'], 'shelf'),
    ('door',      (-0.55, FLOOR, 2.96), (0.55, 0.85, 3.0), PAL['red'], 'door'),
    ('poster',    (-3.0, -0.05, 0.6), (-2.97, 0.95, 2.0), PAL['green'], 'poster'),
    ('cabinet',   (-3.0, FLOOR, -2.0), (-2.6, -0.75, -0.6), PAL['wood'], 'plain'),
    ('tv',        (-2.99, -0.65, -1.9), (-2.94, 0.15, -0.7), PAL['dark'], 'screen'),
]

col = (np.arange(W) + 0.5) / W
row = (np.arange(H) + 0.5) / H
yaw = np.radians(col * 360 + 90)[None, :]
pitch = np.radians(90 - row * 180)[:, None]
dx = np.sin(yaw) * np.cos(pitch); dy = np.sin(pitch) * np.ones_like(yaw); dz = -np.cos(yaw) * np.cos(pitch)
D = np.stack(np.broadcast_arrays(dx, dy, dz), -1)
eps = 1e-9

# 房間內壁
tmax = np.full((H, W), np.inf)
for axis, lo, hi in ((0, -HALF, HALF), (1, FLOOR, CEIL), (2, -HALF, HALF)):
    d = D[..., axis]
    t = np.where(d > eps, hi / np.where(d > eps, d, 1), np.where(d < -eps, lo / np.where(d < -eps, d, 1), np.inf))
    tmax = np.minimum(tmax, t)
P = D * tmax[..., None]
img = np.zeros((H, W, 3))
x, y, z = P[..., 0], P[..., 1], P[..., 2]
on_floor = np.isclose(y, FLOOR, atol=1e-4); on_ceil = np.isclose(y, CEIL, atol=1e-4)
on_x = np.isclose(np.abs(x), HALF, atol=1e-4)
img[:] = PAL['wall']
img[on_x & ~on_floor & ~on_ceil] = PAL['wall2']
# 地板：木紋條 + 中央地毯
plank = (np.floor((x + 10) / 0.35) % 2 == 0)
img[on_floor] = PAL['floor'][None] * np.where(plank[on_floor], 1.0, 0.92)[:, None]
rug = on_floor & ((x / 1.1) ** 2 + ((z + 0.3) / 0.75) ** 2 < 1)
img[rug] = PAL['rug'] * 0.75 + PAL['floor'] * 0.25
img[on_ceil] = PAL['ceil']
# 牆角與踢腳線
corner = (np.abs(np.abs(x) - HALF) < 0.02) & (np.abs(np.abs(z) - HALF) < 0.02)
img[corner] *= 0.85
skirting = ~on_floor & (y < FLOOR + 0.12)
img[skirting] = PAL['wood'] * 1.1

# 物件
best = tmax.copy()
info = {}
for name, lo, hi, color, pattern in BOXES:
    lo, hi = np.array(lo), np.array(hi)
    with np.errstate(divide='ignore', invalid='ignore'):
        t1 = lo / D; t2 = hi / D
    tn = np.nanmax(np.minimum(t1, t2), -1); tf = np.nanmin(np.maximum(t1, t2), -1)
    hit = (tf >= tn) & (tn > 0) & (tn < best - 1e-6)
    if not hit.any():
        continue
    best = np.where(hit, tn, best)
    p = D[hit] * tn[hit][:, None]
    c = np.repeat(color[None], len(p), 0)
    rel = (p - lo) / (hi - lo)
    # 依面朝向調整明暗
    face = np.argmin(np.minimum(np.abs(p - lo), np.abs(p - hi)), -1)
    c *= np.where(face == 1, 1.12, np.where(face == 0, 0.95, 1.0))[:, None]
    u = np.where(face == 2, rel[:, 0], rel[:, 2]); v = rel[:, 1]
    if pattern == 'shelf':
        shelf = (np.abs((v * 5) % 1) < 0.08) | (u < 0.04) | (u > 0.96)
        book = ~shelf & (((v * 5) % 1) < 0.8)
        hue = np.floor(u * 22 + np.floor(v * 5) * 7) % 4
        bc = np.array([PAL['green'], PAL['red'], PAL['gold'], hexc('#4b6c8c')])[hue.astype(int)]
        c = np.where(book[:, None], bc, c * np.where(shelf, 0.8, 0.55)[:, None])
    elif pattern == 'window':
        frame = (u < 0.05) | (u > 0.95) | (v < 0.05) | (v > 0.95) | (np.abs(u - 0.5) < 0.02) | (np.abs(v - 0.5) < 0.02)
        c = np.where(frame[:, None], np.repeat(PAL['ceil'][None], len(p), 0), c * (1.05 - 0.2 * v)[:, None])
    elif pattern == 'screen':
        border = (u < 0.05) | (u > 0.95) | (v < 0.08) | (v > 0.92)
        c = np.where(border[:, None], c, np.repeat(PAL['screen'][None], len(p), 0) * (0.8 + 0.4 * v)[:, None])
    elif pattern == 'door':
        knob = ((u - 0.85) ** 2 + (v - 0.45) ** 2) < 0.0016
        panel = (np.abs(u - 0.5) < 0.38) & (((v > 0.55) & (v < 0.92)) | ((v > 0.08) & (v < 0.45)))
        c = c * np.where(panel, 0.88, 1.0)[:, None]
        c = np.where(knob[:, None], PAL['gold'], c)
    elif pattern == 'poster':
        stripe = (v > 0.72) & (v < 0.82) & (u > 0.12) & (u < 0.88)
        star = ((u - 0.5) ** 2 + (v - 0.42) ** 2) < 0.025
        c = np.where((stripe | star)[:, None], PAL['gold'], c)
    elif pattern == 'desk':
        top = face == 1
        c = np.where(top[:, None], c * 1.15, c)
    # 邊線
    near = np.minimum(np.abs(p - lo), np.abs(p - hi))
    near[np.arange(len(p)), face] = 9
    edge = np.sort(near, -1)[:, 0] < 0.012
    c = np.where(edge[:, None], c * 0.6, c)
    img[hit] = c
    ctr = (lo + hi) / 2
    info[name] = dict(yaw=round(math.degrees(math.atan2(ctr[0], -ctr[2])), 1),
                      pitch=round(math.degrees(math.atan2(ctr[1], math.hypot(ctr[0], ctr[2]))), 1))

# 距離造成的柔和明暗
img *= (1.08 - 0.06 * np.clip(best, 0, 5))[..., None]
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save('assets/room.jpg', quality=88)
print(json.dumps(info, ensure_ascii=False, indent=1))
