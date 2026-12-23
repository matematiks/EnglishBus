from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import engine, init_db
from app.routers import admin, auth, courses, health, messages, practice, settings as settings_router, study, teacher


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db(engine)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="EnglishBus v3 API",
        version="3.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def no_cache_media_assets(request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/assets/"):
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        return response

    if settings.LEGACY_ASSETS_DIR.exists():
        app.mount(
            "/assets",
            StaticFiles(directory=str(settings.LEGACY_ASSETS_DIR)),
            name="assets",
        )

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(courses.router)
    app.include_router(study.router)
    app.include_router(practice.router)
    app.include_router(admin.router)
    app.include_router(teacher.router)
    app.include_router(messages.router)
    app.include_router(settings_router.router)

    dist_dir = settings.FRONTEND_DIST_DIR.resolve()
    app_assets_dir = dist_dir / "app-assets"
    if app_assets_dir.exists():
        app.mount(
            "/app-assets",
            StaticFiles(directory=str(app_assets_dir)),
            name="app-assets",
        )

    if dist_dir.exists():
        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str):
            if full_path.startswith(("api/", "assets/", "app-assets/")) or full_path in ("api", "assets", "app-assets"):
                raise HTTPException(status_code=404, detail="Not found")

            index_file = dist_dir / "index.html"
            if full_path:
                candidate = (dist_dir / full_path).resolve()
                if dist_dir in candidate.parents and candidate.is_file():
                    if candidate == index_file.resolve():
                        return FileResponse(
                            candidate,
                            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
                        )
                    return FileResponse(candidate)

            if index_file.is_file():
                return FileResponse(
                    index_file,
                    headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
                )
            raise HTTPException(status_code=404, detail="Frontend build bulunamadi.")

    return app


app = create_app()
