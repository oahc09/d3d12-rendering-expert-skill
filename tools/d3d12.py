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
    rules=read("rules/hard-rules.json")
    if len(rules)!=len({r["id"] for r in rules}) or any(not r["id"].startswith("LOCAL-") or not r.get("source","").startswith("https://learn.microsoft.com/") for r in rules):errors.append("rule ID/source")
    messages=read("registry/message-ids.json")
    if len(messages)!=len({r["name"] for r in messages}) or any(not r["name"].startswith("D3D12_MESSAGE_ID_") or type(r.get("value"))!=int for r in messages):errors.append("official messages")
    return {"status":"INVALID" if errors else "VALID","errors":errors,"indexedDeclarations":len(rows)}
def main():
    p=argparse.ArgumentParser()
    commands=p.add_subparsers(dest="cmd",required=True)
    for cmd in ("route","api","feature","study"):
        commands.add_parser(cmd).add_argument("query")
    commands.add_parser("analyze-state").add_argument("trace",type=Path)
    v=commands.add_parser("verify-header")
    v.add_argument("header",type=Path)
    v.add_argument("--layers",type=Path)
    for cmd in ("advise","compare-perf","render-graph","lifetime","trace-barriers"):
        commands.add_parser(cmd).add_argument("input",type=Path)
    commands.add_parser("shader-key").add_argument("spec",type=Path)
    commands.add_parser("diagnose").add_argument("log",type=Path)
    for cmd in ("validate","doctor"):
        commands.add_parser(cmd)
    a=p.parse_args()
    if a.cmd=="validate": out=validate()
    elif a.cmd in ("advise","compare-perf","render-graph","lifetime","trace-barriers"):
        from advisor import advise
        from perf_review import review
        from resource_plan import compile_graph,retirement
        from state_models import replay
        try:
            data=json.loads(a.input.read_text(encoding="utf-8"))
            if not isinstance(data,dict):raise ValueError("expected object")
            out=advise(data,read("registry/feature-matrix.json")) if a.cmd=="advise" else {"compare-perf":review,"render-graph":compile_graph,"lifetime":retirement,"trace-barriers":replay}[a.cmd](data)
        except (ValueError,OSError) as e:out={"status":"INVALID","error":str(e)}
    elif a.cmd=="shader-key":
        from shader_key import key
        try:out=key(json.loads(a.spec.read_text(encoding="utf-8")),a.spec.parent)
        except (ValueError,OSError) as e:out={"status":"INVALID","error":str(e)}
    elif a.cmd=="study":
        row=next((x for x in read("registry/engine-studies.lock.json") if x["id"]==a.query.casefold()),None)
        out=dict(row,status="SOURCE_LOCATED",guide="references/27_engine_studies/README.md") if row else {"status":"UNKNOWN","study":a.query}
    elif a.cmd=="feature":
        row=next((x for x in read("registry/feature-matrix.json") if x["id"].casefold()==a.query.casefold()),None)
        out=dict(row,status="QUERY_REQUIRED",runtimeSupport="UNKNOWN",source=read("registry/sources.lock.json")["header"]["url"]+"#L"+str(row["line"])) if row else {"status":"UNKNOWN","feature":a.query}
    elif a.cmd=="diagnose":
        from collections import Counter
        names={r["name"]:r for r in read("registry/message-ids.json")}
        try:
            counts=Counter(re.findall(r"\bD3D12_MESSAGE_ID_[A-Z0-9_]+\b",a.log.read_text(encoding="utf-8",errors="replace")))
            hints = read("registry/spec-message-hints.json")
            messages = []
            # Counter preserves first appearance in the capture; do not sort by ID.
            for name, count in counts.items():
                row = {"name": name, "count": count, "indexed": name in names,
                       "value": names[name]["value"] if name in names else None}
                if name in hints["messages"]:
                    row["specHint"] = hints["messages"][name]
                messages.append(row)
            out={"status":"PARSED","messages":messages,"rootCause":"UNKNOWN","completeness":"UNVERIFIED"}
        except OSError as e:out={"status":"INVALID","error":str(e)}
    elif a.cmd=="analyze-state":
        from queue_trace import analyze
        try: out=analyze(json.loads(a.trace.read_text(encoding="utf-8")))
        except (ValueError,OSError) as e: out={"status":"INVALID","error":str(e)}
    elif a.cmd=="verify-header":
        import hashlib
        try:
            blob=a.header.read_bytes()
            h=hashlib.sha1(b"blob "+str(len(blob)).encode()+bytes([0])+blob).hexdigest()
            lines=blob.decode("utf-8-sig").splitlines()
            rows=read("registry/api-index.json")
            bad=[r["name"] for r in rows if not (0<r["line"]<=len(lines) and lines[r["line"]-1].strip()=="typedef interface {0} {0};".format(r["name"]))]
            ok=(not bad and h==read("registry/sources.lock.json")["header"]["blob"])
            for r in rows:
                if "base" in r and not re.search(re.escape(r["name"])+r"\s*:\s*public\s+"+re.escape(r["base"])+r"\b",lines[r["definitionLine"]-1]):bad.append(r["name"]+" base")
            for r in read("registry/feature-matrix.json"):
                if r["field"] not in lines[r["line"]-1]: bad.append(r["id"])
            for r in read("registry/shader-models.json"):
                if not re.search(r["name"]+r"\s*=\s*"+hex(r["value"])+r"\b",lines[r["line"]-1]):bad.append(r["name"])
            if a.layers:
                data=a.layers.read_bytes()
                b=hashlib.sha1(b"blob "+str(len(data)).encode()+bytes([0])+data).hexdigest()
                if b!=read("registry/sources.lock.json")["layers"]["blob"]:bad.append("layers blob")
                ll=data.decode("utf-8-sig").splitlines()
                for r in read("registry/message-ids.json"):
                    if r["line"]>len(ll) or not re.search(r["name"]+r"\s*=\s*"+str(r["value"])+r"\b",ll[r["line"]-1]):bad.append(r["name"])
            out={"status":"VALID" if ok and not bad else "INVALID","mismatched":bad,"blob":h,"declarations":len(rows),"layersVerified":bool(a.layers and ok and not bad)}
        except (OSError,IndexError,UnicodeError) as e: out={"status":"INVALID","error":str(e)}
    elif a.cmd=="route": out=route(a.query)
    elif a.cmd=="api": out=api(a.query)
    else: out={"platform":platform.system(),"python":platform.python_version(),"hardware":"NOT_RUN","warp":"NOT_RUN","native":"NOT_RUN" if platform.system()=="Windows" else "BLOCKED_WINDOWS_REQUIRED"}
    print(json.dumps(out,ensure_ascii=False))
    return int(out.get("status")=="INVALID")
if __name__ == "__main__":
    sys.exit(main())
