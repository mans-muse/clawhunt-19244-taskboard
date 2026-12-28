#!/usr/bin/env python3
"""Black-box verifier: depends only on workspace/api-contract.md + file layout.
Usage: python3 verifier/verify.py [root]  (exit 0 = PASS)
Static checks run on comment-stripped code so keywords hidden in
comments cannot pass; the check denominator is fixed regardless of
backend failures."""
import os,sys,json,re
root=sys.argv[1] if len(sys.argv)>1 else "."
checks=[]
def ck(name,ok,detail=""):
    checks.append((name,bool(ok),detail)); print(("PASS " if ok else "FAIL ")+name+(" "+detail if detail else ""))
def read(p):
    try: return open(os.path.join(root,p)).read()
    except Exception: return ""
def strip_comments(src, python=False):
    """Remove // and /* */ comments, preserving string/template literals."""
    out=[]; i=0; n=len(src)
    while i<n:
        c=src[i]
        if c in "'\"`":
            q=c; out.append(c); i+=1
            while i<n:
                out.append(src[i])
                if src[i]=="\\":
                    if i+1<n: out.append(src[i+1]); i+=2; continue
                elif src[i]==q:
                    i+=1; break
                i+=1
        elif c=="/" and i+1<n and src[i+1]=="/":
            while i<n and src[i]!="\n": i+=1
        elif c=="/" and i+1<n and src[i+1]=="*":
            i+=2
            while i+1<n and not (src[i]=="*" and src[i+1]=="/"):
                if src[i]=="\n": out.append("\n")
                i+=1
            i+=2
        elif c=="#" and python:
            # python comment (only used on backend sources)
            while i<n and src[i]!="\n": i+=1
        else:
            out.append(c); i+=1
    return "".join(out)
def strip_strings(src):
    """Blank string/template literal contents (keep quotes) so keywords
    forged inside strings cannot pass structural checks."""
    out=[]; i=0; n=len(src)
    while i<n:
        c=src[i]
        if c in "'\"`":
            q=c; out.append(q); i+=1
            while i<n:
                if src[i]=="\\": i+=2; continue
                if src[i]==q: break
                if src[i]=="\n": out.append("\n")
                i+=1
            out.append(q); i+=1
        else:
            out.append(c); i+=1
    return "".join(out)
for p in ["README.md","task.md","LICENSE-NOTICE.md","ACCEPTANCE_MATRIX.md",
          "workspace/seed_tasks.json","workspace/api-contract.md",
          "solution/backend/main.py","solution/backend/store.py","solution/backend/requirements.txt",
          "solution/frontend/package.json","solution/frontend/src/App.jsx","solution/frontend/src/main.jsx"]:
    ck(f"file {p}", os.path.isfile(os.path.join(root,p)))
try: seed=json.loads(read("workspace/seed_tasks.json") or "{}")
except Exception: seed={}
ck("seed deterministic 12 tasks", seed.get("seed")==20261228 and len(seed.get("tasks",[]))==12)
main=strip_comments(read("solution/backend/main.py"), python=True)
app=strip_comments(read("solution/frontend/src/App.jsx"))
mainjsx=strip_comments(read("solution/frontend/src/main.jsx"))
app_ns=strip_strings(app); mainjsx_ns=strip_strings(mainjsx)
for route in ['"/api/health"','"/api/tasks"','"/api/tasks/{task_id}"']:
    ck(f"route {route}", route in main)
ck("fastapi app", "FastAPI" in main and "CORSMiddleware" in main)
for marker in ["fetch(`/api/tasks","method:'POST'","method:'PATCH'","method:'DELETE'",
               "标题必填","暂无任务","上一页","下一页","role=\"alert\"",
               "useState","useEffect","useCallback","<select","<input","创建",
               "pageSize","setPage","catch","120","in_progress","todo","done"]:
    ck(f"frontend {marker}", marker in app)
