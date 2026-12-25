"""Dane geograficzne świata i nawigacja po mapie globalnej."""
import math

PORTS = {
    "Gdynia": (54.5189, 18.5305, "Polska"),
    "Hel": (54.6080, 18.8010, "Polska"),
    "Gdańsk": (54.3520, 18.6466, "Polska"),
    "Świnoujście": (53.9100, 14.2470, "Polska"),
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
    "Kłajpeda": (55.7033, 21.1443, "Litwa"),
    "Malta": (35.8992, 14.5141, "Malta"),
    "Gibraltar": (36.1408, -5.3536, "Gibraltar"),
    "Toulon": (43.1242, 5.9280, "Francja"),
    "Neapol": (40.8518, 14.2681, "Włochy"),
    "Tarent": (40.4644, 17.2470, "Włochy"),
    "Pireus": (37.9420, 23.6465, "Grecja"),
    "Konstanca": (44.1598, 28.6348, "Rumunia"),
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
}

# Każda baza wojskowa jest również osiągalnym portem docelowym kampanii.
for _base_name, (_latitude, _longitude, _country, _faction, _role) in NAVAL_BASES.items():
    PORTS.setdefault(_base_name, (_latitude, _longitude, _country))
del _base_name, _latitude, _longitude, _country, _faction, _role

# Uproszczone obrysy kontynentów w stopniach długości i szerokości.
LAND_POLYGONS = (
    ((-168,72),(-145,70),(-130,55),(-124,48),(-117,32),(-105,23),(-97,18),(-83,9),(-78,25),(-80,31),(-75,40),(-67,47),(-58,52),(-60,60),(-78,70),(-105,74),(-135,72)),
    ((-81,12),(-70,10),(-61,-2),(-50,-5),(-44,-18),(-52,-34),(-67,-56),(-75,-42),(-79,-20)),
    ((-53,60),(-45,82),(-20,83),(-22,65),(-40,58)),
    ((-12,36),(-8,50),(-5,58),(8,71),(28,71),(42,60),(32,54),(40,47),(30,40),(18,36),(5,43),(-2,36)),
    ((-17,35),(5,37),(34,31),(44,12),(40,-12),(28,-34),(17,-35),(5,-28),(-5,-5),(-17,15)),
    ((30,70),(55,72),(90,72),(125,60),(145,50),(160,58),(180,55),(180,10),(145,5),(125,20),(105,5),(80,8),(60,25),(45,38),(35,50)),
    ((68,25),(90,25),(105,8),(120,-5),(130,-10),(145,-8),(155,-20),(145,-40),(115,-45),(95,-35),(78,-10)),
    ((112,-11),(154,-10),(153,-28),(140,-39),(115,-35),(112,-20)),
    ((-10,58),(-5,59),(0,55),(-3,50),(-8,50)),
    ((130,32),(142,45),(146,43),(140,34)),
    ((-180,-70),(180,-70),(180,-85),(-180,-85)),
)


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
