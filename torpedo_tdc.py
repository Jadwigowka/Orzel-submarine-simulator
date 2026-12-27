"""Model raportów kontaktów i ręcznych danych TDC.

Warstwa nie korzysta z ukrytych współrzędnych celu podczas obliczania
rozwiązania: używa wyłącznie ostatniego zapisu obserwacji i danych
oszacowanych przez załogę.
"""
from __future__ import annotations

import math
from typing import Any

TORPEDO_SPEED_KNOTS = 40.0
MAX_REPORT_AGE_SECONDS = 600.0
MAX_TARGET_SPEED_KNOTS = 50.0


def _finite(value: Any, name: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} musi być liczbą.") from exc
    if not math.isfinite(result):
        raise ValueError(f"{name} musi być liczbą skończoną.")
    return result


def advance_report_age(contact: dict, delta_time: float) -> None:
    """Starzeje raport bez odświeżania danych kontaktu."""
    delta = _finite(delta_time, "delta_time")
    if delta < 0:
        raise ValueError("delta_time nie może być ujemny.")
    contact["report_age_seconds"] = max(
        0.0, _finite(contact.get("report_age_seconds", 0.0), "wiek raportu") + delta
    )


def advance_manual_tdc_age(data: Any, delta_time: float) -> None:
    """Starzeje ręcznie wprowadzone dane TDC razem z czasem symulacji."""
    delta = _finite(delta_time, "delta_time")
    if delta < 0:
        raise ValueError("delta_time nie może być ujemny.")
    campaign = getattr(data, "campaign_state", None)
    manual = campaign.get("tdc_manual") if isinstance(campaign, dict) else None
    if isinstance(manual, dict):
        manual["age_seconds"] = max(
            0.0, _finite(manual.get("age_seconds", 0.0), "wiek ręcznych danych") + delta
        )


def record_observation(data: Any, contact: dict) -> None:
    """Zapisuje namiar i odległość tylko w chwili rzeczywistej obserwacji.

    Kurs i prędkość są wyznaczane z różnicy kolejnych obserwacji, a nie
    kopiowane z ukrytego modelu ruchu celu.
    """
    dx = _finite(contact["x_nm"], "x_nm") - _finite(data.position_x_nm, "position_x_nm")
    dy = _finite(contact["y_nm"], "y_nm") - _finite(data.position_y_nm, "position_y_nm")
    distance = math.hypot(dx, dy)
    bearing = math.degrees(math.atan2(-dy, dx)) % 360.0
    elapsed = _finite(contact.get("report_age_seconds", 0.0), "wiek raportu")

    previous_x = contact.get("report_previous_x_nm")
    previous_y = contact.get("report_previous_y_nm")
    if previous_x is not None and previous_y is not None and elapsed >= 1.0:
        move_x = _finite(contact["x_nm"], "x_nm") - _finite(previous_x, "poprzednie x")
        move_y = _finite(contact["y_nm"], "y_nm") - _finite(previous_y, "poprzednie y")
        travelled = math.hypot(move_x, move_y)
        speed = min(MAX_TARGET_SPEED_KNOTS, travelled * 3600.0 / elapsed)
        course = math.degrees(math.atan2(-move_y, move_x)) % 360.0 if travelled > 1e-9 else float(
            contact.get("report_course_degrees", 0.0)
        )
        contact["report_speed_knots"] = speed
        contact["report_course_degrees"] = course
        contact["report_velocity_known"] = True
    else:
        contact.setdefault("report_speed_knots", 0.0)
        contact.setdefault("report_course_degrees", 0.0)
        contact["report_velocity_known"] = False

    contact["report_bearing_degrees"] = bearing
    contact["report_range_nm"] = distance
    contact["report_own_x_nm"] = _finite(data.position_x_nm, "position_x_nm")
    contact["report_own_y_nm"] = _finite(data.position_y_nm, "position_y_nm")
    contact["report_previous_x_nm"] = _finite(contact["x_nm"], "x_nm")
    contact["report_previous_y_nm"] = _finite(contact["y_nm"], "y_nm")
    contact["report_age_seconds"] = 0.0
    contact["report_confidence"] = max(0.0, min(100.0, _finite(
        contact.get("confidence", 0.0), "confidence"
    )))


def contact_report(contact: dict) -> dict | None:
    """Zwraca wyłącznie dane znane załodze; brak raportu daje None."""
    required = ("report_bearing_degrees", "report_range_nm", "report_age_seconds")
    if any(key not in contact for key in required):
        return None
    age = max(0.0, _finite(contact["report_age_seconds"], "wiek raportu"))
    confidence = max(0.0, min(100.0, _finite(
        contact.get("report_confidence", 0.0), "pewność raportu"
    ) - age * 0.025))
    return {
        "bearing_degrees": _finite(contact["report_bearing_degrees"], "namiar"),
        "range_nm": max(0.0, _finite(contact["report_range_nm"], "odległość")),
        "course_degrees": _finite(contact.get("report_course_degrees", 0.0), "kurs"),
        "speed_knots": max(0.0, _finite(contact.get("report_speed_knots", 0.0), "prędkość")),
        "velocity_known": bool(contact.get("report_velocity_known", False)),
        "age_seconds": age,
        "confidence": confidence,
    }


