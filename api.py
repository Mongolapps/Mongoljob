from contextlib import asynccontextmanager
import re
from typing import Any, Iterator

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from pydantic import BaseModel, Field

import auth
import database


PUBLIC_JOB_FIELDS = {
    "id",
    "title",
    "category",
    "salary",
    "location",
    "schedule",
    "job_type",
    "requirements",
    "plan",
    "premium_expires_at",
    "views",
    "created_at",
    "company",
    "business_verified",
}


class LoginRequest(BaseModel):
    telegram_id: int = Field(gt=0)


class LoginVerify(BaseModel):
    telegram_id: int = Field(gt=0)
    code: str = Field(pattern=r"^\d{6}$")


class SeekerInput(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    profession: str = Field(min_length=2, max_length=120)
    location: str = Field(min_length=2, max_length=160)
    desired_salary: str = Field(min_length=1, max_length=80)
    phone: str = Field(pattern=r"^[0-9+ ()-]{8,20}$")
    experience: str = Field(default="", max_length=2000)


class BusinessInput(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    category: str = Field(min_length=2, max_length=120)
    phone: str = Field(pattern=r"^[0-9+ ()-]{8,20}$")
    location: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=10, max_length=2000)


class JobInput(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    category: str = Field(min_length=2, max_length=120)
    salary: str = Field(min_length=1, max_length=80)
    location: str = Field(min_length=2, max_length=160)
    schedule: str = Field(min_length=2, max_length=160)
    job_type: str = Field(pattern=r"^(full_time|part_time)$")
    requirements: str = Field(min_length=5, max_length=3000)


class MatchDecision(BaseModel):
    accepted: bool


def serialize_row(row: Any) -> dict[str, Any]:
    """Convert sqlite rows into JSON-safe dictionaries."""
    return dict(row)


def serialize_public_job(row: Any) -> dict[str, Any]:
    """Expose only fields safe for anonymous job browsing."""
    item = dict(row)
    return {key: item[key] for key in PUBLIC_JOB_FIELDS if key in item}


def calculate_match_score(seeker: Any, job: Any) -> tuple[int, str]:
    profession_words = set(
        re.findall(r"[\wА-Яа-яӨөҮү]{3,}", str(seeker["profession"]).lower())
    )
    job_words = set(
        re.findall(
            r"[\wА-Яа-яӨөҮү]{3,}",
            f"{job['title']} {job['requirements']} {job['category']}".lower(),
        )
    )
    overlap = profession_words & job_words
    score = 20
    reasons: list[str] = []
    if overlap:
        score += min(45, len(overlap) * 15)
        reasons.append("Мэргэжил/ур чадвар ойролцоо")
    if (
        str(seeker["location"]).lower() in str(job["location"]).lower()
        or str(job["location"]).lower() in str(seeker["location"]).lower()
    ):
        score += 20
        reasons.append("Байршил тохирсон")
    desired = [
        int(value.replace(",", ""))
        for value in re.findall(r"\d[\d,]*", str(seeker["desired_salary"]))
    ]
    offered = [
        int(value.replace(",", ""))
        for value in re.findall(r"\d[\d,]*", str(job["salary"]))
    ]
    if desired and offered and max(offered) >= min(desired):
        score += 15
        reasons.append("Цалингийн санал тохирсон")
    return min(score, 95), "\n".join(reasons)


@asynccontextmanager
async def lifespan(_: FastAPI) -> Iterator[None]:
    database.init_db()
    yield


app = FastAPI(
    title="ServiGo API",
    description="Mobile API for the ServiGo job marketplace.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "service": "servigo-api"}


@app.post("/api/v1/auth/request", status_code=status.HTTP_202_ACCEPTED, tags=["auth"])
async def request_login(payload: LoginRequest) -> dict[str, str]:
    try:
        await auth.request_login_code(payload.telegram_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Telegram bot-оос код илгээж чадсангүй. Эхлээд bot-д /start илгээнэ үү.",
        ) from exc
    return {"status": "sent"}


@app.post("/api/v1/auth/verify", tags=["auth"])
def verify_login(payload: LoginVerify) -> dict[str, str]:
    try:
        token, expires_at = auth.verify_login_code(payload.telegram_id, payload.code)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return {"access_token": token, "token_type": "bearer", "expires_at": expires_at}


@app.post("/api/v1/auth/logout", status_code=status.HTTP_204_NO_CONTENT, tags=["auth"])
def logout(authorization: str | None = Header(default=None)) -> None:
    auth.logout_session(authorization)


@app.get("/api/v1/jobs", tags=["jobs"])
def list_jobs(
    job_type: str | None = Query(default=None, max_length=40),
    category: str | None = Query(default=None, max_length=80),
    search: str | None = Query(default=None, min_length=2, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    jobs = database.list_jobs(
        job_type=job_type,
        category=category,
        search=search,
        limit=limit,
        offset=offset,
    )
    total = database.count_jobs(job_type=job_type, category=category, search=search)
    return {
        "items": [serialize_public_job(job) for job in jobs],
        "count": len(jobs),
        "total": total,
        "offset": offset,
        "has_more": offset + len(jobs) < total,
    }


@app.get("/api/v1/job-categories", tags=["jobs"])
def list_job_categories() -> dict[str, Any]:
    categories = database.list_job_categories()
    return {"items": categories, "count": len(categories)}


@app.get("/api/v1/jobs/{job_id}", tags=["jobs"])
def get_job(job_id: int) -> dict[str, Any]:
    job = database.get_job(job_id, increment_view=True)
    if job is None or job["status"] != "approved":
        raise HTTPException(status_code=404, detail="Job not found")
    return serialize_public_job(job)


@app.get("/api/v1/me/seeker", tags=["profile"])
def get_my_seeker(user_id: int = Depends(auth.authenticated_user)) -> dict[str, Any]:
    seeker = database.get_seeker(user_id)
    if seeker is None:
        raise HTTPException(status_code=404, detail="Seeker profile not found")
    return serialize_row(seeker)


@app.put("/api/v1/me/seeker", tags=["profile"])
def save_my_seeker(
    payload: SeekerInput,
    user_id: int = Depends(auth.authenticated_user),
) -> dict[str, Any]:
    database.save_seeker({"telegram_id": user_id, **payload.model_dump()})
    return serialize_row(database.get_seeker(user_id))


@app.get("/api/v1/me/business", tags=["profile"])
def get_my_business(user_id: int = Depends(auth.authenticated_user)) -> dict[str, Any]:
    business = database.get_business_by_owner(user_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business profile not found")
    return serialize_row(business)


@app.put("/api/v1/me/business", tags=["profile"])
def save_my_business(
    payload: BusinessInput,
    user_id: int = Depends(auth.authenticated_user),
) -> dict[str, Any]:
    business_id = database.save_business({"owner_id": user_id, **payload.model_dump()})
    return serialize_row(database.get_business(business_id))


@app.post("/api/v1/me/jobs", status_code=status.HTTP_201_CREATED, tags=["employer"])
def create_my_job(
    payload: JobInput,
    user_id: int = Depends(auth.authenticated_user),
) -> dict[str, Any]:
    business = database.get_business_by_owner(user_id)
    if business is None or business["status"] != "approved":
        raise HTTPException(status_code=403, detail="Approved business required")
    job_id = database.add_job(
        {
            "employer_id": user_id,
            "business_id": int(business["id"]),
            **payload.model_dump(),
        }
    )
    return serialize_row(database.get_job(job_id))


@app.get("/api/v1/me/jobs", tags=["employer"])
def get_my_jobs(user_id: int = Depends(auth.authenticated_user)) -> dict[str, Any]:
    rows = database.list_employer_jobs(user_id)
    return {"items": [serialize_row(row) for row in rows], "count": len(rows)}


@app.post("/api/v1/jobs/{job_id}/matches", status_code=status.HTTP_201_CREATED, tags=["match"])
def create_job_match(
    job_id: int,
    user_id: int = Depends(auth.authenticated_user),
) -> dict[str, Any]:
    seeker = database.get_seeker(user_id)
    if seeker is None or seeker["status"] != "approved":
        raise HTTPException(status_code=403, detail="Approved seeker profile required")
    job = database.get_job(job_id)
    if job is None or job["status"] != "approved":
        raise HTTPException(status_code=404, detail="Job not found")
    score, reason = calculate_match_score(seeker, job)
    match, created = database.create_match(job_id, user_id, score, reason)
    if not created:
        raise HTTPException(status_code=409, detail="Match request already exists")
    return serialize_row(match)


@app.get("/api/v1/me/matches", tags=["match"])
def get_my_matches(user_id: int = Depends(auth.authenticated_user)) -> dict[str, Any]:
    seeker = database.get_seeker(user_id)
    if seeker is not None:
        rows = database.list_applicant_matches(user_id)
    else:
        rows = database.list_employer_matches(user_id)
    return {"items": [serialize_row(row) for row in rows], "count": len(rows)}


@app.put("/api/v1/me/matches/{match_id}", tags=["match"])
def decide_match(
    match_id: int,
    payload: MatchDecision,
    user_id: int = Depends(auth.authenticated_user),
) -> dict[str, Any]:
    match = database.get_match(match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Match not found")
    if int(match["employer_id"]) != user_id:
        raise HTTPException(status_code=403, detail="Employer access required")
    database.set_match_status(match_id, "connected" if payload.accepted else "rejected")
    updated = database.get_match(match_id)
    result = serialize_row(updated)
    if not payload.accepted:
        result.pop("employer_phone", None)
        result.pop("applicant_phone", None)
    return result
