from decimal import Decimal

from x402_biz.models.discovery import ServiceCandidate


def rank_candidates(
    candidates: list[ServiceCandidate],
    budget_usdc: Decimal,
    preferred_networks: list[str],
) -> list[ServiceCandidate]:
    if not candidates:
        return []

    preferred = set(preferred_networks)
    max_relevance = max(len(candidates), 1)

    scored: list[ServiceCandidate] = []
    for index, candidate in enumerate(candidates):
        relevance = 1.0 - (index / max_relevance)
        reputation = candidate.reputation_score / 100.0
        if candidate.price_usdc <= budget_usdc:
            price_fit = 1.0
        elif budget_usdc > 0:
            over = float(candidate.price_usdc / budget_usdc)
            price_fit = max(0.0, 1.0 - (over - 1.0))
        else:
            price_fit = 0.0
        network_match = 1.0 if candidate.network in preferred else 0.0

        rank_score = (
            0.4 * relevance + 0.3 * reputation + 0.2 * price_fit + 0.1 * network_match
        )
        scored.append(candidate.model_copy(update={"rank_score": round(rank_score, 4)}))

    scored.sort(key=lambda c: c.rank_score, reverse=True)
    return scored


def select_top(
    candidates: list[ServiceCandidate],
    budget_usdc: Decimal,
    preferred_networks: list[str],
) -> ServiceCandidate | None:
    ranked = rank_candidates(candidates, budget_usdc, preferred_networks)
    for candidate in ranked:
        if candidate.price_usdc <= budget_usdc:
            return candidate
    return ranked[0] if ranked else None
