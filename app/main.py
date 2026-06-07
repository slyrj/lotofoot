import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database.database import engine
from app.database.models import Base
from app.api.web import router

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("lotofoot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    from app.database.database import SessionLocal
    from app.services.init_data import initialize_app
    db = SessionLocal()
    try:
        initialize_app(db)
    finally:
        db.close()
    yield

app = FastAPI(title="LotoFoot IA", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/web/static"), name="static")
app.include_router(router)
