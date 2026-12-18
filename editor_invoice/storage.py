import json
import os
import uuid
from datetime import date, datetime, timezone
from typing import List, Optional

from .models import Project, aging_band_for


DATA_DIR_ENV = "EDITOR_INVOICE_DATA_DIR"
DEFAULT_DATA_DIR = os.path.expanduser("~/.editor_invoice")


def _data_dir() -> str:
    env = os.environ.get(DATA_DIR_ENV)
    if env:
        return env
    return DEFAULT_DATA_DIR


def _ensure_dir() -> None:
    d = _data_dir()
    os.makedirs(d, exist_ok=True)


def _path() -> str:
    return os.path.join(_data_dir(), "projects.json")


def _deserialize_item(item: dict) -> dict:
    result = dict(item)
    for key in ("deadline", "invoice_date", "due_date"):
        val = result.get(key)
        if isinstance(val, str) and val:
            try:
                result[key] = date.fromisoformat(val)
            except ValueError:
                result[key] = None
    return result


def _load() -> List[Project]:
    _ensure_dir()
    p = _path()
    if not os.path.exists(p):
        return []
    with open(p, "r") as f:
        data = json.load(f)
    return [Project(**_deserialize_item(item)) for item in data]


def _serialize_project(proj: Project) -> dict:
    d = proj.__dict__.copy()
    for key in ("deadline", "invoice_date", "due_date"):
        val = d.get(key)
        if isinstance(val, date):
            d[key] = val.isoformat()
    return d


def _save(projects: List[Project]) -> None:
    _ensure_dir()
    p = _path()
    with open(p, "w") as f:
        json.dump([_serialize_project(proj) for proj in projects], f, indent=2)


class Storage:
    def __init__(self) -> None:
        self.projects: List[Project] = _load()

    def _save_self(self) -> None:
        _save(self.projects)

    def add(self, project: Project) -> None:
        self.projects = [p for p in self.projects if p.id != project.id]
        self.projects.append(project)
        self._save_self()

    def remove(self, project_id: str) -> Optional[Project]:
        for i, p in enumerate(self.projects):
            if p.id == project_id:
                removed = self.projects.pop(i)
                self._save_self()
                return removed
        return None

    def update(self, project_id: str, **kwargs) -> Optional[Project]:
        for p in self.projects:
            if p.id == project_id:
                for k, v in kwargs.items():
                    setattr(p, k, v)
                p.updated_at = datetime.now(timezone.utc).isoformat()
                self._save_self()
                return p
        return None

    def get(self, project_id: str) -> Optional[Project]:
        for p in self.projects:
            if p.id == project_id:
                return p
        return None

    def list_all(self) -> List[Project]:
        return self.projects

    def next_id(self) -> str:
        ids = [p.id for p in self.projects]
        n = 1
        while f"proj-{n}" in ids:
            n += 1
        return f"proj-{n}"

    def aging_report(self) -> dict:
        from .models import compute_aging_bands
        bands = compute_aging_bands(self.projects)
        total = sum(p.amount for p in self.projects if p.invoice_status == "unpaid")
        return {
            "total_unpaid": total,
            "total_projects": len(self.projects),
            "bands": [
                {
                    "label": b.label,
                    "count": b.count,
                    "total_amount": round(b.total_amount, 2),
                }
                for b in bands
            ],
        }

    def client_summary(self, client_name: str) -> dict:
        client_projects = [p for p in self.projects if p.client_name == client_name]
        total_words = sum(p.word_count for p in client_projects)
        total_amount = sum(p.amount for p in client_projects)
        paid = sum(p.amount for p in client_projects if p.invoice_status == "paid")
        unpaid = sum(p.amount for p in client_projects if p.invoice_status == "unpaid")
        return {
            "client_name": client_name,
            "project_count": len(client_projects),
            "total_words": total_words,
            "total_amount": round(total_amount, 2),
            "paid": round(paid, 2),
            "unpaid": round(unpaid, 2),
            "projects": [
                {
                    "title": p.manuscript_title,
                    "word_count": p.word_count,
                    "amount": p.amount,
                    "invoice_status": p.invoice_status,
                    "deadline": p.deadline.isoformat() if p.deadline else None,
                }
                for p in client_projects
            ],
        }