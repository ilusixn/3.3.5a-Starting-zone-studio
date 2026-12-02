"""Optional model call. The deterministic designers do not go through here.

A call sends one agent slice: the matching report plus a short race brief.
It does not send the whole project. No key, no call.
"""

from __future__ import annotations

import json
import urllib.request

from .wzsp import Project

SLICES = {
    "World Architect": "world",
    "Lore Architect": "quests",
    "Quest Designer": "quests",
    "NPC and Population Designer": "population",
    "Racial Appearance Director": "appearances",
    "Enemy Ecology & Encounter Director": "ecology",
    "Technical Engineer": "export",
    "QA Director": "gates",
    "World Quality Director": "world",
    "Creative Consistency Director": "quests",
}


def run(project: Project, agent: str, provider: str, model: str, secret) -> dict:
    if agent not in SLICES:
        raise ValueError(f"Unknown agent {agent}.")
    if provider not in ("anthropic", "xai"):
        raise ValueError("Provider must be anthropic or xai.")
    key = secret("anthropic" if provider == "anthropic" else "xai")
    if not key:
        raise ValueError(
            "No API key is stored for that provider. The layout, population, enemies and quests "
            "already come from the deterministic designers. Those passes do not pretend to be a model."
        )
    if not model:
        raise ValueError("Set a model name for this agent in Settings before running it.")
    payload = {
        "agent": agent,
        "race": {
            "id": project.race.race_id,
            "name": project.race.name,
            "source": project.race.source,
            "biome": project.race.biome,
            "faction": project.race.faction,
            "brief": project.race.brief[:1500],
            "enemy_notes": project.race.enemy_notes[:800],
            "destination": project.race.destination_city,
        },
        "report": _slice(project, agent),
    }
    prompt = (
        "You are reviewing one slice of a World Zone Studio project for World of Warcraft 3.3.5. "
        "Do not invent creature ids, display ids, or database columns. "
        "Reply with concrete problems in the supplied slice.\n\n"
        + json.dumps(payload)
    )
    if provider == "anthropic":
        text, usage = _anthropic(key, model, prompt)
    else:
        text, usage = _xai(key, model, prompt)
    return {"agent": agent, "model": model, "provider": provider, "text": text, "usage": usage}


def _slice(project: Project, agent: str):
    key = SLICES[agent]
    if key == "gates":
        return [{"gate": gate.gate, "status": gate.status, "messages": gate.messages[:3]} for gate in project.gates]
    return project.reports.get(key) or {"note": "That pass has not been run."}


def _anthropic(key: str, model: str, prompt: str):
    body = json.dumps({
        "model": model,
        "max_tokens": 800,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    request = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=body,
        headers={
            "content-type": "application/json",
            "x-api-key": key,
            "anthropic-version": "2023-06-01",
        },
    )
    payload = _read(request)
    text = "".join(part.get("text", "") for part in payload.get("content", []) if isinstance(part, dict))
    usage = payload.get("usage") or {}
    prompt_tokens = int(usage.get("input_tokens") or 0)
    completion_tokens = int(usage.get("output_tokens") or 0)
    return text, _cost(prompt_tokens, completion_tokens)


def _xai(key: str, model: str, prompt: str):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 800,
    }).encode()
    request = urllib.request.Request(
        "https://api.x.ai/v1/chat/completions",
        data=body,
        headers={"content-type": "application/json", "authorization": f"Bearer {key}"},
    )
    payload = _read(request)
    text = payload["choices"][0]["message"]["content"]
    usage = payload.get("usage") or {}
    return text, _cost(int(usage.get("prompt_tokens") or 0), int(usage.get("completion_tokens") or 0))


def _read(request: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode())
    except Exception as exc:  # noqa: BLE001
        detail = getattr(exc, "read", lambda: b"")()
        message = detail.decode("utf-8", "replace") if isinstance(detail, bytes) else str(exc)
        raise RuntimeError(message[:500] or str(exc)) from exc


def _cost(prompt_tokens: int, completion_tokens: int) -> dict:
    # A planning estimate, not an invoice. $3 / 1M input and $15 / 1M output.
    cost = (prompt_tokens * 3 + completion_tokens * 15) / 1_000_000
    return {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens, "cost_usd": round(cost, 6)}
