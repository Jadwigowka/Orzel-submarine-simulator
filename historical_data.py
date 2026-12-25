"""Dane historyczne używane przez selektor dowódców."""

HISTORICAL_COMMANDERS = {
    "ORP Orzeł": ["Henryk Kłoczkowski", "Jan Grudziński"],
    "ORP Sęp": ["Władysław Salamon"],
    "ORP Wilk": [
        "Aleksander Mohuczy", "Brunon Jabłoński", "Władysław Salamon",
        "Bogusław Krawczyk", "Borys Karnicki",
    ],
    "ORP Sokół": [
        "Borys Karnicki", "Jerzy Koziołkowski",
        "Bolesław Romanowski", "Tadeusz Bernas",
    ],
    "ORP Dzik": ["Bolesław Romanowski", "Andrzej Kłopotowski"],
    "ORP Jastrząb": ["Bolesław Romanowski"],
    "ORP Ryś": [],
}


def commander_matches_boat(name, boat):
    """Historyczny dowódca pasuje tylko do swoich okrętów; inne nazwiska są dowolne."""
    known = {item for names in HISTORICAL_COMMANDERS.values() for item in names}
    return name not in known or name in HISTORICAL_COMMANDERS.get(boat, [])