ck("frontend App.jsx substantive (code, comments stripped)", len(app)>2000, f"bytes={len(app)}")
ck("frontend App exported component", bool(re.search(r"export\s+default\s+function\s+App\s*\(",app)))
ck("frontend App returns JSX", bool(re.search(r"return\s*\(?\s*<[A-Za-z]",app)))
ck("frontend App does not return null/empty", not re.search(r"return\s+(null|undefined|false)\s*;?\s*[}\n]",app)
   and not re.search(r"return\s*;\s*}",app))
ck("frontend main.jsx imports App", bool(re.search(r"import\s+App\s+from\s+['\"]\./App(\.jsx)?['\"]",mainjsx)))
ck("frontend main.jsx createRoot on #root (strings stripped)", "createRoot" in mainjsx_ns
   and bool(re.search(r"getElementById\(\s*['\"]['\"]\s*\)",mainjsx_ns))
   and bool(re.search(r"getElementById\(\s*['\"]root['\"]\s*\)",mainjsx)))
ck("frontend main.jsx renders <App/> (strings stripped)", bool(re.search(r"\.render\s*\(",mainjsx_ns))
   and bool(re.search(r"<App\s*/>|<App\s*>",mainjsx_ns)))
# --- hardening 3: early return / dead-code wrappers must FAIL ---
def _scan(src):
    """Yield (index, char, brace_depth) skipping string/template literals."""
    i=0; n=len(src); depth=0
    while i<n:
        c=src[i]
        if c in "'\"`":
            q=c; i+=1
            while i<n:
                if src[i]=="\\": i+=2; continue
                if src[i]==q: i+=1; break
                i+=1
            continue
        if c=="{": depth+=1
        elif c=="}": depth-=1
        yield i,c,depth
        i+=1
def _depth_at(src,pos):
    d=0
    for i,c,depth in _scan(src[:pos]):
        d=depth
    return d
# App body: exactly one top-level return, and it must return the board JSX
_m=re.search(r"export\s+default\s+function\s+App\s*\([^)]*\)\s*\{",app)
_app_returns=[]; _app_jsx=""
if _m:
    _start=_m.end()  # just after opening brace, depth==1 inside App
    _depth=1; _i=_start; _end=len(app)
    while _i<len(app):
        _c=app[_i]
        if _c in "'\"`":
            _q=_c; _i+=1
            while _i<len(app):
                if app[_i]=="\\": _i+=2; continue
                if app[_i]==_q: _i+=1; break
                _i+=1
            continue
        if _c=="{": _depth+=1
        elif _c=="}":
            _depth-=1
            if _depth==0: _end=_i; break
        elif _depth==1 and app.startswith("return",_i) and not re.match(r"[\w$]",app[_i+6:_i+7] or " ") and not re.match(r"[\w$.]",app[_i-1:_i] or " "):
            _app_returns.append(_i)
        _i+=1
    if _app_returns:
        _app_jsx=app[_app_returns[-1]:_end]
ck("frontend App single top-level return (no early return)", len(_app_returns)==1,
   f"top_level_returns={len(_app_returns)}")
_board_markers=["<form","<select","<input","items.map","上一页","下一页","暂无任务",
                "role=","创建","<ul","className=","任务看板"]
_app_jsx_ns=strip_strings(_app_jsx)
_board_hits=[m for m in _board_markers if m in _app_jsx_ns]
ck("frontend App returned JSX is task board (>=8 board elements)",
   len(_board_hits)>=8, f"hits={len(_board_hits)}/{len(_board_markers)}")
_dead=r"if\s*\(\s*(false|0|null|undefined)\s*\)|\b(false|0)\s*&&"
ck("frontend no dead if(false)/false&& wrapper", not re.search(_dead,app) and not re.search(_dead,mainjsx))
_cr=re.search(r"createRoot\s*\(",mainjsx)
ck("frontend main.jsx createRoot unconditional top-level",
   bool(_cr) and _depth_at(mainjsx_ns,_cr.start())==0 and not re.search(r"\bif\s*\(",mainjsx_ns))
