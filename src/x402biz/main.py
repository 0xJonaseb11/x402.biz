import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from x402biz.config import get_settings
from x402biz.gateway.cors import cors_origins
from x402biz.gateway.routes import health, monitoring, seller, tasks, well_known
from x402biz.seller.enable import seller_enabled
from x402biz.seller.middleware import attach_seller_middleware

logging.basicConfig(level=get_settings().log_level)


def create_app() -> FastAPI:
    app = FastAPI(title="X404 Agent Gateway", version="0.1.0")

    origins = cors_origins()
    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.include_router(health.router)
    app.include_router(tasks.router)
    app.include_router(monitoring.router)
    app.include_router(well_known.router)

    if seller_enabled():
        attach_seller_middleware(app)
        app.include_router(seller.router)

    return app


app = create_app()


def main() -> None:
    import uvicorn

    uvicorn.run(
        "x402biz.main:app",
        host=get_settings().app_host,
        port=get_settings().app_port,
        reload=get_settings().app_env == "development",
    )


if __name__ == "__main__":
    main()
