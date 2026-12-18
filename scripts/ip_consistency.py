#!/usr/bin/env python3
"""Machine-check cross-shot IP consistency: manifest shots vs ip-lock.json."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import ip_consistency_errors, read_json, validate_schema


def main() -> int:
    ap = argparse.ArgumentParser(description="av-studio IP consistency check")
    ap.add_argument("--dir", default=".", help="project dir containing manifest.json + ip-lock.json")
    ap.add_argument("--strict-anchor", action="store_true",
                    help="require each shot prompt to literally contain the asset anchor phrase")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    root = Path(args.dir).resolve()
    m = read_json(root / "manifest.json")
    ip = read_json(root / "ip-lock.json")
    if m is None or ip is None:
        print(f"error: missing manifest.json or ip-lock.json in {root}", file=sys.stderr)
        return 2

    errs: list[str] = []
    for label, doc, kind in (("manifest", m, "manifest"), ("ip-lock", ip, "ip-lock")):
        errs += [f"{label}: {e}" for e in validate_schema(doc, kind)]
    errs += ip_consistency_errors(m, ip, strict_anchor=args.strict_anchor)

    refs_used = sorted({r for s in m.get("shots", []) for r in s.get("ip_refs", [])})
    unused = sorted(set(ip.get("assets", {})) - set(refs_used))
    warn = [f"asset '{a}' in ip-lock but unused by any shot" for a in unused]

    if args.json:
        print(json.dumps({"ok": not errs, "errors": errs, "warnings": warn,
                          "ref_used": refs_used}, ensure_ascii=False, indent=2))
    else:
        print("=== IP 一致性检查 ===")
        print(f"项目: {m.get('id')}  镜头: {len(m.get('shots', []))}  资产: {len(ip.get('assets', {}))}")
        if errs:
            print("结果: 不通过")
            for e in errs:
                print(f"  ERROR {e}")
        else:
            print("结果: 通过")
        for w in warn:
            print(f"  WARN  {w}")
        print(f"被引用资产: {', '.join(refs_used) or '(无)'}")
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())
