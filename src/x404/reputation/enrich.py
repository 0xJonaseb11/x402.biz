from x404.db.repositories.reputation import ReputationRepository
from x404.models.discovery import ServiceCandidate
from x404.reputation.agent import ReputationAgent
from x404.reputation.keys import provider_key


def enrich_candidates(
    candidates: list[ServiceCandidate],
    agent: ReputationAgent | None = None,
) -> list[ServiceCandidate]:
    rep = agent or ReputationAgent()
    keys = [provider_key(c.url) for c in candidates]
    stored = ReputationRepository().get_many(keys)

    enriched: list[ServiceCandidate] = []
    for candidate in candidates:
        key = provider_key(candidate.url)
        if key not in stored:
            enriched.append(candidate)
            continue
        blended = rep.blend_score(candidate.url, candidate.reputation_score)
        enriched.append(candidate.model_copy(update={"reputation_score": blended}))
    return enriched
