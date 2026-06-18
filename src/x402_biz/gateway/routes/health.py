from fastapi import APIRouter

from x402_biz.seller.enable import seller_enabled

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str | bool]:
    return {"status": "ok", "seller_enabled": seller_enabled()}
