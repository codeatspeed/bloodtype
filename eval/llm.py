"""Calls to language models, through the command line tools the user is logged in to.

Every reply is kept in corpora/llm_replies.json under a hash of the model and the prompt, so a
second run repeats the numbers without a call. `CALLS=fresh` ignores what is kept.

`CALL_BUDGET=150 CALL_LEDGER=file` caps the calls: every attempt, retries included, is a line in the
ledger, and once it has that many lines no script that shares it can make another.
"""
import concurrent.futures
import fcntl
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading

from common import ROOT

WRITER = "claude-sonnet-5-6"
# The first judge is the one whose verdict is reported first. It comes from another maker.
JUDGES = ["gpt-6.3-astra", "claude-opus-5-6"]
PLAIN = "You are a writing assistant. Reply with the requested text only: no title, no preamble, no notes."

STORE = ROOT / "corpora/llm_replies.json"  # not tracked: replies may quote the texts they judge
_lock = threading.Lock()
_replies = json.loads(STORE.read_text()) if STORE.exists() and os.environ.get("CALLS") != "fresh" else {}


def _claude(model, system, prompt, folder):
    # Nothing of the user's reaches the model: no settings, memory, skills, tools or servers.
    run = subprocess.run(["claude", "-p", "--model", model, "--system-prompt", system, "--tools", "", "--setting-sources", "",
                          "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--output-format", "json"],
                         input=prompt, capture_output=True, text=True, cwd=folder, timeout=240)
    reply = json.loads(run.stdout)
    if run.returncode or reply.get("is_error"):
        raise RuntimeError(str(reply)[:300])
    return reply["result"]


def _codex(model, system, prompt, folder):
    out = os.path.join(folder, "reply.txt")
    run = subprocess.run(["codex", "exec", "--model", model, "-c", "model_reasoning_effort=low", "--ignore-user-config", "--ignore-rules",
                          "--skip-git-repo-check", "--ephemeral", "-s", "read-only", "-o", out, "-"],
                         input=f"{system}\n\n{prompt}", capture_output=True, text=True, cwd=folder, timeout=240)
    if run.returncode:
        raise RuntimeError(run.stderr[-300:])
    return open(out, encoding="utf-8").read()


class OverBudget(Exception):
    pass


def spend(model):
    """Writes one call into the ledger, or refuses it. The lock holds between processes too."""
    budget, ledger = os.environ.get("CALL_BUDGET"), os.environ.get("CALL_LEDGER")
    if not budget:
        return
    with open(ledger, "a+", encoding="utf-8") as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        file.seek(0)
        if sum(1 for _ in file) >= int(budget):
            raise OverBudget(f"the budget of {budget} model calls is spent")
        file.write(f"{pathlib.Path(sys.argv[0]).name} {model}\n")


def call(prompt, model=WRITER, system=PLAIN):
    """One reply, not kept."""
    for attempt in range(3):
        spend(model)
        try:
            with tempfile.TemporaryDirectory() as folder:
                return (_claude if model.startswith("claude") else _codex)(model, system, prompt, folder).strip()
        except (RuntimeError, ValueError, OSError, subprocess.TimeoutExpired):
            if attempt == 2:
                raise


def ask(prompt, model=WRITER, system=PLAIN):
    key = hashlib.sha256(json.dumps([model, system, prompt]).encode()).hexdigest()[:24]
    if key in _replies:
        return _replies[key]["reply"]
    reply = call(prompt, model, system)
    with _lock:
        _replies[key] = {"model": model, "reply": reply}
        STORE.parent.mkdir(parents=True, exist_ok=True)
        STORE.write_text(json.dumps(_replies, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return reply


def each(function, items, workers=12):
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        return list(pool.map(function, items))
