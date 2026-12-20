"""Terminal chat client for a locally running API (APP_ENV=local only).

    python -m app.devtools.chat --email alice@example.com [--url http://localhost:8000]

Plain text is sent as a customer message. When the assistant proposes an action
you are asked to confirm: /yes confirms the last proposal, /no drops it.
/model lists the available models, /model <name> switches the running assistant
(qwen, qwen-fast, haiku, sonnet). /quit prints latency statistics per model and exits. Nothing is stored
and no secrets are printed.
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
import uuid

import httpx


def _stats(samples: list[float]) -> str:
    if not samples:
        return "no messages sent"
    ordered = sorted(samples)
    p90 = ordered[min(len(ordered) - 1, int(0.9 * len(ordered)))]
    return (f"{len(samples)} requests  min {ordered[0]:.1f}s  "
            f"avg {statistics.fmean(samples):.1f}s  p90 {p90:.1f}s  max {ordered[-1]:.1f}s")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Terminal chat for the support assistant.")
    parser.add_argument("--email", default="alice@example.com")
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args(argv)

    client = httpx.Client(base_url=args.url, timeout=args.timeout)
    try:
        response = client.post("/v1/dev/token", json={"email": args.email})
    except httpx.HTTPError as exc:
        print(f"Cannot reach {args.url}: {type(exc).__name__}", file=sys.stderr)
        return 1
    if response.status_code != 200:
        print(f"Token request failed (HTTP {response.status_code}). Is APP_ENV=local and AUTH_SECRET set?",
              file=sys.stderr)
        return 1
    identity = response.json()
    headers = {"Authorization": f"Bearer {identity['token']}"}
    conversation = f"term-{uuid.uuid4().hex[:12]}"
    counter, pending = 0, None
    samples: dict[str, list[float]] = {}
    current = {"label": "default"}

    def refresh_model(show_list: bool = False) -> None:
        try:
            data = client.get("/v1/dev/model").json()
        except (httpx.HTTPError, ValueError):
            return
        current["label"] = data.get("active_preset") or data.get("model") or "default"
        print(f"  model: {data.get('provider')} / {data.get('model')}")
        if show_list:
            for item in data.get("presets", []):
                mark = "" if item["available"] else "  (needs ANTHROPIC_API_KEY on the server)"
                print(f"   {item['name']:<10} {item['description']}{mark}")

    print(f"Signed in as {identity.get('name')} ({args.email}). /yes /no /model /quit")
    refresh_model()

    def send(text: str, token: str | None = None) -> None:
        nonlocal counter, pending
        counter += 1
        body = {"conversation_id": conversation, "message_id": f"m{counter}", "text": text}
        if token:
            body["confirmation_token"] = token
        started = time.monotonic()
        try:
            reply = client.post("/v1/support/messages", headers=headers, json=body)
        except httpx.HTTPError as exc:
            print(f"  [request failed: {type(exc).__name__}]")
            return
        elapsed = time.monotonic() - started
        samples.setdefault(current["label"], []).append(elapsed)
        if reply.status_code != 200:
            print(f"  [HTTP {reply.status_code}] {reply.text[:200]}  ({elapsed:.1f}s)")
            return
        data = reply.json()
        print(f"\nAssistant: {data['text']}")
        for citation in data.get("citations") or []:
            print(f"  source: {citation.get('title') or citation.get('source_path')}")
        pending = data.get("pending_confirmation")
        if pending:
            print(f"  >> Proposed: {pending['tool']} order #{pending['order_id']} amount {pending['amount']}. "
                  "Type /yes to confirm or /no.")
        flags = [f"{elapsed:.1f}s"]
        if data.get("reason_code"):
            flags.append(data["reason_code"])
        if data.get("needs_human"):
            flags.append("needs human")
        print(f"  ({', '.join(flags)})\n")

    while True:
        try:
            line = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            line = "/quit"
        if not line:
            continue
        if line == "/quit":
            for label, values in samples.items():
                print(f"{label:<10} {_stats(values)}")
            if not samples:
                print("no messages sent")
            return 0
        if line == "/model" or line.startswith("/model "):
            wanted = line[len("/model"):].strip()
            if not wanted:
                refresh_model(show_list=True)
                continue
            switched = client.post("/v1/dev/model", json={"preset": wanted})
            if switched.status_code == 200:
                pending = None
                refresh_model()
            else:
                print(f"  could not switch: {switched.json().get('detail', switched.status_code)}")
            continue
        if line == "/yes":
            if pending is None:
                print("  nothing to confirm")
                continue
            token, pending = pending["token"], None
            send("confirm", token)
        elif line == "/no":
            pending = None
            print("  dropped (nothing was done)")
        else:
            pending = None
            send(line)


if __name__ == "__main__":
    sys.exit(main())
