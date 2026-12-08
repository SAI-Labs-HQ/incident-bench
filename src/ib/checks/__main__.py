"""LLM checks command line.

    .venv/bin/python -m ib.checks list
    .venv/bin/python -m ib.checks eval <name> [--model M] [--record] [--baseline]   # accuracy on labelled examples (not in this kit)
    .venv/bin/python -m ib.checks history <name> [-n 20] [--errors]                 # state/llm_calls/<name>.jsonl
    .venv/bin/python -m ib.checks show <name>                                       # declaration + prompt

--record writes the answers to tests/checks/recorded/<name>.jsonl (offline unit tests replay them).
--baseline also scores the older pattern-matching implementation (tests/checks/baselines.py) on the same examples.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import sys

from . import core, evaluate, registry


def _baseline(name: str):
    spec = importlib.util.spec_from_file_location("ib_check_baselines", evaluate.TESTS / "baselines.py")
    if not spec or not spec.loader:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, "BASELINES", {}).get(name)


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m ib.checks")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    s = sub.add_parser("eval")
    s.add_argument("names", nargs="+")
    s.add_argument("--model")
    s.add_argument("--record", action="store_true")
    s.add_argument("--baseline", action="store_true")
    s.add_argument("--json")
    s = sub.add_parser("history")
    s.add_argument("name")
    s.add_argument("-n", type=int, default=20)
    s.add_argument("--errors", action="store_true")
    s = sub.add_parser("show")
    s.add_argument("name")
    a = ap.parse_args()
    if a.cmd == "list":
        for c in registry.CHECKS:
            n = len(evaluate.examples(c.name))
            print(f"{c.name:22} {c.version:4} {c.kind:6} role={c.role:12} examples={n:3}  {c.description[:90]}")
    elif a.cmd == "show":
        c = registry.get(a.name)
        print(json.dumps({k: str(v) for k, v in c.__dict__.items() if k != "validate"}, indent=1))
        print("---- prompts/" + c.prompt_file + ".md\n" + c.template())
    elif a.cmd == "history":
        p = core.store_dir() / f"{a.name}.jsonl"
        rows = [json.loads(l) for l in open(p) if l.strip()] if p.exists() else []
        if a.errors:
            rows = [r for r in rows if not r.get("ok")]
        for r in rows[-a.n:]:
            print(f"{r['at']} {r['model']} {'ok ' if r.get('ok') else 'ERR'} ${r.get('cost_usd', 0):.4f} "
                  f"{r.get('input_preview', '')[:80]!r} -> {(r.get('reason') or r.get('error') or '')[:120]}")
        print(f"{len(rows)} call(s), ${sum(r.get('cost_usd', 0) for r in rows):.4f}")
    else:
        evaluate.setup()
        allres = []
        for name in a.names:
            res = asyncio.run(evaluate.evaluate(name, model=a.model, record=a.record,
                                                baseline=_baseline(name) if a.baseline else None))
            allres.append(res)
            base = f"  baseline (pattern matching) {res['baseline_accuracy']}" if "baseline_accuracy" in res else ""
            print(f"{name}: {res['correct']}/{res['n']} = {res['accuracy']} ({res['model']}, ${res['cost_usd']}){base}")
            for m in res["misses"]:
                print(f"  MISS {m['id']}: {'; '.join(m['miss'])[:200]} | {str(m['reason'])[:160]}")
        if a.json:
            open(a.json, "w").write(json.dumps(allres, indent=1, ensure_ascii=False))
        sys.exit(0)


if __name__ == "__main__":
    main()
