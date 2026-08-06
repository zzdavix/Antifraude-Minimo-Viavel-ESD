from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from scoring_service.api import events, flags, health
from scoring_service.infrastructure.outbox_relay import relay


@asynccontextmanager
async def lifespan(app: FastAPI):
    relay.start()
    yield
    relay.stop()


app = FastAPI(title="Scoring Service", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(events.router)
app.include_router(flags.router)
