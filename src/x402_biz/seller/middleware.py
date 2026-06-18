from fastapi import FastAPI, Request, Response
from x402.http.middleware.fastapi import payment_middleware

from x402_biz.seller.routes_config import build_seller_routes
from x402_biz.seller.server import get_resource_server


def attach_seller_middleware(app: FastAPI) -> None:
    routes = build_seller_routes()
    server = get_resource_server()
    handler = payment_middleware(routes, server)

    @app.middleware("http")
    async def x402_seller_middleware(request: Request, call_next) -> Response:
        return await handler(request, call_next)
