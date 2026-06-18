from x402_biz.config import get_settings


def seller_enabled() -> bool:
    settings = get_settings()
    has_pay_to = bool(settings.x402_seller_evm_pay_to or settings.x402_seller_svm_pay_to)
    return has_pay_to and bool(settings.x402_public_base_url)
