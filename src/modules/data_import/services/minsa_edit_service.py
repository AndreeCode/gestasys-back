import re
from datetime import date, timedelta
from typing import Optional
from uuid import UUID

import asyncpg

from ....core.db.connection import transaction
from ....core.http.app_error import ForbiddenError, NotFoundError, ValidationError
from ....core.security.facility_scope import Scope, in_scope
from ...pregnancy.domain.pregnancy_domain import (
    GESTATION_DAYS,
    STATUS_COMPLETED,
    STATUS_IN_FOLLOWUP,
    STATUS_PENDING,
    Pregnancy,
)
from ...pregnancy.repositories.pregnancy_repositories import pregnancyRepository
from ...health_facility.services.health_facility_service import healthFacilityService
from ...pregnancy.services.pregnancy_service import ensure_no_open_duplicate, ensure_scope, normalize, validate
from .minsa_import_service import estimate_birth_date
from ...prenatal_control.domain.prenatal_control_domain import PrenatalControl
from ...prenatal_control.repositories.prenatal_control_repositories import prenatalControlRepository
from ..domain.csv_format import fold
from ..domain.minsa_format import clean_phone, parse_any_date, parse_formula, parse_weeks, split_name, item_label
from ..domain.minsa_template import APN_COUNT, Template
from .minsa_template_service import minsaTemplateService
TEXT_FIELDS = {
    "f:address": ("address", None),
    "f:clinical_record": ("clinical_record", 30),
    "f:insurance": ("insurance", 60),
    "f:province": ("province", 100),
    "f:district": ("district", 100),
    "f:locality": ("locality", 150),
}
NAME_KEYS = ("f:last_names", "f:first_names")


def _pop_names(cells: dict[str, str]) -> Optional[tuple[str, str]]:
    if not any(k in cells for k in NAME_KEYS):
        return None
    last = " ".join(cells.pop("f:last_names", "").split()).upper()
    first = " ".join(cells.pop("f:first_names", "").split()).upper()
    return last, first


def _apply_names(p: Pregnancy, names: Optional[tuple[str, str]], errors: list[str]) -> None:
    if names is None:
        return
    last, first = names
    if not last or not first:
        errors.append("APELLIDOS Y NOMBRES: escribe los apellidos y los nombres")
        return
    p.last_names, p.first_names = last, first


def _date(label: str, value: str, errors: list[str], required: bool = False) -> Optional[date]:
    if not value:
        if required:
            errors.append(f"{label}: es obligatoria")
        return None
    parsed = parse_any_date(value)
    if parsed is None:
        errors.append(f"{label}: '{value[:20]}' no es una fecha (usa DD/MM/AAAA)")
    return parsed


def _apply_fields(p: Pregnancy, cells: dict[str, str], errors: list[str], labels: dict[str, str]) -> None:
    for key, raw in cells.items():
        value = raw.strip()
        label = labels.get(key, key)
        if key == "f:full_name":
            first, last = split_name(value)
            if not first:
                errors.append("APELLIDOS Y NOMBRES: escribe al menos un apellido y un nombre")
            else:
                p.first_names, p.last_names = first, last
        elif key == "f:dni":
            digits = re.sub(r"\D", "", value)
            if value and len(digits) != 8:
                errors.append("DNI: debe tener 8 digitos")
            p.dni = digits or None
        elif key == "f:birth_date":
            parsed = _date(label, value, errors, required=True)
            if parsed:
                p.birth_date, p.birth_date_estimated = parsed, False
        elif key == "f:phone":
            p.phone = clean_phone(value) or (value[:30] or None)
        elif key == "f:formula":
            p.obstetric_formula = value[:30] or None
            gravida, parity = parse_formula(value)
            if value and gravida is None:
                errors.append("FORMULA OBSTETRICA: usa el formato G1 P0000")
            p.gravida, p.parity = gravida, parity
        elif key == "f:lmp":
            p.last_menstrual_period = _date(label, value, errors)
            if "f:edd" not in cells:
                p.expected_delivery_date = (
                    p.last_menstrual_period + timedelta(days=GESTATION_DAYS) if p.last_menstrual_period else None
                )
        elif key == "f:edd":
            p.expected_delivery_date = _date(label, value, errors)
        elif key in TEXT_FIELDS:
            attr, size = TEXT_FIELDS[key]
            setattr(p, attr, (value[:size] if size else value) or None)


