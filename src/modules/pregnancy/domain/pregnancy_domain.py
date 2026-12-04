import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional
from uuid import UUID

from ....core.db.rows import to_dict

STATUS_PENDING = "pending"
STATUS_IN_FOLLOWUP = "in_followup"
STATUS_COMPLETED = "completed"
STATUSES = (STATUS_PENDING, STATUS_IN_FOLLOWUP, STATUS_COMPLETED)

RISK_LOW = "low"
RISK_MEDIUM = "medium"
RISK_HIGH = "high"
RISK_LEVELS = (RISK_LOW, RISK_MEDIUM, RISK_HIGH)

GESTATION_DAYS = 280


@dataclass
class Pregnancy:
    id: Optional[UUID]
    first_names: str
    last_names: str
    birth_date: Optional[date]
    health_facility_id: Optional[UUID]
    code: Optional[str] = None
    dni: Optional[str] = None
    age: Optional[int] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    health_facility_name: Optional[str] = None
    micro_network_id: Optional[UUID] = None
    micro_network_name: Optional[str] = None
    clinical_record: Optional[str] = None
    insurance: Optional[str] = None
    province: Optional[str] = None
    district: Optional[str] = None
    locality: Optional[str] = None
    obstetric_formula: Optional[str] = None
    birth_date_estimated: bool = False
    clinical_data: Optional[list] = None
    row_color: Optional[str] = None
    cell_marks: Optional[dict] = None
    source: str = "manual"
    import_id: Optional[UUID] = None
    registered_by_name: Optional[str] = None
    last_menstrual_period: Optional[date] = None
    expected_delivery_date: Optional[date] = None
    ga_days: Optional[int] = None
    gravida: Optional[int] = None
    parity: Optional[int] = None
    risk_level: str = RISK_LOW
    status: str = STATUS_PENDING
    delivery_date: Optional[date] = None
    notes: Optional[str] = None
    registered_by: Optional[UUID] = None
    active: bool = True
    last_control_date: Optional[date] = None
    controls_count: int = 0
    next_appointment: Optional[date] = None
    last_activity_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @property
    def full_name(self) -> str:
        return f"{self.first_names} {self.last_names}"

    def to_dict(self) -> dict:
        data = to_dict(self, hidden=("ga_days",))
        data["full_name"] = self.full_name
        data["row_marked"] = 1 if self.row_color else 0
        data["gestational_age"] = (
            {"weeks": self.ga_days // 7, "days": self.ga_days % 7} if self.ga_days is not None and self.ga_days >= 0 else None
        )
        return data


def fold_text(text: Optional[str]) -> Optional[str]:
    if not text or not text.strip():
        return None
    return "".join(c for c in unicodedata.normalize("NFKD", " ".join(text.lower().split())) if not unicodedata.combining(c))


def search_terms(q: Optional[str]) -> Optional[list[str]]:
    if not q:
        return None
    folded = fold_text(q) or ""
    terms = [re.sub(r"([\\%_])", r"\\\1", t[:60]) for t in folded.split() if t][:6]
    return terms or None


@dataclass
class PregnancyFilter:
    q: Optional[str] = None
    health_facility_ids: Optional[list[UUID]] = None
    status: Optional[str] = None
    risk_level: Optional[str] = None
    active: Optional[bool] = True
    due_from: Optional[date] = None
    due_to: Optional[date] = None
    mark: Optional[str] = None
    micro_network_id: Optional[UUID] = None
    age_group: Optional[str] = None
    insurance: Optional[str] = None
    controls: Optional[str] = None
    missed: Optional[bool] = None
    created_from: Optional[date] = None
    created_to: Optional[date] = None
    trimester: Optional[str] = None
    appointment: Optional[str] = None
    province: Optional[str] = None
    district: Optional[str] = None
    source: Optional[str] = None
    clinical: Optional[str] = None

    def args(self) -> list:
        return [
            search_terms(self.q), self.health_facility_ids, self.status, self.risk_level, self.active, self.due_from, self.due_to,
            self.mark, self.micro_network_id, self.age_group, self.insurance, self.controls, self.missed,
            self.created_from, self.created_to, self.trimester, self.appointment, fold_text(self.province),
            fold_text(self.district), self.source, self.clinical,
        ]
