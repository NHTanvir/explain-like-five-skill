#!/usr/bin/env python3
"""Generate answers for every eval case with an Anthropic or OpenAI-compatible model, using the skill's rewrite loop."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKILL = ROOT / "skills" / "explain-like-five" / "SKILL.md"
sys.path.insert(0, str(ROOT / "skills" / "explain-like-five" / "scripts"))
sys.path.insert(0, str(HERE))

import readability  # noqa: E402
from score import load_cases  # noqa: E402

MAX_REWRITES = 2


@dataclass
class Settings:
    provider: str
    model: str
    api_key: str
    base_url: str


def settings_from_env(model: str | None = None) -> Settings:
    provider = os.environ.get("EVAL_PROVIDER", "anthropic")
    chosen = model or os.environ.get("EVAL_MODEL", "")
    if not chosen:
        raise SystemExit("set EVAL_MODEL or pass --model")
    if provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        base = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
    elif provider == "openai":
        key = os.environ.get("OPENAI_API_KEY", "")
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
    else:
        raise SystemExit("EVAL_PROVIDER must be 'anthropic' or 'openai'")
    if not key:
        raise SystemExit(f"missing API key for provider '{provider}'")
    return Settings(provider, chosen, key, base.rstrip("/"))


def _post(url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **headers}
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data: dict[str, Any] = json.loads(resp.read().decode())
    return data


def chat(cfg: Settings, system: str, messages: list[dict[str, str]]) -> str:
    if cfg.provider == "anthropic":
        data = _post(
            f"{cfg.base_url}/v1/messages",
            {"x-api-key": cfg.api_key, "anthropic-version": "2023-06-01"},
            {"model": cfg.model, "max_tokens": 1024, "system": system, "messages": messages},
        )
        return "".join(part.get("text", "") for part in data.get("content", []))
    data = _post(
        f"{cfg.base_url}/chat/completions",
        {"authorization": f"Bearer {cfg.api_key}"},
        {"model": cfg.model, "messages": [{"role": "system", "content": system}, *messages]},
    )
    return str(data["choices"][0]["message"]["content"])


def generate(cfg: Settings, case: dict[str, Any], audiences: dict[str, dict[str, Any]], loop: bool) -> str:
    system = SKILL.read_text(encoding="utf-8") + "\n\naudiences.json:\n" + json.dumps(audiences[case["audience"]])
    messages = [
        {
            "role": "user",
            "content": f"Explain {case['concept']} to {audiences[case['audience']]['label']}. "
            f"Use audience id {case['audience']}. You cannot run scripts; I will measure your draft.",
        }
    ]
    answer = chat(cfg, system, messages)
    for _ in range(MAX_REWRITES if loop else 0):
        result = readability.score_text(answer, audiences[case["audience"]], allow_terms=case["allow"])
        if result["pass"]:
            break
        messages += [
            {"role": "assistant", "content": answer},
            {
                "role": "user",
                "content": "readability.py output:\n"
                + json.dumps(result)
                + "\nRewrite to fix the reasons. Reply with the full answer only.",
            },
        ]
        answer = chat(cfg, system, messages)
    return answer


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate eval answers into a folder. Makes live API calls.")
    parser.add_argument("--out", type=Path, default=HERE / "out")
    parser.add_argument("--model", help="model name; defaults to EVAL_MODEL")
    parser.add_argument("--only", help="run only case ids containing this text")
    parser.add_argument("--no-loop", action="store_true", help="skip the measure-and-rewrite loop")
    args = parser.parse_args(argv)

    cfg = settings_from_env(args.model)
    audiences = readability.load_audiences()
    args.out.mkdir(parents=True, exist_ok=True)
    for case in load_cases():
        if args.only and args.only not in case["id"]:
            continue
        answer = generate(cfg, case, audiences, loop=not args.no_loop)
        (args.out / f"{case['id']}.md").write_text(answer, encoding="utf-8")
        print(f"wrote {case['id']}")
    print(f"next: python3 evals/score.py {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
