"""Command line: python -m comonitor simulate|generate|demo|checkdocs."""

import argparse
import json
import os
import sys

from . import doccheck, expected, traces

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def line(e):
    return "%6d s  %s  %s  %s" % (e["t_s"], e["id"], e["kind"], e["detail"])


def text_report(name, events):
    alarms = [e for e in events if e["kind"] == "alarm"]
    head = "%s: ALARM %s at %d s" % (name, alarms[0]["id"], alarms[0]["t_s"]) if alarms else "%s: no ALARM" % name
    return [head] + [line(e) for e in events]


def cmd_simulate(args):
    results = []
    try:
        for path in args.csv:
            events, max_ppm = traces.run(traces.read_csv(path))
            results.append((path, events, max_ppm))
    except traces.TraceError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    if args.format == "json":
        doc = {"files": [{"file": p, "events": ev, "max_ppm": mx} for p, ev, mx in results]}
        out = json.dumps(doc, indent=2)
    else:
        out = "\n".join("\n".join(text_report(p, ev)) for p, ev, _ in results)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(out + "\n")
    else:
        print(out)
    return 1 if any(e["kind"] == "alarm" for _, ev, _ in results for e in ev) else 0


def cmd_generate(args):
    for p in traces.generate(args.dir, args.seed):
        print(p)
    return 0


def print_docs(root):
    res = doccheck.check(root)
    failed = [r for r in res if not r[1]]
    for cid, ok, msg in failed:
        print("%s FAIL %s" % (cid, msg))
    if failed:
        print("docs: %d of %d checks failed" % (len(failed), len(res)))
    else:
        print("docs: %d checks passed" % len(res))
    return 0 if not failed else 1


def cmd_demo(args):
    out_dir = "demo-out"
    ok = 0
    paths = traces.generate(out_dir)
    for path in paths:
        name = os.path.basename(path)
        events, _ = traces.run(traces.read_csv(path))
        bad = expected.check(name, events)
        status = "OK" if not bad else "MISMATCH: " + "; ".join(bad)
        ok += not bad
        print("%s  %s  %s" % (name, expected.headline(name, events), status))
    print("%d trace(s): %d OK, %d mismatch" % (len(paths), ok, len(paths) - ok))
    docs_rc = print_docs(ROOT)
    return 0 if ok == len(paths) and docs_rc == 0 else 1


def cmd_checkdocs(args):
    return print_docs(args.dir or ROOT)


def main(argv=None):
    p = argparse.ArgumentParser(prog="comonitor", description="CO monitor reference design (not a listed CO alarm).")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("simulate", help="run the rules over trace CSV files")
    s.add_argument("csv", nargs="+")
    s.add_argument("--format", choices=("text", "json"), default="text")
    s.add_argument("-o", dest="output", metavar="OUT")
    s.set_defaults(fn=cmd_simulate)
    g = sub.add_parser("generate", help="write the synthetic traces")
    g.add_argument("dir")
    g.add_argument("--seed", type=int, default=11)
    g.set_defaults(fn=cmd_generate)
    d = sub.add_parser("demo", help="generate, simulate, and compare with expected.py")
    d.set_defaults(fn=cmd_demo)
    c = sub.add_parser("checkdocs", help="run DOC001 to DOC005")
    c.add_argument("dir", nargs="?")
    c.set_defaults(fn=cmd_checkdocs)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
