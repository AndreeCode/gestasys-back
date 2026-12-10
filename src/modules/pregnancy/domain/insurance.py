import re
import unicodedata
from typing import Optional

SIS = "S.I.S"
ESSALUD = "ESSALUD"
SANIDAD_FAP = "SANIDAD F.A.P"
SANIDAD_PNP = "SANIDAD PNP"
NOT_REGISTERED = "NO REGISTRADO"

INSURANCE_TYPES = (SIS, ESSALUD, SANIDAD_FAP, SANIDAD_PNP, NOT_REGISTERED)

ALIASES = {
    "SIS": SIS,
    "SEGUROINTEGRALDESALUD": SIS,
    "ESSALUD": ESSALUD,
    "SANIDADFAP": SANIDAD_FAP,
    "FAP": SANIDAD_FAP,
    "SANIDADPNP": SANIDAD_PNP,
    "PNP": SANIDAD_PNP,
    "NOREGISTRADO": NOT_REGISTERED,
    "NINGUNO": NOT_REGISTERED,
    "SINSEGURO": NOT_REGISTERED,
    "NOTIENE": NOT_REGISTERED,
}


def normalize_insurance(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    text = " ".join(value.split())
    if not text:
        return None
    folded = unicodedata.normalize("NFKD", text)
    folded = re.sub(r"[^A-Z]", "", "".join(c for c in folded if not unicodedata.combining(c)).upper())
    return ALIASES.get(folded, text)
