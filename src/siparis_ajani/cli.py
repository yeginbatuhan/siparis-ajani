from __future__ import annotations

import argparse
import json
import sys


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="siparis-ajani")
    commands = parser.add_subparsers(dest="command", required=True)
    ask = commands.add_parser("ask", help="run the agent on one customer message")
    ask.add_argument("message")
    ask.add_argument("--plain", action="store_true", help="run without the outcome verifier")
    commands.add_parser("eval", help="run the 30-case benchmark, plain vs guarded")
    commands.add_parser("report", help="write README table, docs page and result card")
    commands.add_parser("graph", help="print the guarded graph as mermaid")
    args = parser.parse_args()
    if args.command == "ask":
        from .graph import run
        print(json.dumps(run(args.message, guarded=not args.plain), ensure_ascii=False, indent=1))
    elif args.command == "eval":
        from .evaluate import evaluate
        report = evaluate()
        print(json.dumps({key: report[key] for key in ("model", "cases", "plain", "guarded", "by_category")},
                         ensure_ascii=False, indent=1))
    elif args.command == "report":
        from .report import write_all
        write_all()
    elif args.command == "graph":
        from .graph import build_graph
        print(build_graph(True).get_graph().draw_mermaid())


if __name__ == "__main__":
    main()
