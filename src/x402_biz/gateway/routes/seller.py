from fastapi import APIRouter, HTTPException, Query

from x402_biz.seller.service import DEFAULT_RESEARCH_QUERY, run_research

router = APIRouter(prefix="/v1/seller", tags=["seller"])


@router.get("/research")
def research(
    query: str = Query(default=DEFAULT_RESEARCH_QUERY, min_length=1, max_length=500),
) -> dict[str, object]:
    try:
        return run_research(query)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
