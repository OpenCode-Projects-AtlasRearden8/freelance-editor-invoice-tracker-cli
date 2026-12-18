#!/usr/bin/env python3
import argparse
import json
import sys
from datetime import date, datetime
from typing import Optional

from .models import Project
from .reports import RATE_TIERS
from .storage import Storage
from .reports import (
    aging_report_markdown,
    aging_report_json,
    client_summary_markdown,
    client_summary_json,
    all_clients_summary_markdown,
    all_clients_summary_json,
)
from .ai import draft_followup


def parse_date(s: str) -> Optional[date]:
    if not s:
        return None
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def parse_rate_tier(tier: str) -> float:
    tier_lower = tier.lower()
    if tier_lower in RATE_TIERS:
        return RATE_TIERS[tier_lower]
    try:
        return float(tier)
    except ValueError:
        return RATE_TIERS["standard"]


def cmd_add(args: argparse.Namespace) -> int:
    storage = Storage()
    proj_id = storage.next_id()
    rate = parse_rate_tier(args.rate_tier)
    amount = args.words * rate
    p = Project(
        id=proj_id,
        client_name=args.client,
        manuscript_title=args.title,
        service_type=args.service,
        word_count=args.words,
        rate_tier=args.rate_tier,
        rate_per_word=rate,
        deadline=parse_date(args.deadline),
        payment_terms=args.terms,
        status="in_progress",
        invoice_status="unpaid",
        amount=round(amount, 2),
    )
    storage.add(p)
    print(f"Added project {proj_id}: {args.title} for {args.client} (${amount:.2f})")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    storage = Storage()
    projects = storage.list_all()
    if not projects:
        print("No projects found.")
        return 0
    print(f"{'ID':<10} {'Client':<20} {'Title':<30} {'Words':>8} {'Amount':>10} {'Status':<12} {'Invoice':<8}")
    print("-" * 100)
    for p in projects:
        print(f"{p.id:<10} {p.client_name:<20} {p.manuscript_title:<30} {p.word_count:>8,} ${p.amount:>10,.2f} {p.status:<12} {p.invoice_status:<8}")
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    storage = Storage()
    update_kwargs = {}
    if args.status:
        update_kwargs["status"] = args.status
    if args.invoice_status:
        update_kwargs["invoice_status"] = args.invoice_status
    if args.amount is not None:
        update_kwargs["amount"] = args.amount
    if args.words is not None:
        update_kwargs["word_count"] = args.words
        rate = parse_rate_tier(storage.get(args.id).rate_tier) if storage.get(args.id) else 0.02
        update_kwargs["rate_per_word"] = rate
        update_kwargs["amount"] = round(args.words * rate, 2)
    if args.deadline:
        update_kwargs["deadline"] = parse_date(args.deadline)
    if args.invoice_date:
        update_kwargs["invoice_date"] = parse_date(args.invoice_date)
    if args.due_date:
        update_kwargs["due_date"] = parse_date(args.due_date)
    if args.terms:
        update_kwargs["payment_terms"] = args.terms
    if args.notes is not None:
        update_kwargs["notes"] = args.notes
    if args.rate_tier:
        update_kwargs["rate_tier"] = args.rate_tier
        update_kwargs["rate_per_word"] = parse_rate_tier(args.rate_tier)
        proj = storage.get(args.id)
        if proj:
            update_kwargs["amount"] = round(proj.word_count * update_kwargs["rate_per_word"], 2)
    if args.service:
        update_kwargs["service_type"] = args.service
    if args.title:
        update_kwargs["manuscript_title"] = args.title
    if args.client:
        update_kwargs["client_name"] = args.client
    if update_kwargs:
        updated = storage.update(args.id, **update_kwargs)
        if updated:
            print(f"Updated project {args.id}")
        else:
            print(f"Project {args.id} not found", file=sys.stderr)
            return 1
    else:
        print("No updates specified")
        return 1
    return 0


def cmd_remove(args: argparse.Namespace) -> int:
    storage = Storage()
    if storage.remove(args.id):
        print(f"Removed project {args.id}")
    else:
        print(f"Project {args.id} not found", file=sys.stderr)
        return 1
    return 0


