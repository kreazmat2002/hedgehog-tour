import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, EmailStr
from app.config import settings
from app.db import get_pool

router = APIRouter(prefix="/api", tags=["auth-profile"])


class RegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    default_departure_city: str = "Славгород"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


def _hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _create_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


async def get_current_user(authorization: Optional[str] = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Требуется авторизация")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return {"id": payload["sub"], "email": payload["email"]}
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Недействительный или истёкший токен")


@router.post("/auth/register")
async def register(req: RegisterRequest):
    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Пароль должен быть не короче 6 символов")
    pool = get_pool()
    async with pool.acquire() as conn:
        existing = await conn.fetchval("SELECT user_id FROM users WHERE email = $1", req.email.lower())
        if existing:
            raise HTTPException(status_code=409, detail="Пользователь с таким e-mail уже существует")

        row = await conn.fetchrow(
            """
            INSERT INTO users (email, password_hash, full_name, default_departure_city)
            VALUES ($1, $2, $3, $4)
            RETURNING user_id, email, full_name, default_departure_city
            """,
            req.email.lower(),
            _hash_pw(req.password),
            req.full_name.strip(),
            req.default_departure_city.strip() or "Славгород",
        )
        token = _create_token(str(row["user_id"]), row["email"])
        return {
            "token": token,
            "user": {
                "id": str(row["user_id"]),
                "email": row["email"],
                "full_name": row["full_name"],
                "default_departure_city": row["default_departure_city"],
            },
        }


@router.post("/auth/login")
async def login(req: LoginRequest):
    pool = get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT user_id, email, password_hash, full_name, default_departure_city FROM users WHERE email = $1",
            req.email.lower(),
        )
        if not row or row["password_hash"] != _hash_pw(req.password):
            raise HTTPException(status_code=401, detail="Неверный e-mail или пароль")

        token = _create_token(str(row["user_id"]), row["email"])
        return {
            "token": token,
            "user": {
                "id": str(row["user_id"]),
                "email": row["email"],
                "full_name": row["full_name"],
                "default_departure_city": row["default_departure_city"],
            },
        }


@router.get("/profile")
async def get_profile(current_user: dict = Depends(get_current_user)):
    pool = get_pool()
    async with pool.acquire() as conn:
        user_row = await conn.fetchrow(
            "SELECT user_id, email, full_name, default_departure_city FROM users WHERE user_id = $1::uuid",
            current_user["id"],
        )
        if not user_row:
            raise HTTPException(status_code=404, detail="Пользователь не найден")

        trips_rows = await conn.fetch(
            """
            SELECT trip_id, title, region_name, departure_city, start_date, end_date,
                   days_count, budget, total_cost, transport_type
            FROM trips
            WHERE user_id = $1::uuid AND is_saved = TRUE
            ORDER BY created_at DESC
            """,
            current_user["id"],
        )

        return {
            "user": {
                "id": str(user_row["user_id"]),
                "email": user_row["email"],
                "full_name": user_row["full_name"],
                "default_departure_city": user_row["default_departure_city"],
            },
            "trips_count": len(trips_rows),
            "saved_trips": [
                {
                    "id": str(t["trip_id"]),
                    "title": t["title"],
                    "region_name": t["region_name"],
                    "departure_city": t["departure_city"],
                    "start_date": t["start_date"].isoformat(),
                    "end_date": t["end_date"].isoformat(),
                    "days_count": int(t["days_count"]),
                    "budget": float(t["budget"]),
                    "total_cost": float(t["total_cost"]),
                    "transport_type": t["transport_type"],
                }
                for t in trips_rows
            ],
        }