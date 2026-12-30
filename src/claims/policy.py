"""Owner policy for claims that are not repeatable rules.

Historical trade case studies and personal position updates/plans must stay
visible as:class:`partly_testable` claims with a written ``policy_reason``, but
they can never become ``testable`` and cannot produce a spec. This module is
deterministic and rule based, for both English and Chinese text.
"""

from __future__ import annotations

import re
from typing import Any

from .chinese import normalize_for_detection

POLICY_REASONS = ("trade_case_study", "own_position")

POLICY_REASON_TEXT = {
    "trade_case_study": (
        "Policy trade_case_study: historical trade example or anecdote; "
        "not a repeatable rule."
    ),
    "own_position": (
        "Policy own_position: personal position update or stated plan for the "
        "creator's own position; not a repeatable rule."
    ),
}

# English historical trade example / case study markers.
_EN_CASE_RE = re.compile(
    r"\b(?:case study|trade case study|historical (?:trade )?example|"
    r"past (?:trade )?example|trade example|example trade|real[- ]life example|"
    r"real trade|back in (?:19|20)\d{2}|"
    r"(?:earlier|last)\s+(?:this\s+|last\s+)?(?:week|month|year)\s+(?:I|we)\s+"
    r"(?:bought|sold|entered|shorted|went long|went short)|"
    r"in (?:19|20)\d{2}[^.]{0,80}\b(?:I|we)\s+"
    r"(?:bought|sold|entered|shorted|went long|went short|traded)\b|"
    r"(?:I|we)\s+(?:bought|sold|entered|shorted|went long|went short|traded)\b"
    r"[^.]{0,80}\b(?:last (?:week|month|year)|back then|at the time|previously)\b|"
    r"(?:my|our)\s+(?:last|recent|previous|past)\s+trade|"
    r"(?:this|that)\s+(?:trade|position)\s+(?:made|lost|earned|returned|worked)|"
    r"when (?:I|we)\s+(?:bought|sold|entered|shorted|went long|went short)\b)",
    re.IGNORECASE,
)

# English personal position update / stated plan for the creator's own position.
_EN_OWN_RE = re.compile(
    r"\b(?:my|our)\s+(?:current\s+)?(?:position|long|short|entry|"
    r"stop(?:[- ]loss)?|target|trade|order|plan|portfolio|holding|holdings)\b|"
    r"\bI(?:'m| am)\s+(?:long|short|holding|adding|trimming|buying|selling|"
    r"taking\s+profits?|watching|waiting|planning|in\s+(?:a\s+)?(?:long|short))\b|"
    r"\bI\s+(?:bought|sold|entered|exited|shorted|covered|added|trimmed|"
    r"just\s+(?:bought|sold|entered|exited))\b|"
    r"\bI\s+(?:hold|have)\s+(?:a\s+|an\s+|the\s+)?"
    r"(?:position|long|short|open\s+position|order|exposure|shares?|contracts?)\b|"
    r"\bI\s+(?:plan\s+to|intend\s+to|will|'ll|am\s+going\s+to)\s+"
    r"(?:buy|sell|enter|exit|add|trim|hold|short|cover)\b|"
    r"\bI(?:'ll| will|'m going to| am going to)\s+"
    r"(?:buy|sell|enter|exit|add|trim|hold|short|cover|take\s+profits?)\b|"
    r"\bplan(?:ning)?\s+to\s+(?:buy|sell|enter|exit|add|trim|hold|short|cover)\b|"
    r"\b(?:position update|trade update|my current position|my plan is)\b|"
    r"\bI(?:'m| am)\s+watching\s+(?:this|that|the)\s+"
    r"(?:level|zone|area|support|resistance|price)\b",
    re.IGNORECASE,
)

# Chinese historical trade example / case study markers.
_ZH_CASE_RE = re.compile(
    r"案例|实例|案例复盘|实战案例|交易案例|举例|举个例子|以.{0,16}为例|"
    r"(?:历史|过去|以往|之前|上次|那次|当年|当时|去年|早些时候)[^。！？]{0,12}"
    r"(?:交易|走势|行情|案例|买入|卖出|做多|做空|进场|建仓)|"
    r"(?:这次|这笔|这一笔|该笔|那次|那一笔)(?:交易|操作|单子|买单|卖单|仓位|多单|空单)|"
    r"(?:复盘|回顾)[^。！？]{0,12}(?:交易|操作|走势|行情|案例)|"
    r"(?:我|我们)(?:当时|之前|上次|去年|早些时候|在[^。！？]{0,16})"
    r"(?:买入|买进|卖出|卖空|做多|做空|进场|建仓|平仓)(?:了|过)?"
)

# Chinese personal position update / stated plan for the creator's own position.
_ZH_OWN_RE = re.compile(
    r"我的?(?:仓位|持仓|多单|空单|多头|空头|成本|均价|止损位?|止盈位?|"
    r"目标位?|进场位?|出场位?|交易计划|计划|操作|实盘)|"
    r"我(?:持有|持仓|拿着)(?:了|着)?|"
    r"我(?:目前|现在|已经|刚|刚刚|今天|昨天|本周|最近|当前)"
    r"(?:持有|持仓|拿着|买了|买进(?:了)?|卖出(?:了)?|卖空(?:了)?|"
    r"做多(?:了)?|做空(?:了)?|进了|进场|建仓|加仓|减仓|平仓|止盈|止损|出场|离场)|"
    r"我(?:(?:刚刚?|今天|昨天|本周|最近|之前|上次|当时)?"
    r"(?:买了|买进了?|卖出了?|做多了?|做空了?|建仓了|加仓了|减仓了|平仓了))|"
    r"我(?:准备|打算|计划|想要|要|会|将在|准备在|打算在|计划在)"
    r"[^。！？]{0,16}(?:买入|买进|卖出|卖空|做多|做空|进场|建仓|加仓|减仓|"
    r"止盈|止损|平仓|持有)|"
    r"我(?:在|以)[^。！？]{0,16}(?:买入|买进|卖出|卖空|做多|做空|进场|建仓|"
    r"加仓|减仓|平仓)|"
    r"我(?:的)?(?:止损|止盈|目标|进场位?|出场位?)(?:放在|设在|定在|看|是)|"
    r"(?:仓位更新|持仓更新|实盘更新|我的实盘)"
)


def detect_policy_reason(quoted_text: str) -> str | None:
    """Return the owner-policy reason for a claim quote, or ``None``."""
    text = normalize_for_detection(str(quoted_text or ""))
    if not text.strip():
        return None
    if _ZH_CASE_RE.search(text) or _EN_CASE_RE.search(text):
        return "trade_case_study"
    if _ZH_OWN_RE.search(text) or _EN_OWN_RE.search(text):
        return "own_position"
    return None


def apply_policy(claim: dict[str, Any]) -> dict[str, Any]:
    """Apply owner policy to a claim in place and return it.

    A policy claim keeps all parsed data, gets ``policy_reason``, and is forced
    to ``partly_testable`` with an explicit reason so it cannot produce a spec.
    """
    reason_code = detect_policy_reason(str(claim.get("quoted_text") or ""))
    claim["policy_reason"] = reason_code
    if reason_code:
        claim["testability"] = "partly_testable"
        claim["testability_reason"] = POLICY_REASON_TEXT[reason_code]
        claim["missing_field"] = None
        claim["short_reason"] = None
        claim["review"] = "needs_human"
    return claim
