# Support Ticket Classifier

Small, auditable support-ticket classification system for the uGig task
"Customer Support Ticket Classification System".

It reads incoming support tickets from CSV or JSONL, assigns:

- a category such as `billing`, `technical_issue`, `account_access`,
  `product_feedback`, `refund`, `security`, or `general`
- a priority level: `urgent`, `high`, `normal`, or `low`
- matched rule evidence so an operator can understand why the decision was made

The implementation is intentionally dependency-free Python so it can run in a
helpdesk export job, cron task, or lightweight API wrapper without requiring an
LLM key. The rule layer is transparent and can be extended per business.

## Quick Start

```powershell
python -m ticket_classifier examples/tickets.csv --output classified.csv
```

Pretty JSONL output:

```powershell
python -m ticket_classifier examples/tickets.csv --format jsonl --pretty
```

Run tests:

```powershell
python -m unittest
```

## Input Format

CSV input defaults to these columns:

- `subject`
- `body`
- optional `customer_tier`

Use custom column names when needed:

```powershell
python -m ticket_classifier tickets.csv `
  --subject-field title `
  --body-field message `
  --tier-field plan `
  --output classified.csv
```

JSONL input is also supported:

```json
{"subject":"Refund request","body":"I was charged twice yesterday","customer_tier":"pro"}
```

## Output Fields

Each output row includes the original ticket fields plus:

- `category`
- `priority`
- `confidence`
- `matched_keywords`
- `reason`

Example:

```csv
subject,category,priority,confidence,matched_keywords,reason
"Charged twice",billing,high,0.86,"charged,twice","billing matched 2 keyword(s); priority raised by billing/payment language"
```

## Classification Approach

The classifier uses weighted keyword groups and priority signals:

- category scoring selects the strongest topic match
- urgent terms such as `down`, `breach`, `cannot login`, and `payment failed`
  raise priority
- paid or enterprise customer tiers can raise priority one level
- security incidents are treated as urgent by default

This gives a deterministic baseline that can be reviewed, tested, and tuned
before adding an optional LLM layer.
