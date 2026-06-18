import logging

from eth_account import Account
from x402 import x402Client
from x402.mechanisms.evm import EthAccountSigner
from x402.mechanisms.evm.exact.register import register_exact_evm_client
from x402.mechanisms.svm import KeypairSigner
from x402.mechanisms.svm.exact.register import register_exact_svm_client

from x402_biz.config import get_settings

logger = logging.getLogger(__name__)

_client: x402Client | None = None


def get_x402_client() -> x402Client:
    global _client
    if _client is not None:
        return _client

    settings = get_settings()
    client = x402Client()
    registered = False

    if settings.evm_private_key:
        account = Account.from_key(settings.evm_private_key)
        register_exact_evm_client(client, EthAccountSigner(account))
        registered = True

    if settings.svm_private_key:
        signer = KeypairSigner.from_base58(settings.svm_private_key)
        register_exact_svm_client(client, signer)
        registered = True

    if not registered:
        raise RuntimeError("configure EVM_PRIVATE_KEY and/or SVM_PRIVATE_KEY for x402 payments")

    _client = client
    return _client


def reset_x402_client() -> None:
    global _client
    _client = None
