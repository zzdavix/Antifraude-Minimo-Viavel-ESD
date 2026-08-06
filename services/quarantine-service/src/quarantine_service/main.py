from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from quarantine_service.api import commands, health, queries
from quarantine_service.consumers.alert_dispatcher import dispatcher
from quarantine_service.consumers.score_stream_consumer import consumer
from quarantine_service.infrastructure.outbox_relay import relay


@asynccontextmanager
async def lifespan(app: FastAPI):
    relay.start()
    consumer.start()
    dispatcher.start()
    yield
    dispatcher.stop()
    consumer.stop()
    relay.stop()


app = FastAPI(title="Quarantine Service", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(commands.router)
app.include_router(queries.router)
