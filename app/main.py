from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.chat import router as chat_router
from app.api.health import router as health_router
from app.api.investigations import router as investigations_router
from app.api.models import router as models_router
from app.config import get_settings

settings = get_settings()
templates = Jinja2Templates(directory=settings.project_root / "app" / "templates")


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield


app = FastAPI(
    title="AgentOps Workbench",
    version="0.2.0",
    description="Evidence-driven AI incident investigation with switchable model providers.",
    lifespan=lifespan,
)
app.mount(
    "/static",
    StaticFiles(directory=settings.project_root / "app" / "static"),
    name="static",
)
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(investigations_router)
app.include_router(models_router)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"provider": settings.provider, "model": settings.ollama_chat_model},
    )
