import json
import urllib.request
import urllib.error
from typing import Optional

from .config import Config
from .models import Project
from .storage import Storage


DEFAULT_FOLLOWUP_PROMPT = """Write a brief, polite, professional follow-up email for an unpaid invoice.
Client: {client_name}
Manuscript: {manuscript_title}
Amount: ${amount:.2f}
Due date: {due_date}
Payment terms: {payment_terms}
Service type: {service_type}

Tone: Friendly but firm. Include invoice reference. No threats. 3-4 sentences max.
Subject line: Follow-up: Invoice for {manuscript_title}"""


def _call_ai(prompt: str, config: Config) -> Optional[str]:
    url = f"{config.ai_endpoint.rstrip('/')}/chat/completions"
    payload = {
        "model": config.ai_model,
        "messages": [
            {"role": "system", "content": "You are a helpful assistant that writes professional follow-up emails for freelance editors."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 300,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=config.ai_timeout) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            return result["choices"][0]["message"]["content"].strip()
    except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError, KeyError):
        return None


def template_followup(project: Project) -> str:
    due = project.due_date.isoformat() if project.due_date else "N/A"
    return f"""Subject: Follow-up: Invoice for {project.manuscript_title}

Dear {project.client_name},

This is a friendly follow-up regarding the invoice for "{project.manuscript_title}" ({project.service_type}), 
amounting to ${project.amount:.2f}, which was due on {due} under {project.payment_terms or "agreed terms"}.

Please let me know if there are any questions or if you need the invoice re-sent. I appreciate your prompt attention to this.

Best regards,
Your Editor"""


def draft_followup(project: Project, config: Config = Config.from_env()) -> str:
    due = project.due_date.isoformat() if project.due_date else "N/A"
    prompt = DEFAULT_FOLLOWUP_PROMPT.format(
        client_name=project.client_name,
        manuscript_title=project.manuscript_title,
        amount=project.amount,
        due_date=due,
        payment_terms=project.payment_terms or "agreed terms",
        service_type=project.service_type,
    )
    ai_result = _call_ai(prompt, config)
    if ai_result:
        return ai_result
    return template_followup(project)