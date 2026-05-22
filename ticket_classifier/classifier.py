from __future__ import annotations

from dataclasses import dataclass
import re

from .rules import (
    CATEGORY_KEYWORDS,
    LOW_PRIORITY_KEYWORDS,
    PREMIUM_TIERS,
    URGENT_KEYWORDS,
)


@dataclass(frozen=True)
class ClassificationResult:
    category: str
    priority: str
    confidence: float
    matched_keywords: tuple[str, ...]
    reason: str


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value.casefold()).strip()


class TicketClassifier:
    def __init__(self, category_keywords: dict[str, set[str]] | None = None) -> None:
        self.category_keywords = category_keywords or CATEGORY_KEYWORDS

    def classify(
        self,
        subject: str | None,
        body: str | None,
        customer_tier: str | None = None,
    ) -> ClassificationResult:
        text = normalize_text(f"{subject or ''} {body or ''}")
        tier = normalize_text(customer_tier)
        category, score, matched = self._category_score(text)
        priority, priority_reasons = self._priority(text, category, tier)
        confidence = self._confidence(score, len(matched), text)

        reason_parts = [f"{category} matched {len(matched)} keyword(s)"]
        reason_parts.extend(priority_reasons)
        if not matched:
            reason_parts.append("no strong category keywords found; routed to general")

        return ClassificationResult(
            category=category,
            priority=priority,
            confidence=confidence,
            matched_keywords=tuple(sorted(matched)),
            reason="; ".join(reason_parts),
        )

    def _category_score(self, text: str) -> tuple[str, int, set[str]]:
        best_category = "general"
        best_score = 0
        best_matches: set[str] = set()

        for category, keywords in self.category_keywords.items():
            matches = {keyword for keyword in keywords if keyword in text}
            score = sum(3 if " " in keyword else 1 for keyword in matches)
            if score > best_score:
                best_category = category
                best_score = score
                best_matches = matches

        return best_category, best_score, best_matches

    def _priority(
        self,
        text: str,
        category: str,
        customer_tier: str,
    ) -> tuple[str, list[str]]:
        reasons: list[str] = []
        urgent_matches = [keyword for keyword in URGENT_KEYWORDS if keyword in text]

        if category == "security":
            return "urgent", ["security category is treated as urgent"]

        if urgent_matches:
            return "urgent", [f"urgent signal: {urgent_matches[0]}"]

        high_signals = {"technical_issue", "account_access", "billing", "refund"}
        priority = "high" if category in high_signals else "normal"
        if priority == "high":
            reasons.append(f"priority raised by {category.replace('_', ' ')} category")

        if customer_tier in PREMIUM_TIERS and priority == "normal":
            priority = "high"
            reasons.append(f"customer tier is {customer_tier}")

        if (
            any(keyword in text for keyword in LOW_PRIORITY_KEYWORDS)
            and priority == "normal"
        ):
            priority = "low"
            reasons.append("low-priority wording detected")

        return priority, reasons

    def _confidence(self, score: int, match_count: int, text: str) -> float:
        if not text:
            return 0.0
        if score == 0:
            return 0.35
        return min(0.95, 0.55 + score * 0.08 + match_count * 0.03)


def classify_ticket(
    subject: str | None,
    body: str | None,
    customer_tier: str | None = None,
) -> ClassificationResult:
    return TicketClassifier().classify(subject, body, customer_tier)
