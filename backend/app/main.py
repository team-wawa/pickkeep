from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import config
from app.routers import actions, analyze, appointments, captures, manual, places, push, reminders, share_public, shares

app = FastAPI(title="Screenshot Action API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analyze.router)
app.include_router(actions.router)
app.include_router(captures.router)
app.include_router(shares.router)
app.include_router(share_public.router)
app.include_router(places.router)
app.include_router(appointments.router)
app.include_router(manual.router)
app.include_router(push.router)
app.include_router(reminders.router)


@app.get("/health")
def health():
    """서버가 살아 있는지 확인용"""
    return {"status": "ok", "mock": config.USE_MOCK}
