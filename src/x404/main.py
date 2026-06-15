import logging

from fastapi import FastAPI

from x404.config import get_settings
from x404.gateway.routes import health, tasks

logging.basicConfig(level=get_settings().log_level)

app = FastAPI(title="X404 Agent Gateway", version="0.1.0")

app.include_router(health.router)
app.include_router(tasks.router)


def main() -> None:
    import uvicorn

    uvicorn.run(
        "x404.main:app",
        host=get_settings().app_host,
        port=get_settings().app_port,
        reload=get_settings().app_env == "development",
    )


if __name__ == "__main__":
    main()
