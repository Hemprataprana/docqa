from contextlib import asynccontextmanager
from fastapi import FastAPI
from app import models  # noqa: F401  (importing registers the tables)
from app.api import documents
from app.database import Base, engine

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # create tables if missing
    yield

app = FastAPI(
    title="DocQA",
    description="Upload documents and ask questions about them.",
    lifespan=lifespan,
)
app.include_router(documents.router)

@app.get("/health")
def health():
    return {"status": "ok"}