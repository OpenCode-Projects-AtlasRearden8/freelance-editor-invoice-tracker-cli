from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Optional


@dataclass
class Project:
    id: str
    client_name: str
    manuscript_title: str
    service_type: str
    word_count: int = 0
    rate_tier: str = "standard"
    rate_per_word: float = 0.02
    deadline: Optional[date] = None
    payment_terms: Optional[str] = None
    status: str = "in_progress"
    invoice_status: str = "unpaid"
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    amount: float = 0.0
    notes: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def compute_amount(self) -> float:
        return round(self.word_count * self.rate_per_word, 2)


@dataclass
class AgingBand:
    label: str
    start_days: int
    end_days: Optional[int]
    count: int = 0
    total_amount: float = 0.0


def aging_band_for(days: int) -> AgingBand:
    if days < 0:
        return AgingBand(label="Current", start_days=0, end_days=0, count=0, total_amount=0.0)
    if days <= 30:
        return AgingBand(label="1-30 days", start_days=1, end_days=30, count=0, total_amount=0.0)
    if days <= 60:
        return AgingBand(label="31-60 days", start_days=31, end_days=60, count=0, total_amount=0.0)
    if days <= 90:
        return AgingBand(label="61-90 days", start_days=61, end_days=90, count=0, total_amount=0.0)
    return AgingBand(label="90+ days", start_days=91, end_days=None, count=0, total_amount=0.0)


def compute_aging_bands(projects) -> list[AgingBand]:
    bands = {
        "Current": AgingBand(label="Current", start_days=0, end_days=0),
        "1-30 days": AgingBand(label="1-30 days", start_days=1, end_days=30),
        "31-60 days": AgingBand(label="31-60 days", start_days=31, end_days=60),
        "61-90 days": AgingBand(label="61-90 days", start_days=61, end_days=90),
        "90+ days": AgingBand(label="90+ days", start_days=91, end_days=None),
    }
    for proj in projects:
        if proj.due_date:
            age_days = (date.today() - proj.due_date).days
            if age_days <= 0:
                key = "Current"
            elif age_days <= 30:
                key = "1-30 days"
            elif age_days <= 60:
                key = "31-60 days"
            elif age_days <= 90:
                key = "61-90 days"
            else:
                key = "90+ days"
            band = bands[key]
            band.count += 1
            band.total_amount += proj.amount
    return list(bands.values())