def set_manual_tdc_data(data: Any, target_id: str, bearing: float, range_nm: float,
                        course: float, speed_knots: float) -> None:
    """Zapisuje jawnie wprowadzone dane oficera torpedowego dla wybranego kontaktu."""
    if not isinstance(target_id, str) or not target_id:
        raise ValueError("Wymagany jest identyfikator kontaktu.")
    bearing_value = _finite(bearing, "namiar") % 360.0
    range_value = _finite(range_nm, "odległość")
    course_value = _finite(course, "kurs") % 360.0
    speed_value = _finite(speed_knots, "prędkość")
    if range_value <= 0 or speed_value < 0 or speed_value > MAX_TARGET_SPEED_KNOTS:
        raise ValueError("Odległość musi być dodatnia, a prędkość celu mieścić się w zakresie 0–50 węzłów.")
    campaign = getattr(data, "campaign_state", None)
    if not isinstance(campaign, dict):
        raise ValueError("Brak stanu kampanii dla TDC.")
    campaign["tdc_manual"] = {
        "target_id": target_id,
        "bearing_degrees": bearing_value,
        "range_nm": range_value,
        "course_degrees": course_value,
        "speed_knots": speed_value,
        "age_seconds": 0.0,
        "own_x_nm": _finite(data.position_x_nm, "position_x_nm"),
        "own_y_nm": _finite(data.position_y_nm, "position_y_nm"),
    }


def manual_tdc_solution(data: Any, contact: dict,
                        max_age_seconds: float = MAX_REPORT_AGE_SECONDS,
                        use_manual_data: bool = True) -> tuple[float, float] | None:
    """Oblicza kurs/czas z raportu lub ręcznie wprowadzonych danych TDC.

    Nie odczytuje x_nm, y_nm, course ani speed celu.
    """
    max_age = _finite(max_age_seconds, "maksymalny wiek raportu")
    if max_age < 0:
        raise ValueError("Maksymalny wiek raportu nie może być ujemny.")
    campaign = getattr(data, "campaign_state", None)
    manual = campaign.get("tdc_manual", {}) if isinstance(campaign, dict) else {}
    if use_manual_data:
        required = ("bearing_degrees", "range_nm", "course_degrees", "speed_knots")
        if (not isinstance(manual, dict)
                or manual.get("target_id") != contact.get("id")
                or any(key not in manual for key in required)):
            return None
        try:
            bearing_value = _finite(manual["bearing_degrees"], "namiar ręczny")
            range_value = _finite(manual["range_nm"], "odległość ręczna")
            course_value = _finite(manual["course_degrees"], "kurs ręczny")
            speed_value = _finite(manual["speed_knots"], "prędkość ręczna")
            age_value = _finite(manual.get("age_seconds", 0.0), "wiek ręcznych danych")
            own_x = _finite(manual.get("own_x_nm", data.position_x_nm), "pozycja własna TDC")
            own_y = _finite(manual.get("own_y_nm", data.position_y_nm), "pozycja własna TDC")
        except (KeyError, TypeError, ValueError, OverflowError, AttributeError):
            return None
        if (not 0.0 <= bearing_value < 360.0
                or range_value <= 0.0
                or not 0.0 <= course_value < 360.0
                or not 0.0 <= speed_value <= MAX_TARGET_SPEED_KNOTS
                or age_value < 0.0):
            return None
        report = {
            "bearing_degrees": bearing_value,
            "range_nm": range_value,
            "course_degrees": course_value,
            "speed_knots": speed_value,
            "velocity_known": True,
            "age_seconds": age_value,
            "confidence": 100.0,
            "own_x_nm": own_x,
            "own_y_nm": own_y,
        }
    else:
        report = contact_report(contact)
    if report is None or report["age_seconds"] > max_age or report["confidence"] <= 0:
        return None
    if not report["velocity_known"] and report["speed_knots"] > 0:
        return None

    # Mniejsza pewność pomiaru zwiększa błąd namiaru i odległości.
    # Stały znak błędu dla danego kontaktu zapewnia powtarzalność zapisów/testów.
    contact_seed = sum(ord(char) for char in str(contact.get("id", "")))
    bias_sign = -1.0 if contact_seed % 2 else 1.0
    uncertainty = (100.0 - report["confidence"]) / 100.0
    bearing_estimate = (report["bearing_degrees"] + bias_sign * uncertainty * 2.0) % 360.0
    distance = max(0.01, report["range_nm"] + bias_sign * uncertainty * 0.05)
    bearing = math.radians(bearing_estimate)
    own_x = report.get("own_x_nm", contact.get("report_own_x_nm", data.position_x_nm))
    own_y = report.get("own_y_nm", contact.get("report_own_y_nm", data.position_y_nm))
    target_x = _finite(own_x, "pozycja własna raportu") + math.cos(bearing) * distance
    target_y = _finite(own_y, "pozycja własna raportu") - math.sin(bearing) * distance
    age_hours = report["age_seconds"] / 3600.0
    target_course = math.radians(report["course_degrees"])
    target_x += math.cos(target_course) * report["speed_knots"] * age_hours
    target_y -= math.sin(target_course) * report["speed_knots"] * age_hours

    dx = target_x - _finite(data.position_x_nm, "position_x_nm")
    dy = target_y - _finite(data.position_y_nm, "position_y_nm")
    vx = math.cos(target_course) * report["speed_knots"]
    vy = -math.sin(target_course) * report["speed_knots"]
    a = TORPEDO_SPEED_KNOTS ** 2 - vx * vx - vy * vy
    if a <= 0:
        return None
    b = dx * vx + dy * vy
    discriminant = b * b + a * (dx * dx + dy * dy)
    if discriminant < 0:
        return None
    hours = (b + math.sqrt(discriminant)) / a
    if hours < 0:
        return None
    intercept_x = dx + vx * hours
    intercept_y = dy + vy * hours
    course = math.degrees(math.atan2(-intercept_y, intercept_x)) % 360.0
    return course, hours * 3600.0