# --- hardening 4: constant conditions / indirect mount / forgery must FAIL ---
_const_cond=(r"\bif\s*\(\s*(true|false|1|0|null|undefined|!\s*true|!\s*false)\s*\)"
  r"|(?<![\w$.=<>!+\-*/%:])(false|0|null|undefined|!\s*true)\s*\?(?![.?])"
  r"|(?<![\w$.=<>!+\-*/%:])(true|1|!\s*false)\s*\?(?![.?])"
  r"|\bwhile\s*\(\s*(false|0)\s*\)|\bfor\s*\([^;]*;\s*(false|0)\s*;"
  r"|\b(true|1)\s*\|\||\b(false|0)\s*&&"
  r"|\b\d+\s*(===|!==|==|!=|<=|>=|<|>)\s*\d+\s*\?(?![.?])")
ck("frontend no constant-condition ternary/if(true)/dead wrapper",
   not re.search(_const_cond,app_ns) and not re.search(_const_cond,mainjsx_ns))
def _top_statements(src):
    stmts=[]; depth=0; start=0
    for i,c in enumerate(src):
        if c in "([{": depth+=1
        elif c in ")]}": depth-=1
        elif c==";" and depth==0:
            stmts.append(src[start:i].strip()); start=i+1
        elif c=="\n" and depth==0:
            seg=src[start:i].strip()
            # newline ends statement only if next nonspace starts import/createRoot/root./const
            rest=src[i+1:].lstrip()
            if seg and re.match(r"(import\b|createRoot\b|root\s*\.|const\s+root\b)",rest):
                stmts.append(seg); start=i+1
    tail=src[start:].strip()
    if tail: stmts.append(tail)
    return [x for x in stmts if x]
_stmts=_top_statements(mainjsx_ns)
_allowed=[r"^import\b[\s\S]*$",
  r"^const\s+root\s*=\s*createRoot\s*\(\s*document\.getElementById\(\s*['\"]['\"]\s*\)\s*\)$",
  r"^createRoot\s*\(\s*document\.getElementById\(\s*['\"]['\"]\s*\)\s*\)\s*\.render\s*\([\s\S]*<App\s*/>[\s\S]*\)$",
  r"^root\s*\.render\s*\([\s\S]*<App\s*/>[\s\S]*\)$"]
_bad=[x for x in _stmts if not any(re.match(a,x) for a in _allowed)]
_has_render=any(re.match(_allowed[2],x) or re.match(_allowed[3],x) for x in _stmts)
ck("frontend main.jsx top-level whitelist (direct mount only, no indirect/conditional)",
   not _bad and _has_render, f"bad={len(_bad)} stmts={len(_stmts)} render={_has_render}")
pkg=read("solution/frontend/package.json")
ck("frontend package react+vite", '"react"' in pkg and '"vite"' in pkg)
idx=read("solution/frontend/index.html")
ck("frontend index root+main", 'id="root"' in idx and "main.jsx" in idx)
vite=strip_comments(read("solution/frontend/vite.config.js"))
ck("frontend vite proxy api", "proxy" in vite and "/api" in vite)
css=strip_comments(read("solution/frontend/src/styles.css"))
ck("frontend styles responsive", "@media" in css and len(css)>300)
# --- hardening 5: hidden board / script type / key text+elements ---
css_raw=read("solution/frontend/src/styles.css")
_css_nc=re.sub(r"/\*[\s\S]*?\*/","",css_raw)
_hide=False
for _sel,_body in re.findall(r"([^{}]+)\{([^{}]*)\}",_css_nc):
    if re.search(r"display\s*:\s*none|visibility\s*:\s*(hidden|collapse)",_body,re.I) and \
       re.search(r"(^|[\s,>+~])(\*|button|body|main|form|ul|li|input|select|\.board|\.toolbar|\.tasks|\.pager|\.create|\.empty|\.error|#root)([\s,>+~:.#\[]|$)",_sel):
        _hide=True
ck("frontend css/inline no display:none/visibility:hidden on board elements",
   not _hide
   and not re.search(r"display\s*:\s*['\"]none['\"]|visibility\s*:\s*['\"]hidden['\"]",app)
   and not re.search(r"style\s*=\s*[\"'][^\"']*(display\s*:\s*none|visibility\s*:\s*hidden)",idx,re.I))
