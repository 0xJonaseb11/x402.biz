from dataclasses import dataclass
from decimal import Decimal
from enum import IntEnum

from x402_biz.config import get_settings


class SpendLevel(IntEnum):
    AUTO = 1
    POLICY = 2
    HUMAN = 3


LEVEL1_MAX = Decimal("10")
LEVEL2_MAX = Decimal("100")


@dataclass(frozen=True)
class SpendDecision:
    level: int
    allowed: bool
    needs_human: bool
    reason: str | None = None

    def to_dict(self) -> dict:
        return {
            "level": self.level,
            "allowed": self.allowed,
            "needs_human": self.needs_human,
            "reason": self.reason,
        }


def classify_amount(amount_usdc: Decimal) -> SpendLevel:
    if amount_usdc < LEVEL1_MAX:
        return SpendLevel.AUTO
    if amount_usdc <= LEVEL2_MAX:
        return SpendLevel.POLICY
    return SpendLevel.HUMAN


def evaluate_spend(
    amount_usdc: Decimal,
    daily_spent_usdc: Decimal,
    daily_cap_usdc: Decimal,
    level2_auto_approve: bool | None = None,
) -> SpendDecision:
    settings = get_settings()
    if level2_auto_approve is not None:
        auto_l2 = level2_auto_approve
    else:
        auto_l2 = settings.spend_level2_auto_approve

    projected = daily_spent_usdc + amount_usdc
    if projected > daily_cap_usdc:
        return SpendDecision(
            level=0,
            allowed=False,
            needs_human=False,
            reason=f"daily cap exceeded: {projected} > {daily_cap_usdc} USDC",
        )

    level = classify_amount(amount_usdc)
    if level == SpendLevel.AUTO:
        return SpendDecision(level=level.value, allowed=True, needs_human=False)

    if level == SpendLevel.POLICY:
        if auto_l2:
            return SpendDecision(level=level.value, allowed=True, needs_human=False)
        return SpendDecision(
            level=level.value,
            allowed=False,
            needs_human=True,
            reason="level 2 policy approval required",
        )

    return SpendDecision(
        level=level.value,
        allowed=False,
        needs_human=True,
        reason="level 3 human approval required",
    )
