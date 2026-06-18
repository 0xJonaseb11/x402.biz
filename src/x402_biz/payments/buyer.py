import asyncio
import logging
from typing import Any

import httpx
from x402.http import x402HTTPClient
from x402.http.clients import x402HttpxClient

from x402_biz.payments.factory import get_x402_client
from x402_biz.payments.models import PaidResourceResult

logger = logging.getLogger(__name__)


class X402Buyer:
    def __init__(self, timeout: float = 60.0) -> None:
        self._timeout = timeout

    def pay_for_resource(
        self,
        url: str,
        method: str = "GET",
        network: str = "",
        scheme: str = "exact",
    ) -> PaidResourceResult:
        return asyncio.run(self._pay_for_resource(url, method, network, scheme))

    async def _pay_for_resource(
        self,
        url: str,
        method: str,
        network: str,
        scheme: str,
    ) -> PaidResourceResult:
        client = get_x402_client()
        http_layer = x402HTTPClient(client)

        async with x402HttpxClient(client, timeout=self._timeout) as http:
            response = await self._send(http, url, method)
            settlement = self._extract_settlement(http_layer, response)

            body = response.text[:8000]
            tx = settlement.transaction if settlement else None
            success = response.is_success and (settlement.success if settlement else True)

            return PaidResourceResult(
                url=url,
                status_code=response.status_code,
                network=network or (str(settlement.network) if settlement else ""),
                scheme=scheme,
                body=body,
                success=success,
                tx_signature=tx,
                settlement=settlement.model_dump(mode="json") if settlement else None,
            )

    async def _send(self, http: x402HttpxClient, url: str, method: str) -> httpx.Response:
        verb = method.upper()
        if verb == "POST":
            return await http.post(url, json={})
        if verb == "PUT":
            return await http.put(url, json={})
        return await http.get(url)

    def _extract_settlement(self, http_layer: x402HTTPClient, response: httpx.Response) -> Any:
        try:
            return http_layer.get_payment_settle_response(response.headers.get)
        except ValueError:
            logger.warning(
                "paid response missing settlement header url=%s status=%s",
                response.url,
                response.status_code,
            )
            return None


_buyer: X402Buyer | None = None


def get_buyer() -> X402Buyer:
    global _buyer
    if _buyer is None:
        _buyer = X402Buyer()
    return _buyer
