DEFAULT_SCORE = 70.0


def provider_key(url: str) -> str:
    return url.rstrip("/").lower()
