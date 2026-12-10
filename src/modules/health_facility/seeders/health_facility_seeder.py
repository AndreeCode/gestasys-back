from typing import Optional
from uuid import UUID

import asyncpg

NETWORK = "Red de Salud Huamanga"
PROVINCE = "Huanta"

MICRO_NETWORKS = [
    ("MR-BELEN", "Microred Belen"),
    ("MR-SAN-JUAN-BAUTISTA", "Microred San Juan Bautista"),
    ("MR-HUANTA", "Microred Huanta"),
    ("MR-HUAMANGUILLA", "Microred Huamanguilla"),
    ("MR-LURICOCHA", "Microred Luricocha"),
    ("MR-SAN-JOSE-DE-SECCE", "Microred San Jose de Secce"),
    ("MR-VIRACOCHAN", "Microred Viracochan"),
    ("MR-HUALLHUA", "Microred Huallhua"),
]

FACILITIES: list[tuple[str, str, str, str, Optional[str]]] = [
    ('00024947', 'P.S. Chachaspata', 'Puesto de Salud I-1', 'Pucacolpa', 'MR-HUALLHUA'),
    ('00003647', 'P.S. Huallhua', 'Puesto de Salud I-2', 'Pucacolpa', 'MR-HUALLHUA'),
    ('00003648', 'P.S. Paloma Alegre', 'Puesto de Salud I-1', 'Pucacolpa', 'MR-HUALLHUA'),
    ('00010365', 'P.S. Pucacolpa', 'Puesto de Salud I-1', 'Pucacolpa', 'MR-HUALLHUA'),
    ('00003649', 'P.S. Sachabamba', 'Puesto de Salud I-1', 'Pucacolpa', 'MR-HUALLHUA'),
    ('00003650', 'C.S. Huamanguilla', 'Centro de Salud I-3', 'Huamanguilla', 'MR-HUAMANGUILLA'),
    ('00003653', 'P.S. Allcohuillca', 'Puesto de Salud I-1', 'Iguaín', 'MR-HUAMANGUILLA'),
    ('00003652', 'P.S. Ichupata', 'Puesto de Salud I-1', 'Huamanguilla', 'MR-HUAMANGUILLA'),
    ('00003654', 'P.S. Iguain', 'Puesto de Salud I-2', 'Iguaín', 'MR-HUAMANGUILLA'),
    ('00027664', 'P.S. La Vega', 'Puesto de Salud I-1', 'Huamanguilla', 'MR-HUAMANGUILLA'),
    ('00003651', 'P.S. Quiturara', 'Puesto de Salud I-1', 'Huamanguilla', 'MR-HUAMANGUILLA'),
    ('00036468', 'P.S. Accoscca', 'Puesto de Salud I-1', 'Huanta', 'MR-HUANTA'),
    ('00003657', 'P.S. Ccaccas', 'Puesto de Salud I-1', 'Huanta', 'MR-HUANTA'),
    ('00003662', 'P.S. Chihua', 'Puesto de Salud I-1', 'Iguaín', 'MR-HUANTA'),
    ('00003658', 'P.S. Huancayocc', 'Puesto de Salud I-2', 'Huanta', 'MR-HUANTA'),
    ('00027666', 'P.S. Jerusalen', 'Puesto de Salud I-2', 'Huanta', 'MR-HUANTA'),
    ('00003659', 'P.S. Maynay', 'Puesto de Salud I-2', 'Huanta', 'MR-HUANTA'),
    ('00006653', 'P.S. San Antonio de Culluchaca', 'Puesto de Salud I-1', 'Huanta', 'MR-HUANTA'),
    ('00003663', 'C.S. Luricocha', 'Centro de Salud I-3', 'Luricocha', 'MR-LURICOCHA'),
    ('00025161', 'P.S. Aicas', 'Puesto de Salud I-1', 'Luricocha', 'MR-LURICOCHA'),
    ('00003664', 'P.S. Azangaro', 'Puesto de Salud I-1', 'Luricocha', 'MR-LURICOCHA'),
    ('00003666', 'P.S. Huayllay', 'Puesto de Salud I-1', 'Luricocha', 'MR-LURICOCHA'),
    ('00025031', 'P.S. Pampay', 'Puesto de Salud I-1', 'Luricocha', 'MR-LURICOCHA'),
    ('00003660', 'P.S. Quinrapa', 'Puesto de Salud I-1', 'Huanta', 'MR-LURICOCHA'),
    ('00003667', 'C.S. San Jose de Secce', 'Centro de Salud I-4', 'Santillana', 'MR-SAN-JOSE-DE-SECCE'),
    ('00003668', 'P.S. Aranhuay', 'Puesto de Salud I-1', 'Santillana', 'MR-SAN-JOSE-DE-SECCE'),
    ('00003656', 'P.S. Carhuahuran', 'Puesto de Salud I-2', 'Uchuraccay', 'MR-SAN-JOSE-DE-SECCE'),
    ('00003669', 'P.S. Chaca', 'Puesto de Salud I-2', 'Chaca', 'MR-SAN-JOSE-DE-SECCE'),
    ('00010367', 'P.S. Huaynacancha', 'Puesto de Salud I-1', 'Uchuraccay', 'MR-SAN-JOSE-DE-SECCE'),
    ('00010366', 'P.S. Iquicha', 'Puesto de Salud I-1', 'Uchuraccay', 'MR-SAN-JOSE-DE-SECCE'),
    ('00010362', 'P.S. Marqaraqay', 'Puesto de Salud I-1', 'Santillana', 'MR-SAN-JOSE-DE-SECCE'),
    ('00006652', 'P.S. Pampalca', 'Puesto de Salud I-1', 'Uchuraccay', 'MR-SAN-JOSE-DE-SECCE'),
    ('00036323', 'P.S. Purus', 'Puesto de Salud I-1', 'Chaca', 'MR-SAN-JOSE-DE-SECCE'),
    ('00003796', 'P.S. Uchuraccay', 'Puesto de Salud I-1', 'Uchuraccay', 'MR-SAN-JOSE-DE-SECCE'),
    ('00003665', 'P.S. Viscatan', 'Puesto de Salud I-1', 'Putis', 'MR-SAN-JOSE-DE-SECCE'),
    ('00003676', 'C.S. Viracochan', 'Centro de Salud I-3', 'Ayahuanco', 'MR-VIRACOCHAN'),
    ('00003671', 'P.S. Ayahuanco', 'Puesto de Salud I-1', 'Ayahuanco', 'MR-VIRACOCHAN'),
    ('00003672', 'P.S. Huarcatan', 'Puesto de Salud I-1', 'Pucacolpa', 'MR-VIRACOCHAN'),
    ('00003674', 'P.S. Mayhuavilca', 'Puesto de Salud I-1', 'Ayahuanco', 'MR-VIRACOCHAN'),
    ('00003675', 'P.S. Pampa Ccoris', 'Puesto de Salud I-1', 'Ayahuanco', 'MR-VIRACOCHAN'),
    ('00003673', 'P.S. Qochacc', 'Puesto de Salud I-1', 'Ayahuanco', 'MR-VIRACOCHAN'),
    ('00026014', 'C.S.M.C. Bella Esmeralda - Huanta', 'Centro de Salud Mental Comunitario I-3', 'Huanta', None),
    ('00003655', 'Hospital de Apoyo de Huanta "Daniel Alcides Carrión"', 'Hospital II-1', 'Huanta', None),
]


