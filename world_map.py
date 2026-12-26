"""Dane geograficzne świata i nawigacja po mapie globalnej."""
from datetime import date, timedelta
from functools import lru_cache
import heapq
import math
from pathlib import Path
import zlib

PORTS = {
    "Gdynia": (54.5189, 18.5305, "Polska"),
    "Hel": (54.6080, 18.8010, "Polska"),
    "Gdańsk": (54.3520, 18.6466, "Wolne Miasto Gdańsk"),
    "Świnoujście": (53.9100, 14.2470, "Niemcy"),
    "Kiel": (54.3233, 10.1228, "Niemcy"),
    "Wilhelmshaven": (53.5323, 8.1069, "Niemcy"),
    "Rotterdam": (51.9244, 4.4777, "Holandia"),
    "Antwerpia": (51.2194, 4.4025, "Belgia"),
    "Rosyth": (56.0340, -3.4380, "Szkocja"),
    "Scapa Flow": (58.9630, -2.9650, "Szkocja"),
    "Portsmouth": (50.8198, -1.0880, "Anglia"),
    "Plymouth": (50.3755, -4.1427, "Anglia"),
    "Brest": (48.3904, -4.4861, "Francja"),
    "Cherbourg": (49.6337, -1.6221, "Francja"),
    "Bergen": (60.3913, 5.3221, "Norwegia"),
    "Oslo": (59.9139, 10.7522, "Norwegia"),
    "Kopenhaga": (55.6761, 12.5683, "Dania"),
    "Sztokholm": (59.3293, 18.0686, "Szwecja"),
    "Helsinki": (60.1699, 24.9384, "Finlandia"),
    "Tallinn": (59.4370, 24.7536, "Estonia"),
    "Ryga": (56.9496, 24.1052, "Łotwa"),
    "Kłajpeda": (55.7033, 21.1443, "Niemcy"),
    "Malta": (35.8992, 14.5141, "Malta"),
    "Gibraltar": (36.1408, -5.3536, "Gibraltar"),
    "Toulon": (43.1242, 5.9280, "Francja"),
    "Neapol": (40.8518, 14.2681, "Włochy"),
    "Tarent": (40.4644, 17.2470, "Włochy"),
    "Pireus": (37.9420, 23.6465, "Grecja"),
    "Konstanca": (44.1598, 28.6348, "Rumunia"),
    "Sewastopol": (44.62, 33.00, "ZSRR"),
    "Stambuł": (41.0082, 28.9784, "Turcja"),
    "Lizbona": (38.7223, -9.1393, "Portugalia"),
    "Casablanca": (33.60, -7.90, "Maroko"),
    "Reykjavik": (64.1466, -21.9426, "Islandia"),
    "Lorient": (47.7483, -3.3661, "Francja"),
    "Bordeaux": (44.8378, -0.5792, "Francja"),
    "Aleksandria": (31.2001, 29.9187, "Egipt"),
    "Cagliari": (38.90, 9.12, "Włochy"),
}

