"""python -m cmbench generate | run | handoff | table | scan (contracts/cli.md). Exit codes: 0 done, 1 a finding or a failed
run, 2 bad arguments."""
import argparse
import os
import sys

from cmbench import SIZES, generate, handoff, run, scan, table
from cmbench.chat import sha256


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def _parser() -> argparse.ArgumentParser:
    p = _Parser(prog="python -m cmbench", description="Chat Memory Bench")
    sub = p.add_subparsers(dest="command", required=True)
    g = sub.add_parser("generate", help="write the chats and the questions")
    g.add_argument("--sizes", default=",".join(SIZES))
    r = sub.add_parser("run", help="run one memory system on one chat")
    r.add_argument("--adapter", required=True, help="a name in adapters/ or the path of an adapter file")
    r.add_argument("--size", required=True)
    r.add_argument("--opt", action="append", default=[], metavar="KEY=VALUE")
    h = sub.add_parser("handoff", help="Ollama Chat 41: does the chat survive Continue in a new chat?")
    h.add_argument("--size", default="small")
    h.add_argument("--opt", action="append", default=[], metavar="KEY=VALUE",
                   help="app=<checkout> model=<name> [answers=no] [whole=yes]")
    sub.add_parser("table", help="write RESULTS.md from the result files")
    s = sub.add_parser("scan", help="privacy scan of the repository or a path")
    s.add_argument("path", nargs="?")
    s.add_argument("--words", help="file of private words (default: CMBENCH_PRIVATE_WORDS)")
    for command in (g, r, h, sub.choices["table"], s):
        command.add_argument("--root", default=run.ROOT, help=argparse.SUPPRESS)
    return p


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        args = _parser().parse_args(argv)
        if args.command == "generate":
            sizes = [s for s in args.sizes.split(",") if s]
            if not sizes or any(s not in SIZES for s in sizes):
                raise ValueError(f"sizes are {', '.join(SIZES)}")
            for path in generate.write(sizes, os.path.join(args.root, "data")):
                if not path.endswith("questions.json"):
                    chat = generate.make(os.path.basename(path)[:-5])
                    print(f"{path}: {len(chat['messages'])} messages, sha256 {sha256(chat)}")
            return 0
        if args.command == "run":
            if args.size not in SIZES:
                raise ValueError(f"sizes are {', '.join(SIZES)}")
            if any("=" not in o for o in args.opt):
                raise ValueError("options are KEY=VALUE")
            try:
                adapter = run.load_adapter(args.adapter)
            except (ImportError, OSError, FileNotFoundError) as e:
                raise ValueError(f"no adapter {args.adapter}: {e}") from e
            options = dict(o.split("=", 1) for o in args.opt)
            try:
                path = run.run(adapter, args.size, options, args.root)
            except run.RunError as e:
                print(f"failed: {e}", file=sys.stderr)
                return 1
            import json
            with open(path, encoding="utf-8") as f:
                print(run.summary_line(json.load(f)))
            print(path)
            return 0
        if args.command == "handoff":
            if args.size not in SIZES:
                raise ValueError(f"sizes are {', '.join(SIZES)}")
            if any("=" not in o for o in args.opt):
                raise ValueError("options are KEY=VALUE")
            try:
                path = handoff.run(args.size, dict(o.split("=", 1) for o in args.opt), args.root)
            except (RuntimeError, OSError) as e:
                print(f"failed: {e}", file=sys.stderr)
                return 1
            import json
            with open(path, encoding="utf-8") as f:
                print(handoff.summary_line(json.load(f)))
            print(path)
            return 0
        if args.command == "table":
            path, left_out = table.write(args.root)
            print(path + (f" (left out: {', '.join(left_out)})" if left_out else ""))
            return 0
        found = scan.scan(args.path or args.root, args.words)
        for f in found:
            print(f"{f['file']}:{f['line']}: {f['what']}: {f['text']}")
        print(f"{len(found)} finding(s)")
        return 1 if found else 0
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
