"""Authenticated asynchronous renderer API. One job at a time; optional online speech synthesis."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import shutil
import threading
import time
import uuid
from typing import Annotated
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from render_video import render, font

API_KEY = os.getenv("RENDER_API_KEY", "")
JOBS_ROOT = Path(os.getenv("JOBS_DIRECTORY", "/tmp/mahbub-reels"))
LOCK = threading.RLock()
EXECUTOR = ThreadPoolExecutor(max_workers=1)
JOBS: dict[str, dict] = {}
KEYS: dict[str, str] = {}

class Scene(BaseModel):
    model_config = ConfigDict(extra="forbid")
    heading: str = Field(min_length=1, max_length=85)
    body: str = Field(min_length=1, max_length=155)
    narration: str = Field(default="", max_length=155)

class Job(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    request_key: str = Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9._-]+$")
    duration_seconds: int = Field(ge=15, le=60)
    width: int = Field(default=720)
    category_label: str = Field(default="ডেভ টিপস", max_length=45)
    source_name: str = Field(default="", max_length=80)
    source_published_at: str = Field(default="", max_length=40)
    image_base64: str = Field(default="", max_length=14_000_000)
    scenes: list[Scene] = Field(min_length=5, max_length=5)

@asynccontextmanager
async def lifespan(app: FastAPI):
    if len(API_KEY) < 32:
        raise RuntimeError("Set RENDER_API_KEY to a random secret of at least 32 characters before starting.")
    font(24)  # fail loudly rather than produce broken Bengali glyphs
    JOBS_ROOT.mkdir(parents=True, exist_ok=True)
    # Free hosting is ephemeral; unfinished jobs never masquerade as complete.
    yield

app = FastAPI(title="Mahbub Tonoy Reels Renderer", version="1.1.0", lifespan=lifespan, docs_url=None, redoc_url=None)

def authenticate(authorization: str | None) -> None:
    expected = "Bearer " + API_KEY
    if not API_KEY or not hmac.compare_digest((authorization or "").encode(), expected.encode()):
        raise HTTPException(401, "Invalid renderer authorization.")

def cleanup() -> None:
    finished = sorted(((k, v) for k, v in JOBS.items() if v["status"] in ("done", "failed")), key=lambda pair: pair[1]["created_at"])
    now = time.time()
    for i, (job_id, v) in enumerate(finished):
        if now-v["created_at"] > 6*3600 or i < len(finished)-2:
            shutil.rmtree(JOBS_ROOT/job_id, ignore_errors=True)
            KEYS.pop(v["request_key"], None)
            JOBS.pop(job_id, None)

def work(job_id: str, payload: dict) -> None:
    with LOCK: JOBS[job_id]["status"] = "rendering"
    try:
        meta = render(payload, JOBS_ROOT/job_id)
        with LOCK:
            JOBS[job_id].update(status="done", metadata=meta)
    except Exception as exc:
        with LOCK:
            JOBS[job_id].update(status="failed", error=str(exc)[:2200])

def public(job_id: str) -> dict:
    j = JOBS[job_id]
    return {k: v for k, v in {"job_id": job_id, "status": j["status"], "metadata": j.get("metadata"), "error": j.get("error")}.items() if v is not None}

@app.get("/health")
def health():
    return {"ok": True, "renderer": "mahbub-tonoy-reels", "version": "1.1.0", "max_seconds": 60}

@app.post("/jobs", status_code=202)
async def create_job(request: Request, authorization: Annotated[str | None, Header()] = None):
    authenticate(authorization)
    # Stream with a limit, rather than trusting Content-Length.
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > 15_000_000:
            raise HTTPException(413, "Request body exceeds 15 MB.")
    try:
        parsed = Job.model_validate_json(bytes(data))
    except (ValidationError, ValueError):
        raise HTTPException(422, "Invalid job: exactly five scenes, 15–60 integer seconds, and short text are required.")
    if parsed.width not in (720, 1080):
        raise HTTPException(422, "Width must be 720 or 1080.")
    for scene in parsed.scenes:
        if not re.search(r"[\u0980-\u09ff]", scene.heading):
            raise HTTPException(422, "Each scene heading must contain Bangla.")
    payload = parsed.model_dump()
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    with LOCK:
        cleanup()
        existing = KEYS.get(parsed.request_key)
        if existing:
            if JOBS[existing]["digest"] != digest:
                raise HTTPException(409, "This request key was already used for different content.")
            return public(existing)
        if any(j["status"] in ("queued", "rendering") for j in JOBS.values()):
            raise HTTPException(429, "The single rendering slot is busy. Let the previous job finish.")
        job_id = uuid.uuid4().hex
        JOBS[job_id] = {"status": "queued", "request_key": parsed.request_key, "digest": digest, "created_at": time.time()}
        KEYS[parsed.request_key] = job_id
        EXECUTOR.submit(work, job_id, payload)
        return public(job_id)

def get_job(job_id: str, authorization: str | None) -> dict:
    authenticate(authorization)
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        raise HTTPException(404, "Unknown job.")
    with LOCK:
        if job_id not in JOBS:
            raise HTTPException(404, "Job not found. Free hosting may have restarted; rerender before publishing.")
        return public(job_id)

@app.get("/jobs/{job_id}")
def job_status(job_id: str, authorization: Annotated[str | None, Header()] = None):
    return get_job(job_id, authorization)

@app.get("/jobs/{job_id}/video")
def download_video(job_id: str, authorization: Annotated[str | None, Header()] = None):
    j = get_job(job_id, authorization)
    if j["status"] != "done":
        raise HTTPException(409, "Video is not ready.")
    return FileResponse(JOBS_ROOT/job_id/"reel.mp4", media_type="video/mp4", filename=f"mahbub-tonoy-{job_id[:8]}.mp4", headers={"Cache-Control": "no-store"})

@app.get("/jobs/{job_id}/cover")
def download_cover(job_id: str, authorization: Annotated[str | None, Header()] = None):
    j = get_job(job_id, authorization)
    if j["status"] != "done": raise HTTPException(409, "Cover is not ready.")
    return FileResponse(JOBS_ROOT/job_id/"cover.jpg", media_type="image/jpeg", headers={"Cache-Control": "no-store"})
