"""Buduje assets/map/*.bin z danych Natural Earth (domena publiczna).

Użycie:  python tools/build_map.py ne_50m_land.geojson
Źródło:  https://github.com/nvkelso/natural-earth-vector (geojson/ne_50m_land.geojson)
Wymaga numpy i Pillow; sama gra korzysta tylko z gotowych plików.
"""
import json
from pathlib import Path
import struct
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from world_map import FINE, SEA_GRID, mercator  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "assets" / "map"
EUROPE = (-32.0, 48.0, 28.0, 74.0)

# Cieśniny i podejścia do portów węższe niż komórka siatki: łamane (szer., dł.).
CHANNELS = {
    "Sund": ((56.4, 12.1), (56.25, 12.375), (56.06, 12.64), (55.6, 12.75), (55.2, 12.7), (54.9, 12.7)),
    "Wielki Bełt": ((56.4, 11.2), (55.8, 10.9), (55.3, 11.0), (54.8, 10.8), (54.5, 10.9), (54.5, 11.6)),
    "Kieł": ((54.5, 10.8), (54.45, 10.3), (54.3233, 10.1228)),
    "Flensburg": ((54.6, 10.4), (54.85, 9.9), (54.7937, 9.4469)),
    "Oslo": ((58.8, 10.6), (59.4, 10.6), (59.9139, 10.7522)),
    "Sztokholm": ((59.3, 19.6), (59.35, 18.8), (59.3293, 18.0686)),
    "Zatoka Fińska": ((59.5, 23.0), (59.8, 25.0), (60.0, 27.5), (60.0, 28.8), (59.9917, 29.7667)),
    "Helsinki": ((59.8, 24.9), (60.1699, 24.9384)),
    "Tallinn": ((59.7, 24.7), (59.4370, 24.7536)),
    "Irbe i Ryga": ((57.8, 21.4), (57.8, 22.2), (57.6, 23.3), (56.9496, 24.1052)),
    "Kłajpeda": ((55.8, 20.6), (55.7033, 21.1443)),
    "Zatoka Gdańska": ((54.9, 19.0), (54.55, 19.0), (54.5189, 18.5305)),
    "Hel": ((54.7, 19.0), (54.6080, 18.8010)),
    "Gdańsk": ((54.6, 19.0), (54.3520, 18.6466)),
    "Pillau": ((54.8, 19.4), (54.6540, 19.9060)),
    "Świnoujście": ((54.3, 14.4), (53.9100, 14.2470)),
    "Łaba": ((54.0, 8.0), (53.8617, 8.6942), (53.9, 9.1), (53.5511, 9.9937)),
    "Jade": ((53.9, 7.9), (53.5323, 8.1069)),
    "Ems": ((53.7, 6.4), (53.3675, 7.2078)),
    "Rotterdam": ((52.0, 3.7), (51.9244, 4.4777)),
    "Skalda": ((51.5, 3.2), (51.4, 3.7), (51.2194, 4.4025)),
    "Forth": ((56.1, -2.4), (56.0340, -3.4380)),
    "Scapa": ((58.7, -2.4), (58.75, -3.0), (58.9630, -2.9650)),
    "Pentland": ((58.7, -2.4), (58.7, -3.2), (58.75, -4.2)),
    "Loch Ewe": ((58.1, -6.0), (57.8650, -5.6900)),
    "Portsmouth": ((50.5, -1.0), (50.8198, -1.0880)),
    "Plymouth": ((50.1, -4.2), (50.3755, -4.1427)),
    "Brest": ((48.3, -5.2), (48.3904, -4.4861)),
    "Cherbourg": ((49.9, -1.6), (49.6337, -1.6221)),
    "Lorient": ((47.5, -3.6), (47.7483, -3.3661)),
    "Loara": ((47.1, -2.7), (47.2735, -2.2138)),
    "Żyronda": ((45.6, -1.5), (45.55, -1.0), (45.2, -0.75), (44.8378, -0.5792)),
    "Bergen": ((60.4, 4.6), (60.3913, 5.3221)),
    "Trondheim": ((63.7, 8.0), (63.6, 9.5), (63.4305, 10.3951)),
    "Narwik": ((67.9, 13.5), (68.2, 15.3), (68.4385, 17.4273)),
    "Kristiansand": ((57.8, 8.1), (58.1467, 7.9956)),
    "Kopenhaga": ((55.75, 12.75), (55.6761, 12.5683)),
    "Kanał La Manche": ((50.5, 0.5), (50.95, 1.4), (51.4, 2.2)),
    "Gibraltar": ((35.95, -6.4), (35.95, -5.5), (36.1408, -5.3536), (36.1, -4.6)),
    "Mesyna": ((37.8, 15.4), (38.2, 15.63), (38.5, 15.6)),
    "Malta": ((35.8, 14.8), (35.8992, 14.5141)),
    "Tulon": ((42.9, 5.9), (43.1242, 5.9280)),
    "Neapol": ((40.6, 14.0), (40.8518, 14.2681)),
    "Tarent": ((40.1, 17.2), (40.4644, 17.2470)),
    "Pireus": ((37.5, 23.6), (37.9420, 23.6465)),
    "Dardanele": ((39.9, 25.8), (40.05, 26.2), (40.4, 26.8), (40.7, 27.8), (40.9, 28.9), (41.3, 29.2)),
    "Konstanca": ((44.1, 29.2), (44.1598, 28.6348)),
    "Aleksandria": ((31.5, 29.8), (31.2001, 29.9187)),
}