def _apply_clinical(p: Pregnancy, cells: dict[str, str], template: Template) -> Optional[tuple[bool, Optional[date]]]:
    sections = [dict(s, items=list(s.get("items", []))) for s in (p.clinical_data or [])]
    termination = None
    for key, raw in cells.items():
        definition = template.by_key[key]
        section = definition.match_section or definition.section
        target_label = definition.match_label or item_label(definition.section, definition.group, definition.label)
        occurrence = definition.occ
        value = raw.strip()[:1000]
        block = next((s for s in sections if fold(s.get("section", "")) == fold(section)), None)
        if block is None:
            block = {"section": section, "items": []}
            sections.append(block)
        seen = 0
        found = None
        for item in block["items"]:
            if fold(item.get("label", "")) == fold(target_label):
                seen += 1
                if (item.get("occ") or seen) == occurrence:
                    found = item
                    break
        if found is not None:
            if value or found.get("color"):
                found["value"] = value
            else:
                block["items"].remove(found)
        elif value:
            block["items"].append({"label": target_label, "value": value, "occ": occurrence})
        if "terminacion" in fold(section) and fold(target_label).endswith("fecha"):
            termination = (True, parse_any_date(value) if value else None)
    p.clinical_data = [s for s in sections if s["items"]]
    return termination


async def _controls(conn: asyncpg.Connection, pregnancy_id: UUID) -> dict[int, PrenatalControl]:
    controls = await prenatalControlRepository.get_all(conn, pregnancy_id, None, None)
    ordered = sorted(controls, key=lambda c: (c.control_date, c.created_at))
    out: dict[int, PrenatalControl] = {}
    pending = []
    for c in ordered:
        if c.control_number and 1 <= c.control_number <= APN_COUNT and c.control_number not in out:
            out[c.control_number] = c
        else:
            pending.append(c)
    free = (n for n in range(1, APN_COUNT + 1) if n not in out)
    for c in pending:
        n = next(free, None)
        if n is None:
            break
        out[n] = c
    return out


async def _apply_controls(
    conn: asyncpg.Connection, p: Pregnancy, cells: dict[str, str], user_id: UUID, errors: list[str]
) -> None:
    by_number: dict[int, dict[str, str]] = {}
    for key, value in cells.items():
        _, n, part = key.split(":")
        by_number.setdefault(int(n), {})[part] = value.strip()
    existing = await _controls(conn, p.id)
    today = date.today()
    for n, parts in sorted(by_number.items()):
        label = f"APN {n}"
        current = existing.get(n)
        raw_date = parts.get("date", current.control_date.strftime("%d/%m/%Y") if current else "")
        if not raw_date:
            if current is not None:
                await prenatalControlRepository.delete(conn, current.id)
            continue
        control_date = _date(f"{label} fecha", raw_date, errors)
        if control_date is None:
            continue
        c = current or PrenatalControl(id=None, pregnancy_id=p.id, control_date=control_date, registered_by=user_id)
        c.control_date = control_date
        if "weeks" in parts:
            c.gestational_weeks = parse_weeks(parts["weeks"]) if parts["weeks"] else None
            if parts["weeks"] and c.gestational_weeks is None:
                errors.append(f"{label} edad gestacional: debe estar entre 0 y 45 semanas")
        if "next" in parts:
            c.next_appointment = _date(f"{label} cita", parts["next"], errors)
        for part, size in (("supplementation", 60), ("risk_factor", 500), ("performed_at", 150)):
            if part in parts:
                setattr(c, part, parts[part][:size] or None)
        if control_date > today:
            errors.append(f"{label}: la fecha no puede estar en el futuro")
        if p.last_menstrual_period and control_date < p.last_menstrual_period:
            errors.append(f"{label}: la fecha es anterior a la FUM")
        if c.next_appointment and c.next_appointment < control_date:
            errors.append(f"{label}: la cita debe ser igual o posterior al control")
        if c.gestational_weeks is None and p.last_menstrual_period and control_date >= p.last_menstrual_period:
            c.gestational_weeks = round((control_date - p.last_menstrual_period).days / 7, 1)
        if errors:
            continue
        if current is None:
            c.control_number = n
            await prenatalControlRepository.create(conn, c)
        else:
            await prenatalControlRepository.update(conn, c)
            await conn.execute("UPDATE prenatal_controls SET control_number = $2 WHERE id = $1", c.id, n)