# Historycznie istotne bazy i kotwicowiska morskie Europy; status zależy od daty kampanii.
NAVAL_BASES = {
    "Scapa Flow": (58.9630, -2.9650, "Wielka Brytania", "ALLIED", "Główna baza Home Fleet"),
    "Loch Ewe": (57.8650, -5.6900, "Wielka Brytania", "ALLIED", "Kotwicowisko konwojów"),
    "Rosyth": (56.0340, -3.4380, "Wielka Brytania", "ALLIED", "Stocznia i baza floty"),
    "Portsmouth": (50.8198, -1.0880, "Wielka Brytania", "ALLIED", "Baza Royal Navy"),
    "Plymouth": (50.3755, -4.1427, "Wielka Brytania", "ALLIED", "Baza Royal Navy"),
    "Gibraltar": (36.1408, -5.3536, "Wielka Brytania", "ALLIED", "Baza i kontrola cieśniny"),
    "Malta": (35.8992, 14.5141, "Wielka Brytania", "ALLIED", "Baza śródziemnomorska"),
    "Aleksandria": (31.2001, 29.9187, "Egipt", "ALLIED", "Baza Floty Śródziemnomorskiej"),
    "Brest": (48.3904, -4.4861, "Francja", "AXIS", "Baza U-Boot po 1940 r."),
    "Lorient": (47.7483, -3.3661, "Francja", "AXIS", "Baza U-Boot i bunkry"),
    "Saint-Nazaire": (47.2735, -2.2138, "Francja", "AXIS", "Baza U-Boot"),
    "Bordeaux": (44.8378, -0.5792, "Francja", "AXIS", "Baza BETASOM"),
    "Kiel": (54.3233, 10.1228, "Niemcy", "AXIS", "Baza Kriegsmarine"),
    "Wilhelmshaven": (53.5323, 8.1069, "Niemcy", "AXIS", "Główna baza Kriegsmarine"),
    "Bergen": (60.3913, 5.3221, "Norwegia", "AXIS", "Baza morska po 1940 r."),
    "Trondheim": (63.4305, 10.3951, "Norwegia", "AXIS", "Baza i schrony U-Boot"),
    "Narvik": (68.4385, 17.4273, "Norwegia", "AXIS", "Port strategiczny"),
    "Gdynia": (54.5189, 18.5305, "Polska", "ALLIED", "Polska baza morska przed 1939 r."),
    "Tallinn": (59.4370, 24.7536, "Estonia", "SOVIET", "Baza Floty Bałtyckiej"),
    "Kronsztad": (59.9917, 29.7667, "ZSRR", "SOVIET", "Baza Floty Bałtyckiej"),
    "Konstanca": (44.1598, 28.6348, "Rumunia", "AXIS", "Baza na Morzu Czarnym"),
    "Hamburg": (53.5511, 9.9937, "Niemcy", "AXIS", "Port i baza Kriegsmarine"),
    "Emden": (53.3675, 7.2078, "Niemcy", "AXIS", "Baza morska i zaplecze"),
    "Cuxhaven": (53.8617, 8.6942, "Niemcy", "AXIS", "Baza u ujścia Łaby"),
    "Flensburg": (54.7937, 9.4469, "Niemcy", "AXIS", "Port Kriegsmarine"),
    "Pillau": (54.6540, 19.9060, "Niemcy", "AXIS", "Baza na Bałtyku"),
    "Świnoujście": (53.9100, 14.2470, "Niemcy", "AXIS", "Port i baza na Bałtyku"),
    "Gdańsk": (54.3520, 18.6466, "Wolne Miasto Gdańsk", "AXIS", "Port przejęty przez Niemcy"),
    "Kristiansand": (58.1467, 7.9956, "Norwegia", "NEUTRAL", "Port strategiczny"),
}

# Każda baza wojskowa jest również osiągalnym portem docelowym kampanii.
for _base_name, (_latitude, _longitude, _country, _faction, _role) in NAVAL_BASES.items():
    PORTS.setdefault(_base_name, (_latitude, _longitude, _country))
del _base_name, _latitude, _longitude, _country, _faction, _role