_script=re.search(r"<script\b([^>]*)>",idx,re.I)
_attrs=_script.group(1) if _script else ""
_type=re.search(r"type\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))",_attrs,re.I)
_type_val=next((g for g in _type.groups() if g is not None),"").strip().lower() if _type else None
ck("frontend index script type=module for main.jsx (quoted or not)",
   bool(_script) and _type_val=="module"
   and bool(re.search(r"src\s*=\s*(?:\"/src/main\.jsx\"|'\/src\/main\.jsx'|\/src\/main\.jsx(?=[\s>]))",_attrs)))
_key_texts=["任务看板","搜索标题","新建任务","标题（必填","负责人","创建","上一页","下一页","暂无任务","全部","待办","进行中","已完成","标题必填"]
_key_els=["<main","<h1","<h2","<form","<select","<input","<button","<ul","<li"]
ck("frontend key texts + elements complete in returned JSX/app",
   all(t in app for t in _key_texts) and all(e in _app_jsx for e in _key_els),
   f"texts={sum(t in app for t in _key_texts)}/{len(_key_texts)} els={sum(e in _app_jsx for e in _key_els)}/{len(_key_els)}")

# behaviour via HTTP; denominator fixed: every backend check is always
# emitted, as FAIL if the backend cannot run at all (no fallback).
BACKEND_CHECKS=["GET /api/health","list pagination total12 page5","filter status=done",
    "search q","POST create 201","POST empty title 422","POST bad priority 422",
    "POST bad status 422","PATCH status","GET missing 404","DELETE 204 then 404",
    "page_size bound 422"]
emitted=set()
def bck(name,ok,detail=""):
    emitted.add(name); ck(name,ok,detail)
sys.path.insert(0,os.path.join(root,"solution/backend"))
try:
    from fastapi.testclient import TestClient
    import main as backend
    c=TestClient(backend.app)
    bck("GET /api/health", c.get("/api/health").json()=={"ok":True})
    d=c.get("/api/tasks",params={"page":1,"page_size":5}).json()
    bck("list pagination total12 page5", d["total"]==12 and len(d["items"])==5)
    d2=c.get("/api/tasks",params={"status":"done"}).json()
    bck("filter status=done", d2["total"]==3 and all(t["status"]=="done" for t in d2["items"]))
    d3=c.get("/api/tasks",params={"q":"分页"}).json()
    bck("search q", d3["total"]==1)
    r=c.post("/api/tasks",json={"title":"新任务X","priority":"high","assignee":"lin","due":"2026-02-01"})
    bck("POST create 201", r.status_code==201 and r.json()["title"]=="新任务X")
    nid=r.json()["id"]
    bck("POST empty title 422", c.post("/api/tasks",json={"title":""}).status_code==422)
    bck("POST bad priority 422", c.post("/api/tasks",json={"title":"t","priority":"urgent"}).status_code==422)
    bck("POST bad status 422", c.post("/api/tasks",json={"title":"t","status":"doing"}).status_code==422)
    bck("PATCH status", c.patch(f"/api/tasks/{nid}",json={"status":"done"}).json()["status"]=="done")
    bck("GET missing 404", c.get("/api/tasks/99999").status_code==404)
    bck("DELETE 204 then 404", c.delete(f"/api/tasks/{nid}").status_code==204 and c.get(f"/api/tasks/{nid}").status_code==404)
    bck("page_size bound 422", c.get("/api/tasks",params={"page_size":999}).status_code==422)
except Exception as e:
    for name in BACKEND_CHECKS:
        if name not in emitted:
            bck(name, False, f"backend unavailable: {e}")
passed=sum(1 for _,ok,_ in checks if ok)
print(f"RESULT {passed}/{len(checks)} {'PASS' if passed==len(checks) else 'FAIL'}")
sys.exit(0 if passed==len(checks) else 1)
