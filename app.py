"""GhostScroll: 100% local anti-brainrot focus guard unlocked by webcam movement reps."""
from __future__ import annotations

import subprocess
import sys
import threading
import time
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


@dataclass
class GhostScrollState:
    daily_budget_minutes: int = 20
    used_minutes: float = 0.0
    reps_required: int = 10
    reps_completed: int = 0
    total_reps_lifetime: int = 0
    unlock_minutes_reward: int = 15

    @property
    def remaining_minutes(self) -> float:
        return round(max(0.0, self.daily_budget_minutes - self.used_minutes), 2)

    @property
    def is_blurred(self) -> bool:
        return self.remaining_minutes <= 0.0

    def add_usage(self, minutes: float) -> dict:
        self.used_minutes = max(0.0, self.used_minutes + max(0.0, minutes))
        return self.snapshot()

    def record_rep(self, count: int = 1) -> dict:
        self.reps_completed += max(1, count)
        self.total_reps_lifetime += max(1, count)
        unlocked = False
        if self.reps_completed >= self.reps_required:
            self.reps_completed = 0
            self.daily_budget_minutes += self.unlock_minutes_reward
            unlocked = True
        snap = self.snapshot()
        snap["just_unlocked"] = unlocked
        return snap

    def snapshot(self) -> dict:
        return {
            "daily_budget_minutes": self.daily_budget_minutes,
            "used_minutes": round(self.used_minutes, 2),
            "remaining_minutes": self.remaining_minutes,
            "is_blurred": self.is_blurred,
            "reps_required": self.reps_required,
            "reps_completed": self.reps_completed,
            "total_reps_lifetime": self.total_reps_lifetime,
            "unlock_minutes_reward": self.unlock_minutes_reward,
        }


state = GhostScrollState()
app = FastAPI(title="GhostScroll", version="1.0.0")
BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
STATIC_DIR = BASE_DIR / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class UsageUpdate(BaseModel):
    minutes: float = 1.0


class ConfigUpdate(BaseModel):
    daily_budget_minutes: Optional[int] = None
    reps_required: Optional[int] = None


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/status")
def status():
    return state.snapshot()


@app.post("/api/usage")
def add_usage(u: UsageUpdate):
    return state.add_usage(u.minutes)


@app.post("/api/rep")
def record_rep():
    return state.record_rep(1)


@app.post("/api/config")
def config(cfg: ConfigUpdate):
    if cfg.daily_budget_minutes is not None:
        state.daily_budget_minutes = max(1, min(600, cfg.daily_budget_minutes))
    if cfg.reps_required is not None:
        state.reps_required = max(3, min(100, cfg.reps_required))
    return state.snapshot()


def _open_app_window(url: str) -> None:
    time.sleep(1.0)
    try:
        subprocess.Popen(["cmd", "/c", "start", "msedge", f"--app={url}"], shell=False)
    except Exception:
        webbrowser.open(url)


if __name__ == "__main__":
    import uvicorn

    threading.Thread(target=_open_app_window, args=("http://127.0.0.1:8773",), daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=8773)
