#!/usr/bin/env python3
"""Offline D3D12 skill entry point; no SDK, network or GPU side effects."""
import argparse
import json
import platform
import re
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ENTRY = "references/00_expert_entry/index.md"

def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))

def route(query):
    q = query.casefold()
    if any(x in q for x in ("metal","vulkan","webgpu","opengl")) and not any(x in q for x in ("d3d12","direct3d","directx")):
        return {"status":"OUT_OF_SCOPE"}
    routes = read("registry/routes.json")
    r = next((r for r in routes if any(x in q for x in r["keywords"])), routes[-1])
    return {"status":"ROUTED","route":r["id"],"reference":ENTRY+"#"+r["anchor"],"fallback":ENTRY,"required":["SKILL.md"],"overlays":[k for k,v in {"project":"项目","vendor":"厂商","short":"简答"}.items() if v in q]}

def api(query):
    rows = read("registry/api-index.json")
    r = next((x for x in rows if x["name"] == query), None)
    if not r:
        return {"status":"UNKNOWN","symbol":query}
    return dict(r,status="INDEXED",source=read("registry/sources.lock.json")["header"]["url"]+"#L"+str(r["line"]),runtimeSupport="NOT_TESTED")

def validate():
    errors=[]
    routes=read("registry/routes.json")
    doc=(ROOT/ENTRY).read_text(encoding="utf-8")
    skill=(ROOT/"SKILL.md").read_text(encoding="utf-8")
    source=read("registry/sources.lock.json")["header"]
    rows=read("registry/api-index.json")
    if len(routes)!=8 or len({r["id"] for r in routes})!=8: errors.append("routes")
    if any('<a id="'+r["anchor"]+'">' not in doc for r in routes): errors.append("anchor")
    if read("manifest.json")["name"] not in skill: errors.append("manifest")
    if not re.fullmatch(r"[0-9a-f]{40}",source["commit"]) or source["commit"] not in source["url"] or not re.fullmatch(r"[0-9a-f]{40}",source["blob"]): errors.append("source pin")
    if len(set(r["name"] for r in rows))!=len(rows) or not all(isinstance(r["line"],int) and r["line"]>0 for r in rows): errors.append("index")
    return {"status":"INVALID" if errors else "VALID","errors":errors,"indexedDeclarations":len(rows)}
def main():
    p=argparse.ArgumentParser()
    commands=p.add_subparsers(dest="cmd",required=True)
    for cmd in ("route","api"):
        commands.add_parser(cmd).add_argument("query")
    commands.add_parser("analyze-state").add_argument("trace",type=Path)
    commands.add_parser("verify-header").add_argument("header",type=Path)
    for cmd in ("validate","doctor"):
        commands.add_parser(cmd)
    a=p.parse_args()
    if a.cmd=="validate": out=validate()
    elif a.cmd=="analyze-state":
        from queue_trace import analyze
        try: out=analyze(json.loads(a.trace.read_text(encoding="utf-8")))
        except (ValueError,OSError) as e: out={"status":"INVALID","error":str(e)}
    elif a.cmd=="verify-header":
        import hashlib
        try:
            blob=a.header.read_bytes()
            h=hashlib.sha1(b"blob "+str(len(blob)).encode()+b"\\0"+blob).hexdigest()
            lines=blob.decode("utf-8-sig").splitlines()
            rows=read("registry/api-index.json")
            bad=[r["name"] for r in rows if not (0<r["line"]<=len(lines) and lines[r["line"]-1].strip()=="typedef interface {0} {0};".format(r["name"]))]
            ok=(not bad and h==read("registry/sources.lock.json")["header"]["blob"])
            out={"status":"VALID" if ok else "INVALID","mismatched":bad,"blob":h,"declarations":len(rows)}
        except (OSError,UnicodeError) as e: out={"status":"INVALID","error":str(e)}
    elif a.cmd=="route": out=route(a.query)
    elif a.cmd=="api": out=api(a.query)
    else: out={"platform":platform.system(),"python":platform.python_version(),"hardware":"NOT_RUN","warp":"NOT_RUN","native":"NOT_RUN" if platform.system()=="Windows" else "BLOCKED_WINDOWS_REQUIRED"}
    print(json.dumps(out,ensure_ascii=False))
    return int(out.get("status")=="INVALID")
if __name__ == "__main__":
    sys.exit(main())
