import json
from datetime import date, datetime, timezone
from typing import List

from .models import Project
from .storage import Storage


RATE_TIERS = {
    "standard": 0.02,
    "premium": 0.035,
    "rush": 0.06,
}


def format_date(d: date) -> str:
    return d.isoformat()


def aging_report_markdown(storage: Storage) -> str:
    report = storage.aging_report()
    lines = [
        "# Invoice Aging Report",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        f"**Total Unpaid: ${report['total_unpaid']:.2f}**",
        f"**Total Projects: {report['total_projects']}**",
        "",
        "| Band | Count | Amount |",
        "|------|-------|--------|",
    ]
    for band in report["bands"]:
        lines.append(f"| {band['label']} | {band['count']} | ${band['total_amount']:.2f} |")
    return "\n".join(lines)


def aging_report_json(storage: Storage) -> str:
    return json.dumps(storage.aging_report(), indent=2)


def client_summary_markdown(storage: Storage, client_name: str) -> str:
    summary = storage.client_summary(client_name)
    lines = [
        f"# Client Summary: {client_name}",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        f"**Projects:** {summary['project_count']}",
        f"**Total Words:** {summary['total_words']:,}",
        f"**Total Amount:** ${summary['total_amount']:.2f}",
        f"**Paid:** ${summary['paid']:.2f}",
        f"**Unpaid:** ${summary['unpaid']:.2f}",
        "",
        "## Projects",
        "",
        "| Manuscript | Words | Amount | Invoice Status | Deadline |",
        "|------------|-------|--------|----------------|----------|",
    ]
    for proj in summary["projects"]:
        deadline = proj["deadline"] or "—"
        lines.append(
            f"| {proj['title']} | {proj['word_count']:,} | ${proj['amount']:.2f} | {proj['invoice_status']} | {deadline} |"
        )
    return "\n".join(lines)


def client_summary_json(storage: Storage, client_name: str) -> str:
    return json.dumps(storage.client_summary(client_name), indent=2)


def all_clients_summary_markdown(storage: Storage) -> str:
    clients = sorted({p.client_name for p in storage.list_all()})
    lines = [
        "# All Clients Summary",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
    ]
    for client in clients:
        s = storage.client_summary(client)
        lines.append(
            f"- **{client}**: {s['project_count']} projects, "
            f"{s['total_words']:,} words, ${s['total_amount']:.2f} total "
            f"(${s['paid']:.2f} paid, ${s['unpaid']:.2f} unpaid)"
        )
    return "\n".join(lines)


def all_clients_summary_json(storage: Storage) -> str:
    clients = sorted({p.client_name for p in storage.list_all()})
    return json.dumps({c: storage.client_summary(c) for c in clients}, indent=2)