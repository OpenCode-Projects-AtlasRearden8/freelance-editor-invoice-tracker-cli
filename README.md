# Editor Invoice Tracker

A lightweight CLI tool for freelance editors to track manuscripts, word counts, rate tiers, and invoice status across clients — replacing messy spreadsheets with a clean, local-first workflow.

**Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io)** — beginner-friendly AI education, books, and practical tools.

## Features

- **Project tracking** — Log manuscripts with service type, deadline, word count, and payment terms
- **Rate tiers** — Standard ($0.02/word), Premium ($0.035/word), Rush ($0.06/word), or custom rates
- **Invoice aging reports** — See unpaid invoices grouped by age (Current, 1-30, 31-60, 61-90, 90+ days) in Markdown or JSON
- **Client summaries** — Per-client totals: projects, words, amounts, paid/unpaid balance
- **AI follow-ups** — Optional OpenAI-compatible endpoint (defaults to local Ollama) drafts polite invoice follow-up emails
- **Zero dependencies** — Pure Python standard library (except optional pytest for tests)
- **Local-first** — Data stored in `~/.editor_invoice/projects.json` (configurable via `EDITOR_INVOICE_DATA_DIR`)

## Installation

```bash
# Clone and install in development mode
git clone https://github.com/your-repo/editor-invoice-tracker.git
cd editor-invoice-tracker
pip install -e .
```

Or run directly without installing:

```bash
python -m editor_invoice.cli --help
```

## Usage

### Add a new manuscript project

```bash
editor-invoice add-project \
  --client "Acme Corp" \
  --title "Novel Draft" \
  --service developmental_edit \
  --words 80000 \
  --rate-tier standard \
  --deadline 2026-03-15 \
  --terms "Net 30"
```

### List all projects

```bash
editor-invoice list-projects
```

### Update project status or invoice details

```bash
# Mark as invoiced with amount
editor-invoice update-project proj-1 --invoice-status invoiced --amount 1600.00 --due-date 2026-04-15

# Update word count (recalculates amount automatically)
editor-invoice update-project proj-1 --words 85000

# Change rate tier
editor-invoice update-project proj-1 --rate-tier premium
```

### Generate aging report (unpaid invoices by age)

```bash
# Markdown (default)
editor-invoice aging-report

# JSON for scripting
editor-invoice aging-report --format json
```

### Client summaries

```bash
# Single client, Markdown
editor-invoice client-summary "Acme Corp"

# Single client, JSON
editor-invoice client-summary "Acme Corp" --format json

# All clients overview
editor-invoice client-summary --all
```

### Draft a polite follow-up email for an unpaid invoice

```bash
# Print to stdout
editor-invoice draft-followup proj-1

# Save to file
editor-invoice draft-followup proj-1 --output followup.txt
```

The AI follow-up uses an OpenAI-compatible endpoint. By default it points to **Ollama** at `http://localhost:11434/v1` with model `llama3.1:8b`. Configure via environment variables:

```bash
export EDITOR_INVOICE_AI_ENDPOINT="http://localhost:11434/v1"
export EDITOR_INVOICE_AI_MODEL="llama3.1:8b"
export EDITOR_INVOICE_AI_TIMEOUT="30"
```

If the endpoint is unreachable, a professional template-based draft is used automatically.

### Data directory

By default data lives in `~/.editor_invoice/`. Override with:

```bash
export EDITOR_INVOICE_DATA_DIR="/path/to/your/data"
```

## Rate Tiers

| Tier | Rate per word |
|------|---------------|
| standard | $0.02 |
| premium | $0.035 |
| rush | $0.06 |
| custom | Any value (use `--rate-tier custom` and set via update) |

## Commands Reference

| Command | Description |
|---------|-------------|
| `add-project` | Add a new manuscript project |
| `list-projects` | List all projects in a table |
| `update-project` | Update project fields |
| `remove-project` | Delete a project |
| `aging-report` | Show unpaid invoices by aging bucket |
| `client-summary` | Show summary for one client or all |
| `draft-followup` | Generate follow-up email for unpaid invoice |

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=editor_invoice
```

## License

MIT License — Copyright (c) 2026 Asdale Dynamics, LLC

See [LICENSE](LICENSE) for details.

---

**Asdale Dynamics, LLC** — Indiana, founded October 2026  
Books: *The Massive AI Manual* | Hub: [dylanasdale.github.io](https://dylanasdale.github.io)  
AI education "like a friend would": plain English, step by step, never condescending.