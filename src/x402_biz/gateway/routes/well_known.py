from fastapi import APIRouter

from x402_biz.seller.manifests import build_agent_card, build_x402_manifest

router = APIRouter(tags=["well-known"])


@router.get("/.well-known/x402")
def well_known_x402() -> dict[str, object]:
    return build_x402_manifest()


@router.get("/.well-known/agent-card.json")
def well_known_agent_card() -> dict[str, object]:
    return build_agent_card()