# Zmiany kontroli nad portami. Daty są dokładnymi datami wejścia nowego statusu;
# niektóre zdarzenia mają rozdzielczość dzienną, a nie miesięczną.
BASE_CONTROL_EVENTS = {
    "Gdynia": (("1939-09-01", "ALLIED"), ("1939-09-19", "AXIS"), ("1945-03-28", "SOVIET")),
    "Gdańsk": (("1939-09-01", "AXIS"), ("1945-04-01", "SOVIET")),
    "Hamburg": (("1939-09-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Emden": (("1939-09-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Cuxhaven": (("1939-09-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Flensburg": (("1939-09-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Pillau": (("1939-09-01", "AXIS"), ("1945-04-01", "SOVIET")),
    "Świnoujście": (("1939-09-01", "AXIS"), ("1945-05-01", "SOVIET")),
    "Rotterdam": (("1939-09-01", "NEUTRAL"), ("1940-05-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Antwerpia": (("1939-09-01", "NEUTRAL"), ("1940-05-01", "AXIS"), ("1944-09-01", "ALLIED")),
    "Bergen": (("1939-09-01", "NEUTRAL"), ("1940-05-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Trondheim": (("1939-09-01", "NEUTRAL"), ("1940-05-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Narvik": (("1939-09-01", "NEUTRAL"), ("1940-06-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Kristiansand": (("1939-09-01", "NEUTRAL"), ("1940-05-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Brest": (("1939-09-01", "NEUTRAL"), ("1940-07-01", "AXIS"), ("1944-09-01", "ALLIED")),
    "Lorient": (("1939-09-01", "NEUTRAL"), ("1940-07-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Saint-Nazaire": (("1939-09-01", "NEUTRAL"), ("1940-07-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Bordeaux": (("1939-09-01", "NEUTRAL"), ("1940-07-01", "AXIS"), ("1944-09-01", "ALLIED")),
    "Tallinn": (("1939-09-01", "NEUTRAL"), ("1940-07-01", "SOVIET"), ("1941-09-01", "AXIS"), ("1944-10-01", "SOVIET")),
    "Ryga": (("1939-09-01", "NEUTRAL"), ("1940-07-01", "SOVIET"), ("1941-07-01", "AXIS"), ("1944-10-01", "SOVIET")),
    "Konstanca": (("1939-09-01", "NEUTRAL"), ("1940-11-01", "AXIS"), ("1944-09-01", "SOVIET")),
    "Kiel": (("1939-09-01", "AXIS"), ("1945-05-01", "ALLIED")),
    "Wilhelmshaven": (("1939-09-01", "AXIS"), ("1945-05-01", "ALLIED")),
}


def _coerce_campaign_date(value):
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return date(1939, 9, 1)


def ensure_campaign_calendar(data):
    """Zapewnia trwały kalendarz kampanii, także dla starszych zapisów."""
    state = getattr(data, "campaign_state", None)
    if not isinstance(state, dict):
        data.campaign_state = {}
        state = data.campaign_state
    calendar = state.setdefault("calendar", {})
    if not isinstance(calendar, dict):
        calendar = {}
        state["calendar"] = calendar
    start = _coerce_campaign_date(getattr(data, "starting_date", None) or calendar.get("start_date"))
    current = _coerce_campaign_date(calendar.get("date") or getattr(data, "date", None) or start)
    calendar.setdefault("start_date", start.isoformat())
    calendar["date"] = current.isoformat()
    try:
        # Nowa kampania zaczyna się o 6:00; starszy zapis zachowuje swoją godzinę.
        minutes = float(getattr(data, "game_minutes", 0.0))
        default = minutes * 60.0 if minutes > 0 else 6 * 3600.0
        calendar["elapsed_seconds"] = max(0.0, float(calendar.get("elapsed_seconds", default)))
    except (TypeError, ValueError):
        calendar["elapsed_seconds"] = 0.0
    calendar.setdefault("last_month", current.strftime("%Y-%m"))
    data.starting_date = calendar["start_date"]
    data.date = calendar["date"]
    return current


def advance_campaign_calendar(data, delta_seconds):
    """Przesuwa datę kampanii i zwraca komunikat, gdy zmieni się miesiąc."""
    if not math.isfinite(delta_seconds) or delta_seconds < 0:
        raise ValueError("Czas kalendarza musi być skończony i nieujemny.")
    current = ensure_campaign_calendar(data)
    calendar = data.campaign_state["calendar"]
    calendar["elapsed_seconds"] += float(delta_seconds)
    elapsed_days = int(calendar["elapsed_seconds"] // 86400)
    start = _coerce_campaign_date(calendar["start_date"])
    updated = start + timedelta(days=elapsed_days)
    previous_month = calendar.get("last_month", current.strftime("%Y-%m"))
    current_month = updated.strftime("%Y-%m")
    calendar["date"] = updated.isoformat()
    data.date = calendar["date"]
    if current_month != previous_month:
        calendar["last_month"] = current_month
        return f"Aktualizacja mapy strategicznej: {updated.strftime('%m/%Y')}."
    return None


def naval_bases_for_date(date_value):
    """Zwraca kopię baz z kontrolą historyczną obowiązującą w danym miesiącu."""
    current = _coerce_campaign_date(date_value)
    result = {}
    for name, metadata in NAVAL_BASES.items():
        latitude, longitude, country, default_faction, role = metadata
        faction = default_faction
        for effective_date, new_faction in BASE_CONTROL_EVENTS.get(name, ()):
            if current >= date.fromisoformat(effective_date):
                faction = new_faction
            else:
                break
        result[name] = (latitude, longitude, country, faction, role)
    return result


def naval_bases_for_campaign(data):
    current = ensure_campaign_calendar(data)
    return naval_bases_for_date(current)


MAP_DIR = Path(__file__).resolve().parent / "assets" / "map"
# Siatka żeglowności Europy: szer. i dł. początku, krok w stopniach, wiersze, kolumny.
SEA_GRID = (30.0, -30.0, 1 / 6, 1 / 4, 252, 288)
FINE = 8  # tyle dokładnych komórek (ok. 1,2 Mm) mieści się w boku komórki siatki
_sea_cells = None


def mercator(latitude, longitude):
    """Rzut Merkatora; świat ma szerokość 1, a kursy na mapie są prawdziwe."""
    angle = math.radians(max(-85.0, min(85.0, latitude)))
    return longitude / 360.0 + 0.5, math.asinh(math.tan(angle)) / math.tau + 0.5


def inverse_mercator(x, y):
    return math.degrees(math.atan(math.sinh((y - 0.5) * math.tau))), (x - 0.5) * 360.0


def _sea():
    global _sea_cells
    if _sea_cells is None:
        _sea_cells = zlib.decompress((MAP_DIR / "sea.bin").read_bytes())
    return _sea_cells


def _cell(latitude, longitude):
    lat0, lon0, dlat, dlon, rows, cols = SEA_GRID
    row, column = math.floor((latitude - lat0) / dlat), math.floor((longitude - lon0) / dlon)
    return (row, column) if 0 <= row < rows and 0 <= column < cols else None


def _cell_center(cell):
    lat0, lon0, dlat, dlon, _rows, _cols = SEA_GRID
    return lat0 + (cell[0] + 0.5) * dlat, lon0 + (cell[1] + 0.5) * dlon


def is_sea(latitude, longitude):
    """Czy punkt jest żeglowny; poza Europą brak danych, więc zwraca True."""
    lat0, lon0, dlat, dlon, rows, cols = SEA_GRID
    row, column = int((latitude - lat0) / dlat * FINE), int((longitude - lon0) / dlon * FINE)
    if latitude < lat0 or longitude < lon0 or row >= rows * FINE or column >= cols * FINE:
        return True
    bit = row * cols * FINE + column
    return bool(_sea()[rows * cols + (bit >> 3)] >> (7 - (bit & 7)) & 1)


@lru_cache(maxsize=65536)
def _clear_leg(start, end):
    """Czy odcinek (na mapie Merkatora) biegnie w całości przez morze."""
    (x1, y1), (x2, y2) = mercator(*start), mercator(*end)
    samples = max(2, int(distance_and_bearing(*start, *end)[0] * 4))  # co 0,25 Mm
    for index in range(samples + 1):
        point = inverse_mercator(x1 + (x2 - x1) * index / samples, y1 + (y2 - y1) * index / samples)
        # Komórka makro oznaczona jako otwarte morze może zawierać małą wyspę.
        # Sprawdzamy więc maskę dokładną na całej długości odcinka, bez skrótów.
        if _cell(*point) is not None and not is_sea(*point):
            return False
    return True


# Wąskie przejścia i podejścia przybrzeżne, których nie oddaje dobrze siatka makro.
_STRAITS = {
    _cell(56.06, 12.64): (56.06, 12.64),   # Sund
    _cell(51.00, 1.50): (51.00, 1.50),     # Cieśnina Dover
    _cell(48.45, -5.30): (48.45, -5.30),   # zachodnie podejście do Bretanii (Ushant)
    _cell(42.80, -9.60): (42.80, -9.60),   # podejście od zachodu do przylądka Finisterre
    _cell(38.60, -10.00): (38.60, -10.00), # podejście do Lizbony od strony Atlantyku
}


@lru_cache(maxsize=None)
def _cell_point(cell):
    """Punkt żeglowny komórki, możliwie blisko jej środka."""
    if cell in _STRAITS:
        return _STRAITS[cell]
    latitude, longitude = _cell_center(cell)
    offsets = [(i + 0.5) / FINE - 0.5 for i in range(FINE)]
    options = [(a * a + b * b, latitude + a * SEA_GRID[2], longitude + b * SEA_GRID[3]) for a in offsets for b in offsets]
    # Środek jest tylko punktem orientacyjnym dla planera makro; dokładny A* go nie używa.
    return next(((lat, lon) for _, lat, lon in sorted(options) if is_sea(lat, lon)), (latitude, longitude))


def _nearest_sea_cell(position, limit=6):
    cell = _cell(*position)
    if cell is None:
        return None
    cells, cols, best = _sea(), SEA_GRID[5], None
    for row in range(max(0, cell[0] - limit), min(SEA_GRID[4], cell[0] + limit + 1)):
        for column in range(max(0, cell[1] - limit), min(cols, cell[1] + limit + 1)):
            if cells[row * cols + column]:
                point = _cell_point((row, column))
                if not is_sea(*point):
                    continue
                distance = distance_and_bearing(*position, *point)[0]
                if best is None or distance < best[0]:
                    best = distance, (row, column)
    return best[1] if best else None


def _fine_cell(position):
    """Indeks dokładnej komórki siatki morskiej (ok. 1,2 Mm)."""
    lat0, lon0, dlat, dlon, rows, cols = SEA_GRID
    step_lat, step_lon = dlat / FINE, dlon / FINE
    row = int((position[0] - lat0) / step_lat)
    column = int((position[1] - lon0) / step_lon)
    fine_rows, fine_cols = rows * FINE, cols * FINE
    if 0 <= row < fine_rows and 0 <= column < fine_cols:
        return row, column
    return None


@lru_cache(maxsize=131072)
def _fine_point(cell):
    """Środek dokładnej komórki siatki morskiej."""
    lat0, lon0, dlat, dlon, _rows, _cols = SEA_GRID
    row, column = cell
    return lat0 + (row + 0.5) * dlat / FINE, lon0 + (column + 0.5) * dlon / FINE


@lru_cache(maxsize=131072)
def _fine_is_sea(cell):
    return is_sea(*_fine_point(cell))


def _nearest_fine_sea_cell(position, limit=FINE * 2, allowed_coarse=None):
    """Najbliższa komórka wody połączona z pozycją prostym, bezpiecznym odcinkiem."""
    origin = _fine_cell(position)
    if origin is None:
        return None
    row, column = origin
    fine_rows, fine_cols = SEA_GRID[4] * FINE, SEA_GRID[5] * FINE

    def consider(cell):
        r, c = cell
        if not (0 <= r < fine_rows and 0 <= c < fine_cols):
            return None
        if allowed_coarse is not None and (r // FINE, c // FINE) not in allowed_coarse:
            return None
        if not _fine_is_sea(cell):
            return None
        point = _fine_point(cell)
        if not _clear_leg(position, point):
            return None
        return distance_and_bearing(*position, *point)[0], cell

    direct = consider(origin)
    if direct:
        return direct[1]
    for radius in range(1, limit + 1):
        candidates = []
        for offset in range(-radius, radius + 1):
            for cell in ((row - radius, column + offset), (row + radius, column + offset),
                         (row + offset, column - radius), (row + offset, column + radius)):
                result = consider(cell)
                if result:
                    candidates.append(result)
        if candidates:
            return min(candidates)[1]
    return None


def _coarse_route_cells(start, goal):
    """Szybki A* po komórkach makro; jego wynik wyznacza korytarz dla dokładnego A*."""
    first, last = _nearest_sea_cell(start), _nearest_sea_cell(goal)
    if first is None or last is None:
        return None
    cells = _sea()
    lat0, _lon0, dlat, dlon, rows, cols = SEA_GRID
    dy = dlat * 60.0
    widths = [dlon * 60.0 * math.cos(math.radians(lat0 + (row + 0.5) * dlat)) for row in range(rows)]
    narrow = min(widths)
    source, target = first[0] * cols + first[1], last[0] * cols + last[1]
    costs, parents, queue = {source: 0.0}, {source: source}, [(0.0, source)]
    done = set()
    while queue:
        _score, node = heapq.heappop(queue)
        if node == target:
            break
        if node in done:
            continue
        done.add(node)
        row, column = divmod(node, cols)
        current_point = _cell_point((row, column))
        width = widths[row]
        diagonal = math.hypot(width, dy)
        for next_row, next_column, step in (
                (row, column - 1, width), (row, column + 1, width),
                (row - 1, column, dy), (row + 1, column, dy),
                (row - 1, column - 1, diagonal), (row - 1, column + 1, diagonal),
                (row + 1, column - 1, diagonal), (row + 1, column + 1, diagonal)):
            if not (0 <= next_row < rows and 0 <= next_column < cols):
                continue
            neighbour = next_row * cols + next_column
            if not cells[neighbour]:
                continue
            next_point = _cell_point((next_row, next_column))
            if cells[neighbour] == 1 and cells[node] == 1:
                cost = costs[node] + step
            else:
                blocked = not _clear_leg(current_point, next_point)
                cost = costs[node] + step * 1.5 + (500.0 if blocked else 0.0)
            if cost < costs.get(neighbour, math.inf):
                costs[neighbour] = cost
                parents[neighbour] = node
                estimate = math.hypot(
                    (next_row - last[0]) * dy,
                    (next_column - last[1]) * max(narrow, min(width, widths[last[0]]) * 0.98),
                )
                heapq.heappush(queue, (cost + estimate, neighbour))
    else:
        return None
    path = [target]
    while path[-1] != source:
        path.append(parents[path[-1]])
    return [divmod(node, cols) for node in reversed(path)]


def _fine_route_in_corridor(start, goal, corridor):
    """Dokładny A* po wodzie, ograniczony korytarzem wyznaczonym przez A* makro."""
    first = _nearest_fine_sea_cell(start, allowed_coarse=corridor)
    last = _nearest_fine_sea_cell(goal, allowed_coarse=corridor)
    if first is None or last is None:
        return None
    fine_cols = SEA_GRID[5] * FINE
    fine_rows = SEA_GRID[4] * FINE
    source = first[0] * fine_cols + first[1]
    target = last[0] * fine_cols + last[1]
    target_row, target_column = last
    target_latitude = _fine_point(last)[0]
    step_lat = SEA_GRID[2] * 60.0 / FINE
    step_lon = SEA_GRID[3] * 60.0 / FINE

    def estimate(row, column):
        latitude = _fine_point((row, column))[0]
        width = step_lon * math.cos(math.radians((latitude + target_latitude) / 2))
        return math.hypot((target_row - row) * step_lat, (target_column - column) * width)

    costs = {source: 0.0}
    parents = {source: source}
    queue = [(estimate(*first), 0.0, source)]
    done = set()
    while queue:
        _score, current_cost, node = heapq.heappop(queue)
        if node == target:
            break
        if node in done or current_cost > costs.get(node, math.inf):
            continue
        done.add(node)
        row, column = divmod(node, fine_cols)
        latitude = _fine_point((row, column))[0]
        width = step_lon * math.cos(math.radians(latitude))
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                next_row, next_column = row + dr, column + dc
                if not (0 <= next_row < fine_rows and 0 <= next_column < fine_cols):
                    continue
                if (next_row // FINE, next_column // FINE) not in corridor:
                    continue
                neighbour_cell = (next_row, next_column)
                if not _fine_is_sea(neighbour_cell):
                    continue
                # Zakaz ścinania narożników lądu przy ruchu po przekątnej.
                if dr and dc and (
                    not _fine_is_sea((row + dr, column))
                    or not _fine_is_sea((row, column + dc))
                ):
                    continue
                neighbour = next_row * fine_cols + next_column
                step = math.hypot(dr * step_lat, dc * width)
                cost = current_cost + step
                if cost < costs.get(neighbour, math.inf):
                    costs[neighbour] = cost
                    parents[neighbour] = node
                    heapq.heappush(queue, (cost + estimate(next_row, next_column), cost, neighbour))
    else:
        return None

    path = [target]
    while path[-1] != source:
        path.append(parents[path[-1]])
    points = [start] + [_fine_point(divmod(node, fine_cols)) for node in reversed(path)] + [goal]
    route, index = [], 0
    while index < len(points) - 1:
        following, reach = index + 1, 1
        while index + reach < len(points):
            if _clear_leg(points[index], points[index + reach]):
                following = index + reach
            reach = reach + 1 if reach < 12 else reach + 4
        if not _clear_leg(points[index], points[following]):
            return None
        route.append(points[following])
        index = following
    return route


def _sea_route_leg(start, goal):
    """Punkty bezpiecznej trasy dla jednego odcinka między bramami wodnymi."""
    if _cell(*start) is None or _cell(*goal) is None:
        return [goal]
    if _clear_leg(start, goal):
        return [goal]
    coarse_path = _coarse_route_cells(start, goal)
    if not coarse_path:
        return None
    # Poszerzamy lokalny korytarz tylko wtedy, gdy drobna siatka nie znalazła przejścia.
    for margin in (1, 2, 3, 4, 5, 6, 7):
        corridor = set()
        anchors = list(coarse_path)
        anchors.extend(cell for cell in (_cell(*start), _cell(*goal)) if cell is not None)
        for row, column in anchors:
            for dr in range(-margin, margin + 1):
                for dc in range(-margin, margin + 1):
                    next_row, next_column = row + dr, column + dc
                    if 0 <= next_row < SEA_GRID[4] and 0 <= next_column < SEA_GRID[5]:
                        corridor.add((next_row, next_column))
        route = _fine_route_in_corridor(start, goal, corridor)
        if route is not None:
            return route
    return None


def sea_route(start, goal):
    """Trasa morska z użyciem jawnych bram wąskich cieśnin, jeśli leżą na drodze."""
    sund = (56.06, 12.64)
    dover = (51.00, 1.50)
    ushant = (48.45, -5.30)
    finisterre = (42.80, -9.60)
    lisbon_approach = (38.60, -10.00)
    gates = []
    if start[1] > 8.0 and goal[1] < 0.0:
        gates.append(sund)
        if goal[0] < 52.0:
            gates.append(dover)
        if goal[0] < 50.0 and goal[1] < -5.0:
            gates.append(ushant)
        if goal[0] < 45.0 and goal[1] < -8.0:
            gates.extend((finisterre, lisbon_approach))
    elif goal[1] > 8.0 and start[1] < 0.0:
        if start[0] < 45.0 and start[1] < -8.0:
            gates.extend((lisbon_approach, finisterre))
        if start[0] < 50.0 and start[1] < -5.0:
            gates.append(ushant)
        if start[0] < 52.0:
            gates.append(dover)
        gates.append(sund)

    route = []
    current = start
    for gate in gates:
        leg = _sea_route_leg(current, gate)
        if leg is None:
            return None
        route.extend(leg)
        current = gate
    final_leg = _sea_route_leg(current, goal)
    if final_leg is None:
        return None
    route.extend(final_leg)
    return route


def local_to_world(data, x_nm, y_nm):
    """Położenie geograficzne punktu z lokalnego układu akwenu (Mm)."""
    latitude = data.world_latitude + (y_nm - data.position_y_nm) / 60.0
    cosine = max(0.05, math.cos(math.radians((latitude + data.world_latitude) / 2)))
    longitude = data.world_longitude + (x_nm - data.position_x_nm) / 60.0 / cosine
    return latitude, (longitude + 180.0) % 360.0 - 180.0


def _at_sea(data, x_nm, y_nm, margin_nm=0.0):
    points = [(x_nm, y_nm)]
    if margin_nm:
        points += [(x_nm + margin_nm * math.cos(a), y_nm + margin_nm * math.sin(a))
                   for a in (i * math.tau / 8 for i in range(8))]
    return all(is_sea(*local_to_world(data, *point)) for point in points)


def keep_contacts_at_sea(data):
    """Przenosi na najbliższą wodę kontakty, które wypadły na lądzie (inny port, starszy zapis)."""
    for contact in data.sonar_contacts:
        if contact.get("sunk") or _at_sea(data, contact["x_nm"], contact["y_nm"]):
            continue
        # Najpierw ta sama odległość od portu w innym kierunku (trudność misji się nie zmienia),
        # potem coraz dalej od pierwotnego miejsca; w fiordach wystarcza jakakolwiek woda.
        distance, bearing = math.hypot(contact["x_nm"], contact["y_nm"]), math.atan2(contact["y_nm"], contact["x_nm"])
        options = [(distance * math.cos(bearing + turn), distance * math.sin(bearing + turn))
                   for i in range(1, 13) for turn in (i * math.pi / 12, -i * math.pi / 12)]
        options += [(contact["x_nm"] + radius * math.cos(i * math.tau / 24),
                    contact["y_nm"] + radius * math.sin(i * math.tau / 24))
                   for radius in range(1, 61) for i in range(24)]
        others = [(item["x_nm"], item["y_nm"]) for item in data.sonar_contacts if item is not contact]
        options = [point for point in options if math.hypot(*point) > 3.0
                   and all(math.dist(point, other) > 1.0 for other in others)]
        spot = next((p for p in options if _at_sea(data, *p, 2.0)), None) or next(
            (p for p in options if _at_sea(data, *p)), None)
        if spot:
            contact["x_nm"], contact["y_nm"] = spot


def course_clear_of_land(data, contact):
    """Kurs [°] najbliższy obecnemu, na którym w ciągu 2 Mm nie ma lądu.

    None — obecny kurs jest dobry; -1 — nie ma dokąd płynąć.
    """
    def clear(course, probes):
        angle = math.radians(course)
        return all(_at_sea(data, contact["x_nm"] + math.cos(angle) * d, contact["y_nm"] - math.sin(angle) * d)
                   for d in probes)

    offsets = [sign * angle for angle in range(20, 181, 20) for sign in (1, -1)]
    for probes in ((0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0), (0.1, 0.2, 0.3, 0.45, 0.6)):  # w ciasnej zatoce wystarczy bliższy zapas
        if clear(contact["course"], probes):
            return None
        for offset in offsets:
            if clear(contact["course"] + offset, probes):
                return (contact["course"] + offset) % 360.0
    return -1.0


def world_to_local(data, latitude, longitude):
    """Odwrotność local_to_world; dokładna w obrębie akwenu wokół okrętu."""
    delta = (longitude - data.world_longitude + 180.0) % 360.0 - 180.0
    cosine = math.cos(math.radians((latitude + data.world_latitude) / 2))
    return data.position_x_nm + delta * 60.0 * cosine, data.position_y_nm + (latitude - data.world_latitude) * 60.0


def dock_at(data, port):
    """Czyni port nowym początkiem układu lokalnego, zachowując położenie reszty świata."""
    x, y = world_to_local(data, *port_position(port))
    for group in (data.sonar_contacts, data.active_torpedoes, data.campaign_state.get("minefields", []),
                  data.campaign_state.get("intel_reports", [])):
        for item in group:
            item["x_nm"] -= x
            item["y_nm"] -= y
            if "last_x_nm" in item:
                item["last_x_nm"] -= x
                item["last_y_nm"] -= y
    state = data.campaign_state
    state["area_x_nm"] = float(state.get("area_x_nm", 0.0)) - x
    state["area_y_nm"] = float(state.get("area_y_nm", 0.0)) - y
    data.position_x_nm -= x
    data.position_y_nm -= y
    data.waypoint_x_nm = data.waypoint_y_nm = None
    data.current_port = port


def nearby_port(data, radius_nm=0.4):
    """Port, do którego właśnie wpłynięto, inny niż bieżący początek układu."""
    for name, (latitude, longitude, _country) in PORTS.items():
        if name == data.current_port or abs(latitude - data.world_latitude) > 0.05:
            continue
        if distance_and_bearing(data.world_latitude, data.world_longitude, latitude, longitude)[0] <= radius_nm:
            return name
    return None


def port_position(name):
    if name not in PORTS:
        raise ValueError(f"Nieznany port: {name}")
    latitude, longitude, _ = PORTS[name]
    return latitude, longitude


def distance_and_bearing(lat1, lon1, lat2, lon2):
    """Zwraca dystans w milach morskich i namiar geograficzny w stopniach."""
    radius_nm = 3440.065
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    distance = 2 * radius_nm * math.asin(min(1.0, math.sqrt(a)))
    y = math.sin(dlon) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dlon)
    bearing = math.degrees(math.atan2(y, x)) % 360.0
    return distance, bearing


def within_port_safe_zone(data, radius_nm=1.5):
    """Czy okręt znajduje się w osłonie dowolnego znanego portu lub bazy.

    W odróżnieniu od port_distance(), ta funkcja używa współrzędnych globalnych,
    więc działa także w Scapa Flow po wypłynięciu z Gdyni. Stary zapis bez
    geolokacji zachowuje dotychczasową ochronę wokół lokalnego początku akwenu.
    """
    try:
        latitude = float(getattr(data, "world_latitude", None))
        longitude = float(getattr(data, "world_longitude", None))
        radius = float(radius_nm)
    except (TypeError, ValueError, OverflowError):
        return math.hypot(float(data.position_x_nm), float(data.position_y_nm)) <= radius_nm
    if not all(math.isfinite(value) for value in (latitude, longitude, radius)) or radius < 0:
        return False
    return any(
        distance_and_bearing(latitude, longitude, port_lat, port_lon)[0] <= radius
        for port_lat, port_lon, _country in PORTS.values()
    )


def rhumb_bearing(lat1, lon1, lat2, lon2):
    """Stały kurs do celu: prosta na mapie Merkatora, ta sama, którą sprawdza sea_route."""
    (x1, y1), (x2, y2) = mercator(lat1, lon1), mercator(lat2, lon2)
    dx = (x2 - x1 + 0.5) % 1.0 - 0.5
    return math.degrees(math.atan2(dx, y2 - y1)) % 360.0


def advance_position(latitude, longitude, heading_degrees, distance_nm):
    """Przesuwa pozycję po wielkim kole; heading 0° oznacza północ."""
    if not all(math.isfinite(v) for v in (latitude, longitude, heading_degrees, distance_nm)):
        raise ValueError("Współrzędne i dystans muszą być liczbami skończonymi.")
    if distance_nm < 0 or not -90 <= latitude <= 90:
        raise ValueError("Nieprawidłowa pozycja lub dystans.")
    angular = distance_nm / 3440.065
    bearing = math.radians(heading_degrees)
    lat1 = math.radians(latitude)
    lon1 = math.radians(longitude)
    lat2 = math.asin(math.sin(lat1) * math.cos(angular) +
                     math.cos(lat1) * math.sin(angular) * math.cos(bearing))
    lon2 = lon1 + math.atan2(
        math.sin(bearing) * math.sin(angular) * math.cos(lat1),
        math.cos(angular) - math.sin(lat1) * math.sin(lat2),
    )
    return math.degrees(lat2), (math.degrees(lon2) + 540.0) % 360.0 - 180.0


def ensure_world_position(data):
    """Uzupełnia współrzędne kampanii na podstawie wybranego portu."""
    port = getattr(data, "current_port", None) or getattr(data, "starting_port", None) or "Gdynia"
    if port not in PORTS:
        port = "Gdynia"
    data.current_port = port
    if getattr(data, "world_latitude", None) is None or getattr(data, "world_longitude", None) is None:
        data.world_latitude, data.world_longitude = port_position(port)
    return data.world_latitude, data.world_longitude