def polygons(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for feature in data["features"]:
        geometry = feature["geometry"]
        parts = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
        for rings in parts:
            yield [[(p[0], p[1]) for p in ring] for ring in rings]


def area(ring):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def ear_clip(ring):
    """Triangulacja ear clipping; test punktów wektorowo, bo Eurazja ma tysiące wierzchołków."""
    points = np.array(ring, dtype=np.float64)
    if area(ring) < 0:
        points = points[::-1]
    index = list(range(len(points)))
    triangles, position, stalled = [], 0, 0
    while len(index) > 3:
        n = len(index)
        position %= n
        a, b, c = points[index[position - 1]], points[index[position]], points[index[(position + 1) % n]]
        cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        ear = cross > 0 or stalled > n
        if ear and stalled <= n:
            rest = points[index]
            low, high = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
            rest = rest[((rest >= low) & (rest <= high)).all(axis=1)]
            inside = np.ones(len(rest), dtype=bool)
            for p, q in ((a, b), (b, c), (c, a)):
                inside &= (q[0] - p[0]) * (rest[:, 1] - p[1]) - (q[1] - p[1]) * (rest[:, 0] - p[0]) >= 0
            corner = (rest == a).all(axis=1) | (rest == b).all(axis=1) | (rest == c).all(axis=1)
            ear = not (inside & ~corner).any()
        if ear:
            if cross > 0:
                triangles += [a, b, c]
            index.pop(position)
            stalled = 0
        else:
            position += 1
            stalled += 1
    triangles += [points[i] for i in index]
    return triangles


def main(path):
    land, water, coast, rings_all = [], [], [], []
    west, east, south, north = EUROPE
    for rings in polygons(path):
        outer = rings[0][:-1]
        lons, lats = [p[0] for p in outer], [p[1] for p in outer]
        in_europe = max(lons) > west and min(lons) < east and max(lats) > south and min(lats) < north
        if abs(area(outer)) < (0.002 if in_europe else 0.4):
            continue
        rings_all.append((outer, [ring[:-1] for ring in rings[1:]]))
        for number, ring in enumerate(rings):
            projected = [mercator(max(-84.0, min(84.0, lat)), lon) for lon, lat in ring[:-1]]
            (land if number == 0 else water).extend(ear_clip(projected))
            for a, b in zip(projected, projected[1:] + projected[:1]):
                coast += [a, b]
    arrays = [np.array(part, dtype="<f4").reshape(-1, 2) for part in (land, water, coast)]
    OUT.mkdir(parents=True, exist_ok=True)
    header = struct.pack("<3I", *(len(part) for part in arrays))
    (OUT / "land.bin").write_bytes(header + zlib.compress(b"".join(part.tobytes() for part in arrays), 9))

    lat0, lon0, dlat, dlon, rows, cols = SEA_GRID
    scale = FINE * 2
    image = Image.new("L", (cols * scale, rows * scale), 0)
    draw = ImageDraw.Draw(image)
    to_pixel = lambda lon, lat: ((lon - lon0) / dlon * scale, (lat - lat0) / dlat * scale)  # noqa: E731
    for outer, holes in rings_all:
        draw.polygon([to_pixel(*p) for p in outer], fill=1)
        for hole in holes:
            draw.polygon([to_pixel(*p) for p in hole], fill=0)
    pixels = np.asarray(image, dtype=np.float32)
    fine = (pixels.reshape(rows * FINE, 2, cols * FINE, 2).mean(axis=(1, 3)) < 0.2).astype(np.uint8)
    channel = np.zeros((rows, cols), dtype=bool)
    for line in CHANNELS.values():
        for (lat1, lon1), (lat2, lon2) in zip(line, line[1:]):
            for step in range(1001):
                row = (lat1 + (lat2 - lat1) * step / 1000 - lat0) / dlat
                column = (lon1 + (lon2 - lon1) * step / 1000 - lon0) / dlon
                fine[int(row * FINE), int(column * FINE)] = 1
                channel[int(row), int(column)] = True
    share = fine.reshape(rows, FINE, cols, FINE).mean(axis=(1, 3))
    # 0 — ląd, 1 — czyste morze, 2 — przybrzeżna: przejście jest, ale wymaga dokładnego sprawdzenia.
    sea = np.where(share == 1, 1, np.where((share > 0.65) | channel, 2, 0)).astype(np.uint8)
    (OUT / "sea.bin").write_bytes(zlib.compress(sea.tobytes() + np.packbits(fine).tobytes(), 9))
    print([len(part) for part in arrays], {p.name: p.stat().st_size for p in OUT.glob("*.bin")}, f"{sea.mean():.2f}")


if __name__ == "__main__":
    main(sys.argv[1])
