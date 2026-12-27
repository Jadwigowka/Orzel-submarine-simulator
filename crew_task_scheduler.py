"""Wspólny, serializowalny scheduler zadań załogi.

Moduł nie zależy od Arcade ani od widoku wnętrza. Zadania mogą być
wykonywane przez różne stanowiska; integracja konkretnej czynności
pozostaje po stronie systemu, który ją uruchamia.
"""
from __future__ import annotations

from copy import deepcopy
import math


TASK_STATES = {"queued", "assigned", "running", "paused", "completed", "cancelled"}
ACTIVE_STATES = {"assigned", "running"}
TERMINAL_STATES = {"completed", "cancelled"}


class CrewTaskError(ValueError):
    """Nieprawidłowa operacja na zadaniu załogi."""


class CrewTaskScheduler:
    """Kolejka zadań z rezerwacją marynarzy i bezpiecznym zapisem stanu."""

    def __init__(self, crew=None, tasks=None):
        self.crew = crew if isinstance(crew, dict) else {}
        self.tasks = {}
        self.reservations = {}
        for raw in tasks or ():
            task = self._normalize_task(raw)
            if task["task_id"] in self.tasks:
                raise CrewTaskError("Powtórzony identyfikator zadania.")
            self.tasks[task["task_id"]] = task
        self._restore_reservations()

    @staticmethod
    def _normalize_task(raw):
        if not isinstance(raw, dict):
            raise CrewTaskError("Zadanie musi być słownikiem.")
        task_id = str(raw.get("task_id", "")).strip()
        task_type = str(raw.get("task_type", "")).strip()
        target = str(raw.get("target", "")).strip()
        if not task_id or not task_type or not target:
            raise CrewTaskError("Zadanie wymaga task_id, task_type i target.")
        state = raw.get("state", "queued")
        if state not in TASK_STATES:
            raise CrewTaskError("Nieznany stan zadania.")
        progress = float(raw.get("progress", 0.0))
        duration = float(raw.get("duration", 0.0))
        priority = int(raw.get("priority", 0))
        if not math.isfinite(progress) or progress < 0:
            raise CrewTaskError("Postęp zadania musi być skończony i nieujemny.")
        if not math.isfinite(duration) or duration < 0:
            raise CrewTaskError("Czas zadania musi być skończony i nieujemny.")
        requirements = raw.get("required_specialties", ())
        if isinstance(requirements, str):
            requirements = (requirements,)
        return {
            "task_id": task_id,
            "task_type": task_type,
            "target": target,
            "state": state,
            "assigned_crew_id": raw.get("assigned_crew_id"),
            "progress": progress,
            "duration": duration,
            "priority": priority,
            "required_specialties": sorted({str(item) for item in requirements if str(item)}),
            "interruptible": bool(raw.get("interruptible", True)),
            "interrupt_reason": raw.get("interrupt_reason"),
            "metadata": deepcopy(raw.get("metadata", {})) if isinstance(raw.get("metadata", {}), dict) else {},
        }

    def _crew_specialties(self, crew_id):
        member = self.crew.get(crew_id, {})
        specialties = member.get("specialties", ())
        if isinstance(specialties, str):
            specialties = (specialties,)
        result = {str(item) for item in specialties if str(item)}
        specialty = member.get("specialty")
        if specialty:
            result.add(str(specialty))
        role = member.get("role")
        if role:
            result.add(str(role))
        return result

    def _qualifies(self, crew_id, task):
        return set(task["required_specialties"]).issubset(self._crew_specialties(crew_id))

    def _restore_reservations(self):
        """Odtwarza tylko poprawne, jednoznaczne przydziały."""
        # Reconciliation can run after the crew roster changes, not only on load.
        # Clear old entries first so removed crew members cannot remain reserved.
        self.reservations.clear()
        for task in self.tasks.values():
            crew_id = task.get("assigned_crew_id")
            if task["state"] not in ACTIVE_STATES:
                task["assigned_crew_id"] = None
                continue
            if crew_id not in self.crew or crew_id in self.reservations or not self._qualifies(crew_id, task):
                task["state"] = "queued"
                task["assigned_crew_id"] = None
                continue
            self.reservations[crew_id] = task["task_id"]

    def add_task(self, task_id, task_type, target, required_specialties=(),
                 priority=0, duration=0.0, interruptible=True, metadata=None):
        task = self._normalize_task({
            "task_id": task_id,
            "task_type": task_type,
            "target": target,
            "required_specialties": required_specialties,
            "priority": priority,
            "duration": duration,
            "interruptible": interruptible,
            "metadata": metadata or {},
        })
        if task["task_id"] in self.tasks:
            raise CrewTaskError("Zadanie o takim identyfikatorze już istnieje.")
        self.tasks[task["task_id"]] = task
        return deepcopy(task)

    def get_task(self, task_id):
        task = self.tasks.get(task_id)
        return deepcopy(task) if task is not None else None

    def list_tasks(self, states=None):
        selected = set(states) if states is not None else None
        tasks = [task for task in self.tasks.values() if selected is None or task["state"] in selected]
        tasks.sort(key=lambda task: (-task["priority"], task["task_id"]))
        return deepcopy(tasks)

    def available_crew(self, task_id):
        task = self.tasks.get(task_id)
        if task is None:
            raise CrewTaskError("Nie znaleziono zadania.")
        return [
            crew_id for crew_id in self.crew
            if crew_id not in self.reservations and self._qualifies(crew_id, task)
        ]

    def assign_next(self, crew_id):
        """Przydziela marynarzowi najważniejsze oczekujące zadanie, które może wykonać."""
        if crew_id not in self.crew:
            raise CrewTaskError("Nie znaleziono marynarza.")
        if crew_id in self.reservations:
            raise CrewTaskError("Marynarz wykonuje już inne zadanie.")
        candidates = [
            task for task in self.tasks.values()
            if task["state"] == "queued" and self._qualifies(crew_id, task)
        ]
        if not candidates:
            return None
        candidates.sort(key=lambda task: (-task["priority"], task["task_id"]))
        return self.assign(candidates[0]["task_id"], crew_id)

    def assign(self, task_id, crew_id):
        task = self.tasks.get(task_id)
        if task is None:
            raise CrewTaskError("Nie znaleziono zadania.")
        if task["state"] not in {"queued", "paused"}:
            raise CrewTaskError("Zadanie nie oczekuje na przydział.")
        if crew_id not in self.crew:
            raise CrewTaskError("Nie znaleziono marynarza.")
        if crew_id in self.reservations:
            raise CrewTaskError("Marynarz wykonuje już inne zadanie.")
        if not self._qualifies(crew_id, task):
            raise CrewTaskError("Marynarz nie ma wymaganych kwalifikacji.")
        task["assigned_crew_id"] = crew_id
        task["state"] = "assigned"
        task["interrupt_reason"] = None
        self.reservations[crew_id] = task_id
        return deepcopy(task)

    def assign_best(self, task_id):
        candidates = self.available_crew(task_id)
        if not candidates:
            return None

        def score(crew_id):
            member = self.crew[crew_id]
            fatigue = float(member.get("fatigue", member.get("fatigue_level", 0.0)) or 0.0)
            return (fatigue, str(crew_id))

        return self.assign(task_id, min(candidates, key=score))

    def start(self, task_id):
        task = self.tasks.get(task_id)
        if task is None or task["state"] != "assigned":
            raise CrewTaskError("Do uruchomienia wymagany jest przydzielony marynarz.")
        task["state"] = "running"
        return deepcopy(task)

    def advance(self, task_id, delta_time):
        if not math.isfinite(delta_time) or delta_time < 0:
            raise CrewTaskError("Czas musi być skończony i nieujemny.")
        task = self.tasks.get(task_id)
        if task is None or task["state"] != "running":
            return False
        if task["duration"] <= 0:
            return False
        task["progress"] = min(task["duration"], task["progress"] + delta_time)
        if task["progress"] + 1e-9 >= task["duration"]:
            task["progress"] = task["duration"]
            self.complete(task_id)
            return True
        return False

    def complete(self, task_id):
        """Kończy zadanie także wtedy, gdy jego czas nie jest modelowany tutaj."""
        task = self.tasks.get(task_id)
        if task is None or task["state"] not in ACTIVE_STATES:
            return False
        self._release(task)
        if task["duration"] > 0:
            task["progress"] = task["duration"]
        task["state"] = "completed"
        return True

    def interrupt(self, task_id, reason="alarm"):
        task = self.tasks.get(task_id)
        if task is None or task["state"] not in ACTIVE_STATES:
            return False
        if not task["interruptible"]:
            return False
        task["state"] = "paused"
        task["interrupt_reason"] = str(reason)
        self._release(task)
        return True

    def cancel(self, task_id):
        task = self.tasks.get(task_id)
        if task is None or task["state"] in TERMINAL_STATES:
            return False
        self._release(task)
        task["state"] = "cancelled"
        return True

    def _release(self, task):
        crew_id = task.get("assigned_crew_id")
        if crew_id is not None and self.reservations.get(crew_id) == task["task_id"]:
            del self.reservations[crew_id]
        task["assigned_crew_id"] = None

    def interrupt_all(self, reason="alarm"):
        interrupted = []
        for task in self.tasks.values():
            if self.interrupt(task["task_id"], reason):
                interrupted.append(task["task_id"])
        return interrupted

    def to_dict(self):
        return {"tasks": self.list_tasks()}

    @classmethod
    def from_dict(cls, crew, data):
        if not isinstance(data, dict):
            raise CrewTaskError("Zapis zadań musi być słownikiem.")
        return cls(crew=crew, tasks=data.get("tasks", ()))