HUAMANGA_FACILITIES = [
    ("CS-SANMARTIN", "C.S. San Martin", "Centro de Salud", "Ayacucho", "MR-BELEN"),
    ("CS-SANTAROSA", "C.S. Santa Rosa", "Centro de Salud", "Ayacucho", "MR-BELEN"),
    ("PS-ELCARMEN", "P.S. El Carmen", "Puesto de Salud", "Carmen Alto", "MR-BELEN"),
    ("CS-SANJUAN", "C.S. San Juan Bautista", "Centro de Salud", "San Juan Bautista", "MR-SAN-JUAN-BAUTISTA"),
    ("HR-AYACUCHO", "H. Regional de Ayacucho", "Hospital", "Ayacucho", "MR-SAN-JUAN-BAUTISTA"),
]


def facility_code(renaes: str) -> str:
    return f"EESS-{renaes}"


def all_facilities() -> list[tuple[str, Optional[str], str, str, str, str, Optional[str]]]:
    rows = [(code, None, name, category, district, "Huamanga", network)
            for code, name, category, district, network in HUAMANGA_FACILITIES]
    rows += [(facility_code(renaes), renaes, name, category, district, PROVINCE, network)
             for renaes, name, category, district, network in FACILITIES]
    return rows


async def seed_micro_networks(conn: asyncpg.Connection) -> dict[str, UUID]:
    ids: dict[str, UUID] = {}
    for code, name in MICRO_NETWORKS:
        existing = await conn.fetchval("SELECT id FROM micro_networks WHERE code = $1", code)
        if existing is None:
            existing = await conn.fetchval(
                "INSERT INTO micro_networks (code, name, network) VALUES ($1, $2, $3) RETURNING id", code, name, NETWORK
            )
        else:
            await conn.execute(
                "UPDATE micro_networks SET network = $2 WHERE id = $1 AND network IS DISTINCT FROM $2", existing, NETWORK
            )
        ids[code] = existing
    return ids


async def seed_health_facilities(conn: asyncpg.Connection, networks: dict[str, UUID]) -> dict[str, UUID]:
    ids: dict[str, UUID] = {}
    for code, renaes, name, category, district, province, network in all_facilities():
        network_id = networks[network] if network else None
        existing = await conn.fetchval(
            """
            SELECT id FROM health_facilities
            WHERE code = $1 OR ltrim(renaes, '0') = ltrim($2, '0') OR lower(name) = lower($3)
            ORDER BY (ltrim(renaes, '0') = ltrim($2, '0')) IS TRUE DESC, (code = $1) DESC
            LIMIT 1
            """,
            code,
            renaes,
            name,
        )
        if existing is None:
            existing = await conn.fetchval(
                """
                INSERT INTO health_facilities (code, name, category, district, province, renaes, micro_network_id)
                VALUES ($1, $2, $3, $4, $5, $6, $7) RETURNING id
                """,
                code,
                name,
                category,
                district,
                province,
                renaes,
                network_id,
            )
        else:
            await conn.execute(
                """
                UPDATE health_facilities
                SET micro_network_id = COALESCE(micro_network_id, $2),
                    renaes = CASE WHEN renaes IS NULL OR ltrim(renaes, '0') = ltrim($3, '0') THEN $3 ELSE renaes END,
                    category = COALESCE(category, $4),
                    district = COALESCE(district, $5),
                    province = COALESCE(province, $6)
                WHERE id = $1
                """,
                existing,
                network_id,
                renaes,
                category,
                district,
                province,
            )
        ids[code] = existing
    return ids