class MinsaEditService:
    async def update_cells(
        self, pregnancy_id: UUID, cells: dict[str, str], scope: Optional[Scope], user_id: UUID, can_controls: bool
    ) -> None:
        template = await minsaTemplateService.get()
        columns = {c.key: c for c in template.build_columns(None)}
        cells = dict(cells)
        names = _pop_names(cells)
        unknown = [k for k in cells if k not in columns or not columns[k].editable]
        if unknown:
            raise ValidationError(f"Estas columnas no se editan aqui: {', '.join(unknown[:5])}")
        groups = {
            "f": {k: v for k, v in cells.items() if k.startswith("f:")},
            "apn": {k: v for k, v in cells.items() if k.startswith("apn:")},
            "c": {k: v for k, v in cells.items() if k.startswith("c:")},
        }
        if groups["apn"] and not can_controls:
            raise ForbiddenError("No tienes permiso para editar controles prenatales")

        errors: list[str] = []
        async with transaction() as conn:
            p = await pregnancyRepository.get_by_id(conn, pregnancy_id)
            if p is None or not p.active or not in_scope(p.health_facility_id, scope):
                raise NotFoundError("Registro de gestante no encontrado")
            _apply_fields(p, groups["f"], errors, {k: c.label for k, c in columns.items()})
            _apply_names(p, names, errors)
            termination = _apply_clinical(p, groups["c"], template) if groups["c"] else None
            if termination:
                _, delivered = termination
                if delivered:
                    p.status, p.delivery_date = STATUS_COMPLETED, delivered
                elif p.status == STATUS_COMPLETED:
                    p.delivery_date = None
                    p.status = STATUS_IN_FOLLOWUP if p.controls_count else STATUS_PENDING
            if errors:
                raise ValidationError(errors)
            normalize(p)
            validate(p)
            await pregnancyRepository.update(conn, p)
            if groups["apn"]:
                await _apply_controls(conn, p, groups["apn"], user_id, errors)
                if errors:
                    raise ValidationError(errors)
                if p.status == STATUS_PENDING:
                    count = await conn.fetchval("SELECT count(*) FROM prenatal_controls WHERE pregnancy_id = $1", p.id)
                    if count:
                        await pregnancyRepository.set_status(conn, p.id, STATUS_IN_FOLLOWUP)


    async def create_from_cells(
        self,
        cells: dict[str, str],
        facility_id: Optional[UUID],
        scope: Optional[Scope],
        user_id: UUID,
        can_controls: bool,
    ) -> UUID:
        template = await minsaTemplateService.get()
        columns = {c.key: c for c in template.build_columns(None)}
        age = cells.pop("f:age", "").strip()
        names = _pop_names(cells)
        unknown = [k for k in cells if k not in columns or not columns[k].editable]
        if unknown:
            raise ValidationError(f"Estas columnas no se registran aqui: {', '.join(unknown[:5])}")
        groups = {
            "f": {k: v for k, v in cells.items() if k.startswith("f:")},
            "apn": {k: v for k, v in cells.items() if k.startswith("apn:") and v.strip()},
            "c": {k: v for k, v in cells.items() if k.startswith("c:") and v.strip()},
        }
        if groups["apn"] and not can_controls:
            raise ForbiddenError("No tienes permiso para registrar controles prenatales")
        if names is None and not groups["f"].get("f:full_name", "").strip():
            raise ValidationError("APELLIDOS Y NOMBRES es obligatorio")

        errors: list[str] = []
        p = Pregnancy(id=None, first_names="", last_names="", birth_date=None, health_facility_id=facility_id, registered_by=user_id)
        ensure_scope(p, scope)
        _apply_fields(
            p,
            {k: v for k, v in groups["f"].items() if v.strip() or (k == "f:full_name" and names is None)},
            errors,
            {k: c.label for k, c in columns.items()},
        )
        _apply_names(p, names, errors)
        if p.birth_date is None and not errors:
            estimated = estimate_birth_date(age, date.today()) if age else None
            if estimated is None:
                errors.append("Indica la FECHA DE NACIMIENTO o la EDAD")
            else:
                p.birth_date, p.birth_date_estimated = estimated, True
        termination = _apply_clinical(p, groups["c"], template) if groups["c"] else None
        if termination and termination[1]:
            p.status, p.delivery_date = STATUS_COMPLETED, termination[1]
        if errors:
            raise ValidationError(errors)
        p.source = "manual"
        async with transaction() as conn:
            normalize(p)
            validate(p)
            await healthFacilityService.ensure_active(conn, p.health_facility_id)
            await ensure_no_open_duplicate(conn, p, scope)
            p.id = await pregnancyRepository.create(conn, p)
            if groups["apn"]:
                await _apply_controls(conn, p, groups["apn"], user_id, errors)
                if errors:
                    raise ValidationError(errors)
                if p.status == STATUS_PENDING:
                    await pregnancyRepository.set_status(conn, p.id, STATUS_IN_FOLLOWUP)
        return p.id


minsaEditService = MinsaEditService()
