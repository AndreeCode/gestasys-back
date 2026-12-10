from uuid import UUID

import asyncpg

from ....core.config.config import config
from ....core.security.password import generate_password, hash_password

USERS = [
    {
        "username": "superadmin", "email": "superadmin@gestasys.pe", "password": "Gestasys-Red-2026",
        "full_name": "Andrea Morales", "role": "superadmin", "dni": "72451836",
    },
    {
        "username": "admin.huanta", "email": "admin.huanta@gestasys.pe", "password": "Microred-Huanta-2026",
        "full_name": "Carlos Ramirez", "role": "admin", "dni": "71204583", "micro_network": "MR-HUANTA",
    },
    {
        "username": "admin.secce", "email": "admin.secce@gestasys.pe", "password": "Microred-Secce-2026",
        "full_name": "Rosa Huaman", "role": "admin", "dni": "71935862", "micro_network": "MR-SAN-JOSE-DE-SECCE",
    },
    {
        "username": "registrador.maynay", "email": "registrador.maynay@gestasys.pe", "password": "Registro-Maynay-2026",
        "full_name": "Lucia Torres", "role": "registrador", "dni": "72608147", "facility": "EESS-00003659",
    },
    {
        "username": "registrador.secce", "email": "registrador.secce@gestasys.pe", "password": "Registro-Secce-2026",
        "full_name": "Miguel Quispe", "role": "registrador", "dni": "73741296", "facility": "EESS-00003667",
    },
]


async def seed_users(
    conn: asyncpg.Connection, roles: dict[str, UUID], networks: dict[str, UUID], facilities: dict[str, UUID]
) -> dict[str, UUID]:
    ids: dict[str, UUID] = {}
    for seed in USERS:
        existing = await conn.fetchval("SELECT id FROM users WHERE lower(username) = $1", seed["username"])
        if existing:
            ids[seed["username"]] = existing
            continue
        password = generate_password() if config.is_production else seed["password"]
        ids[seed["username"]] = await conn.fetchval(
            """
            INSERT INTO users (username, email, password_hash, role_id, full_name, dni, password_changed_at,
                               must_change_password, micro_network_id, health_facility_id)
            VALUES ($1, $2, $3, $4, $5, $6, NOW(), $7, $8, $9)
            RETURNING id
            """,
            seed["username"],
            seed["email"],
            hash_password(password),
            roles[seed["role"]],
            seed["full_name"],
            seed["dni"],
            config.is_production,
            networks.get(seed.get("micro_network", "")),
            facilities.get(seed.get("facility", "")),
        )
        if config.is_production:
            print(f"  usuario {seed['username']}: contrasena temporal {password} (se pide cambiarla al ingresar)")
    return ids
