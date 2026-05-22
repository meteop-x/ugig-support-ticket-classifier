import csv
import tempfile
import unittest
from pathlib import Path

from ticket_classifier import classify_ticket
from ticket_classifier.cli import main


class TicketClassifierTests(unittest.TestCase):
    def test_billing_duplicate_charge_is_high_priority(self) -> None:
        result = classify_ticket(
            "Charged twice",
            "I was charged twice for my subscription yesterday.",
            "free",
        )

        self.assertEqual(result.category, "billing")
        self.assertEqual(result.priority, "high")
        self.assertIn("charged", result.matched_keywords)

    def test_security_ticket_is_urgent(self) -> None:
        result = classify_ticket(
            "Unauthorized access",
            "We suspect the account was compromised after a phishing email.",
        )

        self.assertEqual(result.category, "security")
        self.assertEqual(result.priority, "urgent")
        self.assertGreaterEqual(result.confidence, 0.7)

    def test_premium_general_question_is_high_priority(self) -> None:
        result = classify_ticket(
            "Question about onboarding",
            "How do I invite a teammate?",
            "enterprise",
        )

        self.assertEqual(result.category, "general")
        self.assertEqual(result.priority, "high")
        self.assertIn("enterprise", result.reason)

    def test_cli_writes_classified_csv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            source = tmp_path / "tickets.csv"
            output = tmp_path / "classified.csv"
            source.write_text(
                "subject,body,customer_tier\n"
                "Cannot login,The reset password link fails,pro\n",
                encoding="utf-8",
            )

            exit_code = main([str(source), "--output", str(output)])

            self.assertEqual(exit_code, 0)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(rows[0]["category"], "account_access")
            self.assertEqual(rows[0]["priority"], "urgent")


if __name__ == "__main__":
    unittest.main()
