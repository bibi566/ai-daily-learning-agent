#!/usr/bin/env python3
"""Minimal runner for the AI Daily Learning Agent skills.

Loads a Markdown skill prompt, substitutes `{variable}` placeholders from the
command line, calls an OpenAI-compatible chat endpoint (xAI/Grok by default),
and writes the returned Markdown to an output file.

Usage:
    export XAI_API_KEY="your-key-here"
    python3 scripts/run_agent.py \
        --skill skills/daily_study_planner.md \
        --var target_language=Japanese \
        --var current_level="Beginner (CEFR A1)" \
        --var daily_minutes=40 \
        --out plans/today.md

The script depends only on the Python standard library.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a Daily Learning Agent skill against a chat model.")
    parser.add_argument("--skill", required=True, help="Path to the skill Markdown file under skills/.")
    parser.add_argument(
        "--var",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Variable to substitute in the prompt; repeat for each variable.",
    )
    parser.add_argument("--out", help="Path to write the returned Markdown (defaults to stdout).")
    parser.add_argument("--model", default=os.environ.get("AGENT_MODEL", "grok-4"))
    parser.add_argument(
        "--base-url",
        default=os.environ.get("AGENT_BASE_URL", "https://api.x.ai/v1"),
        help="OpenAI-compatible base URL (default: xAI API).",
    )
    parser.add_argument(
        "--api-key-env",
        default="XAI_API_KEY",
        help="Environment variable holding the API key (default: XAI_API_KEY).",
    )
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--max-tokens", type=int, default=1200)
    return parser.parse_args()


def parse_variables(raw_vars: list[str]) -> dict[str, str]:
    variables: dict[str, str] = {}
    for item in raw_vars:
        if "=" not in item:
            raise SystemExit(f"--var must be KEY=VALUE, got: {item!r}")
        key, value = item.split("=", 1)
        variables[key.strip()] = value
    return variables


def substitute(prompt: str, variables: dict[str, str]) -> tuple[str, list[str]]:
    """Replace `{key}` placeholders; return the prompt and unresolved keys."""
    unresolved: list[str] = []
    for key, value in variables.items():
        prompt = prompt.replace("{" + key + "}", value)
    # Report any placeholders that were not provided.
    for token in prompt.split("{")[1:]:
        name = token.split("}", 1)[0]
        if name and name not in variables:
            unresolved.append(name)
    return prompt, sorted(set(unresolved))


def call_model(
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    temperature: float,
    max_tokens: int,
) -> str:
    endpoint = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": "Produce today's output now, following the schema and rules in the system prompt.",
            },
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"API request failed ({exc.code}): {detail}")
    except urllib.error.URLError as exc:
        raise SystemExit(f"Could not reach {endpoint}: {exc.reason}")

    choices = body.get("choices") or []
    if not choices:
        raise SystemExit(f"API response contained no choices: {json.dumps(body)[:500]}")
    return choices[0]["message"]["content"].strip()


def main() -> None:
    args = parse_args()
    variables = parse_variables(args.var)

    skill_path = Path(args.skill)
    if not skill_path.exists():
        raise SystemExit(f"Skill file not found: {skill_path}")
    system_prompt, unresolved = substitute(skill_path.read_text(encoding="utf-8"), variables)
    if unresolved:
        print(f"Warning: unresolved placeholders left in prompt: {', '.join(unresolved)}", file=sys.stderr)

    api_key = os.environ.get(args.api_key_env, "")
    if not api_key:
        raise SystemExit(f"Missing API key: set environment variable {args.api_key_env}.")

    output = call_model(
        base_url=args.base_url,
        api_key=api_key,
        model=args.model,
        system_prompt=system_prompt,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
    )

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output + "\n", encoding="utf-8")
        print(f"Saved: {out_path}")
    else:
        print(output)


if __name__ == "__main__":
    main()