def cmd_aging(args: argparse.Namespace) -> int:
    storage = Storage()
    if args.format == "json":
        print(aging_report_json(storage))
    else:
        print(aging_report_markdown(storage))
    return 0


def cmd_client(args: argparse.Namespace) -> int:
    storage = Storage()
    if args.all:
        if args.format == "json":
            print(all_clients_summary_json(storage))
        else:
            print(all_clients_summary_markdown(storage))
    else:
        if not args.name:
            print("Client name required", file=sys.stderr)
            return 1
        if args.format == "json":
            print(client_summary_json(storage, args.name))
        else:
            print(client_summary_markdown(storage, args.name))
    return 0


def cmd_followup(args: argparse.Namespace) -> int:
    storage = Storage()
    proj = storage.get(args.id)
    if not proj:
        print(f"Project {args.id} not found", file=sys.stderr)
        return 1
    email = draft_followup(proj)
    if args.output:
        with open(args.output, "w") as f:
            f.write(email)
        print(f"Follow-up saved to {args.output}")
    else:
        print(email)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="editor-invoice",
        description="Freelance editor manuscript and invoice tracker",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # add-project
    p_add = sub.add_parser("add-project", help="Add a new manuscript project")
    p_add.add_argument("--client", required=True, help="Client name")
    p_add.add_argument("--title", required=True, help="Manuscript title")
    p_add.add_argument("--service", required=True, help="Service type (e.g., developmental_edit, copy_edit, proofread)")
    p_add.add_argument("--words", type=int, default=0, help="Word count")
    p_add.add_argument("--rate-tier", choices=list(RATE_TIERS.keys()) + ["custom"], default="standard", help="Rate tier")
    p_add.add_argument("--deadline", help="Deadline (YYYY-MM-DD)")
    p_add.add_argument("--terms", help="Payment terms (e.g., Net 30)")
    p_add.set_defaults(func=cmd_add)

    # list-projects
    p_list = sub.add_parser("list-projects", help="List all projects")
    p_list.set_defaults(func=cmd_list)

    # update-project
    p_update = sub.add_parser("update-project", help="Update a project")
    p_update.add_argument("id", help="Project ID")
    p_update.add_argument("--status", help="Project status (in_progress, submitted, invoiced, completed)")
    p_update.add_argument("--invoice-status", help="Invoice status (unpaid, paid, overdue)")
    p_update.add_argument("--amount", type=float, help="Invoice amount")
    p_update.add_argument("--words", type=int, help="Word count")
    p_update.add_argument("--rate-tier", choices=list(RATE_TIERS.keys()) + ["custom"], help="Rate tier")
    p_update.add_argument("--deadline", help="Deadline (YYYY-MM-DD)")
    p_update.add_argument("--invoice-date", help="Invoice date (YYYY-MM-DD)")
    p_update.add_argument("--due-date", help="Due date (YYYY-MM-DD)")
    p_update.add_argument("--terms", help="Payment terms")
    p_update.add_argument("--notes", help="Notes")
    p_update.add_argument("--service", help="Service type")
    p_update.add_argument("--title", help="Manuscript title")
    p_update.add_argument("--client", help="Client name")
    p_update.set_defaults(func=cmd_update)

    # remove-project
    p_remove = sub.add_parser("remove-project", help="Remove a project")
    p_remove.add_argument("id", help="Project ID")
    p_remove.set_defaults(func=cmd_remove)

    # aging-report
    p_aging = sub.add_parser("aging-report", help="Generate invoice aging report")
    p_aging.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format")
    p_aging.set_defaults(func=cmd_aging)

    # client-summary
    p_client = sub.add_parser("client-summary", help="Generate client summary")
    p_client.add_argument("name", nargs="?", help="Client name")
    p_client.add_argument("--all", action="store_true", help="Show all clients")
    p_client.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format")
    p_client.set_defaults(func=cmd_client)

    # draft-followup
    p_follow = sub.add_parser("draft-followup", help="Draft a polite follow-up email for unpaid invoice")
    p_follow.add_argument("id", help="Project ID")
    p_follow.add_argument("--output", "-o", help="Save to file")
    p_follow.set_defaults(func=cmd_followup)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())