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
          "solution/frontend/package.json","solution/frontend/src/App.jsx","solution/frontend/src/main.jsx",
          "solution/frontend/index.html","solution/frontend/src/styles.css","solution/frontend/vite.config.js",
          "submit_text.md","verification-log.md","docs/evidence/evidence.log","verifier/verify.py"]:
    _fp=os.path.join(root,p)
    ck(f"file {p}", os.path.isfile(_fp) and os.path.getsize(_fp)>0)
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
            if seg and re.match(r"(import\b|createRoot\b|[A-Za-z_$][\w$]*\s*\.|const\s+[A-Za-z_$][\w$]*\b)",rest):
                stmts.append(seg); start=i+1
    tail=src[start:].strip()
    if tail: stmts.append(tail)
    return [x for x in stmts if x]
_stmts=_top_statements(mainjsx_ns)
# mount variable may be renamed (root/mountPoint/appRoot/...): capture it
_mount_var=None
for _x in _stmts:
    _mv=re.match(r"^const\s+([A-Za-z_$][\w$]*)\s*=\s*createRoot\s*\(\s*document\.getElementById\(\s*['\"]['\"]\s*\)\s*\)$",_x)
    if _mv: _mount_var=_mv.group(1)
_allowed=[r"^import\b[\s\S]*$",
  r"^const\s+[A-Za-z_$][\w$]*\s*=\s*createRoot\s*\(\s*document\.getElementById\(\s*['\"]['\"]\s*\)\s*\)$",
  r"^createRoot\s*\(\s*document\.getElementById\(\s*['\"]['\"]\s*\)\s*\)\s*\.render\s*\([\s\S]*<App\s*/>[\s\S]*\)$"]
if _mount_var:
    _allowed.append(r"^"+re.escape(_mount_var)+r"\s*\.render\s*\([\s\S]*<App\s*/>[\s\S]*\)$")
_bad=[x for x in _stmts if not any(re.match(a,x) for a in _allowed)]
_has_render=any(re.match(a,x) for x in _stmts for a in _allowed[2:])
ck("frontend main.jsx top-level whitelist (direct mount only, no indirect/conditional)",
   not _bad and _has_render, f"bad={len(_bad)} stmts={len(_stmts)} render={_has_render}")
pkg=read("solution/frontend/package.json")
ck("frontend package react+vite", '"react"' in pkg and '"vite"' in pkg)
idx_raw=read("solution/frontend/index.html")
idx=re.sub(r"<!--[\s\S]*?-->","",idx_raw)  # commented-out root/script must not pass
_root_ids=re.findall(r"\bid\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))",idx)
_root_vals=[next(g for g in t if g) for t in _root_ids]
ck("frontend index root+main", _root_vals.count("root")==1 and "main.jsx" in idx,
   f"ids={_root_vals}")
ck("frontend index root id exactly matches main.jsx getElementById('root')",
   _root_vals.count("root")==1
   and bool(re.search(r"getElementById\(\s*['\"]root['\"]\s*\)",mainjsx))
   and not re.search(r"getElementById\(\s*['\"](?!root['\"])[^'\"]*['\"]\s*\)",mainjsx))
vite=strip_comments(read("solution/frontend/vite.config.js"))
ck("frontend vite proxy api", "proxy" in vite and "/api" in vite)
css=strip_comments(read("solution/frontend/src/styles.css"))
ck("frontend styles responsive", len(css)>150 and bool(
   re.search(r"@media\b[^,{]*(?:max-width|width\s*<=)",css)
   or "@container" in css
   or ("max-width" in css and "flex-wrap" in css and "box-sizing" in css)))

# --- CSS rule parser: innermost rules with @media context ---
def _css_rules(css_text):
    """Yield (selector, body, media_prelude_or_None). Handles nested @media."""
    rules=[]; i=0; n=len(css_text)
    def parse(i, media):
        while i<n:
            while i<n and css_text[i] in " \t\r\n;": i+=1
            if i>=n or css_text[i]=="}": return i+1
            j=i
            while j<n and css_text[j] not in "{}": j+=1
            prelude=css_text[i:j].strip()
            if j>=n: return j
            if css_text[j]=="}": return j+1
            if prelude.lower().startswith(("@media","@container","@supports")):
                i=parse(j+1, prelude)
            else:
                k=j+1; depth=1
                while k<n and depth:
                    if css_text[k]=="{": depth+=1
                    elif css_text[k]=="}": depth-=1
                    k+=1
                if prelude: rules.append((prelude, css_text[j+1:k-1], media))
                i=k
        return i
    parse(0,None); return rules
def _last_compound(sel):
    parts=re.split(r"[\s>+~]+",sel.strip()); return parts[-1] if parts else ""
def _targets_board(sel):
    """True only if a selector's final compound is a board element itself
    (descendant rules like '.board .meta{display:none}' are legal)."""
    board=r"(?:\*|button|body|main|form|ul|li|input|select|\.board|\.toolbar|\.tasks|\.pager|\.create|\.empty|\.error|#root)"
    for one in sel.split(","):
        last=_last_compound(one)
        if ":empty" in last: continue  # conditional empty-state hiding is legal
        if re.match(board+r"(?:[\s:.#\[]|$)",last): return True
    return False
def _media_min_width_px(media):
    if not media: return None
    m=re.search(r"min-width\s*:\s*([0-9.]+)(px|em|rem)",media)
    if m: return float(m.group(1))*(16 if m.group(2) in ("em","rem") else 1)
    m=re.search(r"width\s*>=\s*([0-9.]+)(px|em|rem)",media)
    if m: return float(m.group(1))*(16 if m.group(2) in ("em","rem") else 1)
    return None
# --- hardening 5: hidden board / script type / key text+elements ---
css_raw=read("solution/frontend/src/styles.css")
_css_nc=re.sub(r"/\*[\s\S]*?\*/","",css_raw)
_hide=any(re.search(r"display\s*:\s*none|visibility\s*:\s*(hidden|collapse)",_b,re.I)
          and _targets_board(_sel) for _sel,_b,_med in _css_rules(_css_nc))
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

# --- hardening 6: filter wiring / PATCH id / priority display / LICENSE ---
_lic=read("LICENSE-NOTICE.md")
ck("LICENSE-NOTICE non-empty with training+rewrite authorization",
   len(_lic.strip())>200 and "训练" in _lic and "改写" in _lic and "原创" in _lic,
   f"bytes={len(_lic)}")
ck("frontend filter wiring: status/q state -> query params (set/append) -> fetch, params not cleared",
   bool(re.search(r"p\.(?:set|append)\(\s*['\"]status['\"]\s*,\s*status\s*\)",app))
   and bool(re.search(r"p\.(?:set|append)\(\s*['\"]q['\"]\s*,\s*q\s*\)",app))
   and bool(re.search(r"setStatus\(e\.target\.value\)",app))
   and bool(re.search(r"setQ\(e\.target\.value\)",app))
   and "fetch(`/api/tasks?${p}`)" in app
   and not re.search(r"p\.delete\(\s*['\"](?:status|q|page)['\"]",app)
   and not re.search(r"set(?:Status|Q)\(\s*['\"]['\"]\s*\)",app))
ck("frontend pagination wiring: page state -> query param (not fixed page:1), pager moves page",
   (bool(re.search(r"URLSearchParams\(\{[^}]*\bpage\s*(?:,|})",app))
    or bool(re.search(r"URLSearchParams\(\{[^}]*\bpage\s*:\s*page\b",app))
    or bool(re.search(r"p\.(?:set|append)\(\s*['\"]page['\"]\s*,\s*(?:String\()?page\b",app)))
   and not re.search(r"URLSearchParams\(\{[^}]*\bpage\s*:\s*1\b",app)
   and bool(re.search(r"setPage\(page-1\)",app)) and bool(re.search(r"setPage\(page\+1\)",app)))
ck("frontend pager prev/next disabled at bounds",
   bool(re.search(r"disabled=\{page<=1\}",app)) and bool(re.search(r"disabled=\{page>=pages\}",app)))
def _fn_body(src,name):
    m=re.search(r"(?:async\s+)?function\s+"+name+r"\s*\(\s*([A-Za-z_$][\w$]*)\s*\)\s*\{",src)
    if not m: return None,None
    i=m.end(); depth=1
    while i<len(src) and depth:
        if src[i]=="{": depth+=1
        elif src[i]=="}": depth-=1
        i+=1
    return m.group(1),src[m.end():i-1]
_tparam,_tbody=_fn_body(app,"toggle"); _rparam,_rbody=_fn_body(app,"remove")
ck("frontend toggle PATCHes exactly clicked task id (no id+1)",
   bool(_tbody) and ("`/api/tasks/${"+_tparam+".id}`" in _tbody)
   and "method:'PATCH'" in _tbody.replace('"',"'").replace(" ","")
   and not re.search(r"\.id\s*\+\s*1|id\s*\+\s*1",app)
   and bool(re.search(r"onClick=\{\(\)=>toggle\(t\)\}",app)))
ck("frontend remove DELETEs exactly clicked task id (no id+/-1)",
   bool(_rbody) and ("`/api/tasks/${"+_rparam+".id}`" in _rbody)
   and "method:'DELETE'" in _rbody.replace('"',"'").replace(" ","")
   and not re.search(r"\.id\s*[-+]\s*1",app)
   and bool(re.search(r"onClick=\{\(\)=>remove\(t\)\}",app)))
ck("frontend toggle sends flipped status, not original status",
   bool(_tbody)
   and bool(re.search(r"status\s*:\s*next\b",_tbody) or re.search(r"status\s*:[^,}]*===\s*['\"]done['\"]\s*\?\s*['\"]todo['\"]\s*:\s*['\"]done['\"]",_tbody))
   and not re.search(r"status\s*:\s*"+re.escape(_tparam or "t")+r"\.status\b",_tbody))
ck("frontend priority display faithful (high=高/medium=中/low=低, shows t.priority)",
   bool(re.search(r'<option value="low">低</option>',app))
   and bool(re.search(r'<option value="medium">中</option>',app))
   and bool(re.search(r'<option value="high">高</option>',app))
   and "{t.priority}" in app
   and not re.search(r"high\s*[:=]>?\s*['\"]low['\"]|priority\s*===\s*['\"]high['\"]\s*\?\s*['\"]low['\"]",app))
# --- hardening 7: create form submit / title-vs-assignee / submit button ---
_cparam,_cbody=_fn_body(app,"create")
# create(e) param captured by _fn_body; body must preventDefault, trim-validate, POST form, reset+reload
ck("frontend create form submit wired: form onSubmit={create} + create POSTs form",
   bool(re.search(r"<form\b[^>]*onSubmit=\{create\}",app))
   and bool(_cbody)
   and "preventDefault()" in (_cbody or "")
   and bool(re.search(r"fetch\(\s*['\"]/api/tasks['\"]\s*,\s*\{[^}]*method\s*:\s*['\"]POST['\"]",_cbody or ""))
   and "JSON.stringify(form)" in (_cbody or "")
   and "setForm(" in (_cbody or "") and "load()" in (_cbody or ""))
ck("frontend create validates non-whitespace title (trim) before POST",
   bool(_cbody) and bool(re.search(r"form\.title\.trim\(\)",_cbody or ""))
   and "标题必填" in (_cbody or ""))
ck("frontend task title shows t.title (not assignee), meta shows assignee",
   bool(re.search(r'className="title"[^>]*>\s*\{t\.title\}',app))
   and not re.search(r'className="title"[^>]*>\s*\{t\.assignee\}',app)
   and bool(re.search(r'className="meta"[^>]*>[\s\S]{0,120}?\{t\.assignee',app)))
_submit_btn=re.search(r"<button\b([^>]*)>\s*创建\s*</button>",app)
_submit_attrs=_submit_btn.group(1) if _submit_btn else ""
ck("frontend create submit button type=submit and not disabled",
   bool(_submit_btn) and bool(re.search(r'type\s*=\s*["\']submit["\']',_submit_attrs))
   and not re.search(r"(?<![\w-])disabled(?![\w-])",_submit_attrs))


# opacity:0 invisible board must FAIL
_opacity=False
for _sel,_body,_med in _css_rules(_css_nc):
    _om=re.search(r"opacity\s*:\s*([0-9.]+%?)",_body,re.I)
    if _om and float(_om.group(1).rstrip("%"))==0 and _targets_board(_sel):
        _opacity=True
ck("frontend css/inline no opacity:0 on board elements",
   not _opacity
   and not re.search(r"opacity\s*:\s*0(?:\.0+)?\s*[,}]",app)
   and not re.search(r"style\s*=\s*[\"'][^\"']*opacity\s*:\s*0(?:\.0+)?\s*(?:;|[\"'])",idx,re.I))
# JSX syntax: tag stack balance in returned JSX + brace/paren balance (strings stripped)
def _jsx_balanced(jsx):
    """Tag-stack balance; scan tags respecting {} expressions (=> arrows)
    and quoted strings so onClick={()=>...} does not truncate a tag."""
    void={"input","br","hr","img","meta","link"}
    stack=[]; i=0; n=len(jsx)
    while i<n:
        if jsx[i]!="<":
            i+=1; continue
        m=re.match(r"<(/?)([A-Za-z][A-Za-z0-9.]*)?",jsx[i:])
        if not m or (m.group(2) is None and not jsx.startswith("<>",i) and not jsx.startswith("</>",i)):
            i+=1; continue  # comparison operator etc.
        closing,tag=m.group(1),m.group(2)
        # scan to closing '>' at brace depth 0 outside strings
        j=i+m.end(); depth=0; quote=None; end=-1
        while j<n:
            c=jsx[j]
            if quote:
                if c=="\\": j+=2; continue
                if c==quote: quote=None
            elif c in "'\"`": quote=c
            elif c=="{": depth+=1
            elif c=="}": depth-=1
            elif c==">" and depth==0: end=j; break
            elif c=="<" and depth==0 and not closing: return False
            j+=1
        if end<0: return False
        attrs=jsx[i+m.end():end]
        selfclose=attrs.rstrip().endswith("/")
        if tag is None:
            if closing:
                if not stack or stack[-1]!="<>": return False
                stack.pop()
            elif not selfclose: stack.append("<>")
        elif closing:
            if not stack or stack[-1]!=tag: return False
            stack.pop()
        elif selfclose or tag in void:
            pass
        else:
            stack.append(tag)
        i=end+1
    return not stack
def _delim_balanced(src):
    pairs={"{":"}","(":")","[":"]"}; stack=[]
    for c in src:
        if c in pairs: stack.append(pairs[c])
        elif c in "})]":
            if not stack or stack.pop()!=c: return False
    return not stack
ck("frontend JSX tags balanced + delimiters balanced (no illegal JSX syntax)",
   _jsx_balanced(_app_jsx) and _delim_balanced(app_ns),
   f"jsx_ok={_jsx_balanced(_app_jsx)} delim_ok={_delim_balanced(app_ns)}")


# --- hardening 9: inert / mobile overflow (375px) ---
ck("frontend no inert attribute anywhere (index/App/main)",
   not re.search(r"(?<![\w-])inert(?![\w-])",idx,re.I)
   and not re.search(r"(?<![\w-])inert(?![\w-])",app_ns)
   and not re.search(r"\.inert\s*=|setAttribute\(\s*['\"]inert['\"]",app+mainjsx))
_wide=False; _wide_detail=""
for _sel,_body,_med in _css_rules(_css_nc):
    _minw=_media_min_width_px(_med)
    if _minw is not None and _minw>375: continue  # desktop-only rule, legal
    if not _targets_board(_sel): continue
    for _prop,*_val in re.findall(r"(?:^|;)\s*(min-width|width|flex-basis)\s*:\s*([0-9.]+)(px|em|rem|%)",_body,re.I):
        _px=float(_val[0])*(16 if _val[1] in ("em","rem") else 1)
        if _val[1]=="%" :
            if _prop.lower() in ("width","min-width") and float(_val[0])>100:
                _wide=True; _wide_detail=f"{_sel} {_prop}:{_val[0]}%"
        elif _px>375:
            _wide=True; _wide_detail=f"{_sel} {_prop}:{_val[0]}{_val[1]} media={_med}"
ck("frontend no width/min-width >375px on board at mobile width (375 usable)",
   not _wide
   and not re.search(r"min-?width\s*[:=]\s*['\"]?\s*(?:[4-9]\d\d|\d{4,})\s*px",idx+app,re.I)
   and not re.search(r"minWidth\s*:\s*(?:[4-9]\d\d|\d{4,})\b",app),
   _wide_detail)
ck("frontend viewport meta width=device-width",
   bool(re.search(r"<meta\b[^>]*name\s*=\s*(?:\"viewport\"|'viewport'|viewport(?=[\s>]))[^>]*content\s*=\s*(?:\"[^\"]*width\s*=\s*device-width|'[^']*width\s*=\s*device-width)",idx,re.I)))

# behaviour via HTTP; denominator fixed: every backend check is always
# emitted, as FAIL if the backend cannot run at all (no fallback).
BACKEND_CHECKS=["GET /api/health","list pagination total12 page5","filter status=done",
    "search q","POST create 201","POST empty title 422","POST bad priority 422",
    "POST bad status 422","PATCH status","GET missing 404","DELETE 204 then 404",
    "page_size bound 422",
    "seed API data exactly matches seed_tasks.json (12 tasks all fields)",
    "filter all statuses + combined status/q + invalid status 422",
    "PATCH exact id only (other task unchanged)",
    "PATCH done then GET/list consistent (not stale in_progress)",
    "due date validation POST/PATCH bad format 422, valid ok",
    "priority round-trip high stays high",
    "pagination page2/page3 disjoint from page1 (not always first page)",
    "search q case-insensitive",
    "PATCH title persists (not ignored)",
    "DELETE exact id only (other task remains)",
    "due calendar validity: 2026-02-30/2026-13-01/2025-02-29 rejected, 2024-02-29 ok",
    "page_size boundaries: 1 and 50 ok, 0 and 51 rejected 422",
    "whitespace-only title POST/PATCH 422, padded title trimmed",
    "title length boundary: exactly 120 ok POST/PATCH, 121 rejected 422",
    "PATCH nonexistent task 404",
    "DELETE nonexistent task 404",
    "PATCH due empty string clears due date",
    "PATCH assignee empty string clears assignee",
    "page4/beyond-range keeps total (not 0), empty items beyond range",
    "pagination metadata echoes page/page_size/total exactly",
    "assignee length boundary: 40 ok, 41/1000 rejected POST/PATCH (no silent truncation)",
    "non-string title/assignee/due rejected 422 (no coercion)",
    "unknown extra field rejected 422 POST/PATCH",
    "malformed bodies: empty/bad JSON/array/non-JSON content-type 422",
    "PATCH explicit null rejected, empty PATCH is no-op",
    "invalid enum case/empty rejected POST/PATCH/filter",
    "search literal special chars (% .* [a] backslash), blank q = all, padded q trimmed",
    "pagination extremes: huge page empty+total kept, float/negative page 422",
    "task id non-integer 422, zero/negative 404",
    "control-char title and datetime due rejected 422"]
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
    # seed consistency: fresh store via new TestClient app state is mutated above
    # (created+deleted own task only), seed rows 1-12 must be intact
    _all=c.get("/api/tasks",params={"page":1,"page_size":50}).json()
    _seed_tasks=seed.get("tasks",[])
    _by_id={t["id"]:t for t in _all["items"]}
    _seed_ok=_all["total"]==12 and len(_seed_tasks)==12 and all(
        _by_id.get(st["id"])=={k:st[k] for k in ("id","title","status","priority","assignee","due")}
        for st in _seed_tasks)
    bck("seed API data exactly matches seed_tasks.json (12 tasks all fields)", _seed_ok,
        f"total={_all['total']}")
    _f_ok=True
    for _st,_exp in (("done",3),("in_progress",3),("todo",6)):
        _d=c.get("/api/tasks",params={"status":_st,"page_size":50}).json()
        _f_ok=_f_ok and _d["total"]==_exp and all(t["status"]==_st for t in _d["items"])
    _combo=c.get("/api/tasks",params={"status":"done","q":"设计"}).json()
    _f_ok=_f_ok and _combo["total"]==1 and _combo["items"][0]["id"]==1
    _combo2=c.get("/api/tasks",params={"status":"todo","q":"设计"}).json()
    _f_ok=_f_ok and _combo2["total"]==0
    _f_ok=_f_ok and c.get("/api/tasks",params={"status":"doing"}).status_code==422
    bck("filter all statuses + combined status/q + invalid status 422", _f_ok)
    _a=c.post("/api/tasks",json={"title":"PATCH目标A","status":"in_progress","priority":"high"}).json()
    _b=c.post("/api/tasks",json={"title":"PATCH旁观B","status":"in_progress","priority":"low"}).json()
    _pr=c.patch(f"/api/tasks/{_a['id']}",json={"status":"done"})
    _ga=c.get(f"/api/tasks/{_a['id']}").json(); _gb=c.get(f"/api/tasks/{_b['id']}").json()
    bck("PATCH exact id only (other task unchanged)",
        _pr.status_code==200 and _pr.json()["id"]==_a["id"] and _ga["status"]=="done"
        and _gb["status"]=="in_progress" and _gb["title"]=="PATCH旁观B")
    _done_list=c.get("/api/tasks",params={"status":"done","page_size":50}).json()
    bck("PATCH done then GET/list consistent (not stale in_progress)",
        _ga["status"]=="done" and any(t["id"]==_a["id"] for t in _done_list["items"])
        and not any(t["id"]==_a["id"] for t in c.get("/api/tasks",params={"status":"in_progress","page_size":50}).json()["items"]))
    _due_ok=all(c.post("/api/tasks",json={"title":"t","due":bad}).status_code==422
                for bad in ("2026/02/01","2026-2-1","not-a-date","20260201"))
    _due_ok=_due_ok and c.patch(f"/api/tasks/{_b['id']}",json={"due":"01-02-2026"}).status_code==422
    _due_ok=_due_ok and c.patch(f"/api/tasks/{_b['id']}",json={"due":"2026-02-01"}).status_code==200
    bck("due date validation POST/PATCH bad format 422, valid ok", _due_ok)
    bck("priority round-trip high stays high",
        _ga["priority"]=="high" and _gb["priority"]=="low"
        and c.patch(f"/api/tasks/{_b['id']}",json={"priority":"high"}).json()["priority"]=="high"
        and c.get(f"/api/tasks/{_b['id']}").json()["priority"]=="high")
    _p1=c.get("/api/tasks",params={"page":1,"page_size":5}).json()
    _p2=c.get("/api/tasks",params={"page":2,"page_size":5}).json()
    _p3=c.get("/api/tasks",params={"page":3,"page_size":5}).json()
    _ids=lambda d:[t["id"] for t in d["items"]]
    bck("pagination page2/page3 disjoint from page1 (not always first page)",
        _p2["page"]==2 and _ids(_p2)==[6,7,8,9,10] and _ids(_p3)[:2]==[11,12]
        and not set(_ids(_p1))&set(_ids(_p2)))
    _ct=c.post("/api/tasks",json={"title":"AlphaXYZ MixedCase"}).json()
    _s1=c.get("/api/tasks",params={"q":"alphaxyz"}).json()
    _s2=c.get("/api/tasks",params={"q":"ALPHAXYZ"}).json()
    _s3=c.get("/api/tasks",params={"q":"mixedcase"}).json()
    bck("search q case-insensitive",
        _s1["total"]==1 and _s2["total"]==1 and _s3["total"]==1
        and _s1["items"][0]["id"]==_ct["id"])
    _pt=c.patch(f"/api/tasks/{_ct['id']}",json={"title":"Renamed Title Q"})
    bck("PATCH title persists (not ignored)",
        _pt.status_code==200 and _pt.json()["title"]=="Renamed Title Q"
        and c.get(f"/api/tasks/{_ct['id']}").json()["title"]=="Renamed Title Q"
        and c.get("/api/tasks",params={"q":"renamed title q"}).json()["total"]==1)
    _d1=c.post("/api/tasks",json={"title":"DELETE目标A"}).json()
    _d2=c.post("/api/tasks",json={"title":"DELETE旁观B"}).json()
    bck("DELETE exact id only (other task remains)",
        c.delete(f"/api/tasks/{_d1['id']}").status_code==204
        and c.get(f"/api/tasks/{_d1['id']}").status_code==404
        and c.get(f"/api/tasks/{_d2['id']}").status_code==200
        and c.get(f"/api/tasks/{_d2['id']}").json()["title"]=="DELETE旁观B")
    _cal_ok=all(c.post("/api/tasks",json={"title":"t","due":bad}).status_code==422
                for bad in ("2026-02-30","2026-13-01","2025-02-29","2026-04-31","2026-00-10"))
    _cal_ok=_cal_ok and c.patch(f"/api/tasks/{_d2['id']}",json={"due":"2026-02-30"}).status_code==422
    _leap=c.post("/api/tasks",json={"title":"闰日任务","due":"2024-02-29"})
    _cal_ok=_cal_ok and _leap.status_code==201 and _leap.json()["due"]=="2024-02-29"
    bck("due calendar validity: 2026-02-30/2026-13-01/2025-02-29 rejected, 2024-02-29 ok", _cal_ok)
    _ps1=c.get("/api/tasks",params={"page":1,"page_size":1})
    _ps50=c.get("/api/tasks",params={"page":1,"page_size":50})
    bck("page_size boundaries: 1 and 50 ok, 0 and 51 rejected 422",
        _ps1.status_code==200 and len(_ps1.json()["items"])==1 and _ps1.json()["page_size"]==1
        and _ps50.status_code==200 and _ps50.json()["page_size"]==50
        and c.get("/api/tasks",params={"page_size":0}).status_code==422
        and c.get("/api/tasks",params={"page_size":51}).status_code==422
        and c.get("/api/tasks",params={"page":0,"page_size":5}).status_code==422)
    _ws_ok=all(c.post("/api/tasks",json={"title":bad}).status_code==422
               for bad in ("   ","\t\n "," \u3000 "))
    _ws_ok=_ws_ok and c.patch(f"/api/tasks/{_d2['id']}",json={"title":"   "}).status_code==422
    _ws_ok=_ws_ok and c.get(f"/api/tasks/{_d2['id']}").json()["title"]=="DELETE旁观B"
    _pad=c.post("/api/tasks",json={"title":"  Padded Title  "})
    _ws_ok=_ws_ok and _pad.status_code==201 and _pad.json()["title"]=="Padded Title"
    if _pad.status_code==201: c.delete(f"/api/tasks/{_pad.json()['id']}")
    bck("whitespace-only title POST/PATCH 422, padded title trimmed", _ws_ok)
    # --- hardening 8: boundary/404/clear/metadata mutants must FAIL ---
    _t120="x"*120; _t121="x"*121
    _r120=c.post("/api/tasks",json={"title":_t120})
    _title_ok=_r120.status_code==201 and _r120.json().get("title")==_t120
    _title_ok=_title_ok and c.post("/api/tasks",json={"title":_t121}).status_code==422
    if _r120.status_code==201:
        _tid=_r120.json()["id"]; _y120="y"*120
        _pr120=c.patch(f"/api/tasks/{_tid}",json={"title":_y120})
        _title_ok=_title_ok and _pr120.status_code==200 and _pr120.json().get("title")==_y120
        _title_ok=_title_ok and c.patch(f"/api/tasks/{_tid}",json={"title":"y"*121}).status_code==422
        _title_ok=_title_ok and c.get(f"/api/tasks/{_tid}").json()["title"]==_y120
        c.delete(f"/api/tasks/{_tid}")
    bck("title length boundary: exactly 120 ok POST/PATCH, 121 rejected 422", _title_ok)
    bck("PATCH nonexistent task 404",
        c.patch("/api/tasks/99999",json={"status":"done"}).status_code==404
        and c.patch("/api/tasks/99999",json={"title":"ghost"}).status_code==404
        and c.get("/api/tasks/99999").status_code==404)
    bck("DELETE nonexistent task 404",
        c.delete("/api/tasks/99999").status_code==404
        and c.delete("/api/tasks/88888").status_code==404)
    _clr=c.post("/api/tasks",json={"title":"清空字段任务","assignee":"lin","due":"2026-03-01"})
    _clr_id=_clr.json()["id"] if _clr.status_code==201 else -1
    _due_clr=c.patch(f"/api/tasks/{_clr_id}",json={"due":""}) if _clr_id>0 else None
    bck("PATCH due empty string clears due date",
        _clr.status_code==201 and _clr.json().get("due")=="2026-03-01"
        and _due_clr is not None and _due_clr.status_code==200 and _due_clr.json().get("due")==""
        and c.get(f"/api/tasks/{_clr_id}").json()["due"]=="")
    _asg_clr=c.patch(f"/api/tasks/{_clr_id}",json={"assignee":""}) if _clr_id>0 else None
    bck("PATCH assignee empty string clears assignee",
        _clr.status_code==201 and _clr.json().get("assignee")=="lin"
        and _asg_clr is not None and _asg_clr.status_code==200 and _asg_clr.json().get("assignee")==""
        and c.get(f"/api/tasks/{_clr_id}").json()["assignee"]=="")
    if _clr_id>0: c.delete(f"/api/tasks/{_clr_id}")
    _base=c.get("/api/tasks",params={"page":1,"page_size":5}).json()
    _total=_base["total"]
    _p4=c.get("/api/tasks",params={"page":4,"page_size":5})
    _p99=c.get("/api/tasks",params={"page":99,"page_size":5})
    bck("page4/beyond-range keeps total (not 0), empty items beyond range",
        _p4.status_code==200 and _p4.json()["total"]==_total and _p4.json()["page"]==4
        and len(_p4.json()["items"])==max(0,min(5,_total-15))
        and _p99.status_code==200 and _p99.json()["total"]==_total
        and _p99.json()["items"]==[] and _p99.json()["page"]==99,
        f"total={_total} p4total={_p4.json().get('total') if _p4.status_code==200 else _p4.status_code}")
    _meta_ok=True
    for _pg,_sz in ((1,1),(2,5),(1,50),(3,7),(4,5)):
        _r=c.get("/api/tasks",params={"page":_pg,"page_size":_sz})
        _exp=max(0,min(_sz,_total-(_pg-1)*_sz))
        _meta_ok=_meta_ok and _r.status_code==200 and _r.json().get("page")==_pg \
            and _r.json().get("page_size")==_sz and _r.json().get("total")==_total \
            and len(_r.json().get("items",[]))==_exp
    bck("pagination metadata echoes page/page_size/total exactly", _meta_ok)
    # --- hardening 10: self-audit boundary/validation/search/pagination ---
    _a40=c.post("/api/tasks",json={"title":"负责人边界","assignee":"a"*40})
    _asg_ok=_a40.status_code==201 and _a40.json().get("assignee")=="a"*40
    _asg_ok=_asg_ok and c.post("/api/tasks",json={"title":"x","assignee":"a"*41}).status_code==422
    _asg_ok=_asg_ok and c.post("/api/tasks",json={"title":"x","assignee":"a"*1000}).status_code==422
    if _a40.status_code==201:
        _aid=_a40.json()["id"]
        _asg_ok=_asg_ok and c.patch(f"/api/tasks/{_aid}",json={"assignee":"b"*41}).status_code==422
        _asg_ok=_asg_ok and c.get(f"/api/tasks/{_aid}").json()["assignee"]=="a"*40
        c.delete(f"/api/tasks/{_aid}")
    bck("assignee length boundary: 40 ok, 41/1000 rejected POST/PATCH (no silent truncation)", _asg_ok)
    bck("non-string title/assignee/due rejected 422 (no coercion)",
        all(c.post("/api/tasks",json=body).status_code==422 for body in
            ({"title":123},{"title":True},{"title":["x"]},{"title":"x","assignee":5},
             {"title":"x","due":20260101},{"title":"x","status":1})))
    bck("unknown extra field rejected 422 POST/PATCH",
        c.post("/api/tasks",json={"title":"x","hack":1}).status_code==422
        and c.patch(f"/api/tasks/{_d2['id']}",json={"hack":1}).status_code==422)
    bck("malformed bodies: empty/bad JSON/array/non-JSON content-type 422",
        c.post("/api/tasks",content=b"",headers={"Content-Type":"application/json"}).status_code==422
        and c.post("/api/tasks",content=b"{bad",headers={"Content-Type":"application/json"}).status_code==422
        and c.post("/api/tasks",json=[1,2]).status_code==422
        and c.post("/api/tasks",content=b'{"title":"x"}').status_code==422)
    _before=c.get(f"/api/tasks/{_d2['id']}").json()
    _null_ok=all(c.patch(f"/api/tasks/{_d2['id']}",json={f:None}).status_code==422
                 for f in ("title","status","priority","assignee","due"))
    _empty_patch=c.patch(f"/api/tasks/{_d2['id']}",json={})
    bck("PATCH explicit null rejected, empty PATCH is no-op",
        _null_ok and _empty_patch.status_code==200 and _empty_patch.json()==_before
        and c.get(f"/api/tasks/{_d2['id']}").json()==_before)
    bck("invalid enum case/empty rejected POST/PATCH/filter",
        c.post("/api/tasks",json={"title":"x","status":"TODO"}).status_code==422
        and c.post("/api/tasks",json={"title":"x","status":""}).status_code==422
        and c.post("/api/tasks",json={"title":"x","priority":"HIGH"}).status_code==422
        and c.patch(f"/api/tasks/{_d2['id']}",json={"priority":"urgent"}).status_code==422
        and c.get("/api/tasks",params={"status":"TODO"}).status_code==422)
    _sp=c.post("/api/tasks",json={"title":"100% .* [a] \\ literal"})
    _sp_ok=_sp.status_code==201
    if _sp_ok:
        for _q in ("100%",".*","[a]","\\"):
            _r=c.get("/api/tasks",params={"q":_q,"page_size":50}).json()
            _sp_ok=_sp_ok and _r["total"]==1 and _r["items"][0]["id"]==_sp.json()["id"]
        _all=c.get("/api/tasks",params={"page_size":50}).json()["total"]
        _sp_ok=_sp_ok and c.get("/api/tasks",params={"q":"   ","page_size":50}).json()["total"]==_all
        _sp_ok=_sp_ok and c.get("/api/tasks",params={"q":"  100%  "}).json()["total"]==1
        _sp_ok=_sp_ok and c.get("/api/tasks",params={"q":"x"*500}).json()["total"]==0
        c.delete(f"/api/tasks/{_sp.json()['id']}")
    bck("search literal special chars (% .* [a] backslash), blank q = all, padded q trimmed", _sp_ok)
    _huge=c.get("/api/tasks",params={"page":999999999,"page_size":5})
    bck("pagination extremes: huge page empty+total kept, float/negative page 422",
        _huge.status_code==200 and _huge.json()["items"]==[] and _huge.json()["total"]==_total
        and c.get("/api/tasks",params={"page":"1.5"}).status_code==422
        and c.get("/api/tasks",params={"page":-1}).status_code==422
        and c.get("/api/tasks",params={"page_size":"abc"}).status_code==422)
    bck("task id non-integer 422, zero/negative 404",
        c.get("/api/tasks/abc").status_code==422
        and c.get("/api/tasks/0").status_code==404
        and c.get("/api/tasks/-1").status_code==404
        and c.delete("/api/tasks/abc").status_code==422)
    bck("control-char title and datetime due rejected 422",
        c.post("/api/tasks",json={"title":"a\nb"}).status_code==422
        and c.post("/api/tasks",json={"title":"a\x01b"}).status_code==422
        and c.post("/api/tasks",json={"title":"x","due":"2026-01-01T00:00:00"}).status_code==422)
    c.delete(f"/api/tasks/{_ct['id']}"); c.delete(f"/api/tasks/{_d2['id']}")
    if _leap.status_code==201: c.delete(f"/api/tasks/{_leap.json()['id']}")
    c.delete(f"/api/tasks/{_a['id']}"); c.delete(f"/api/tasks/{_b['id']}")
except Exception as e:
    for name in BACKEND_CHECKS:
        if name not in emitted:
            bck(name, False, f"backend unavailable: {e}")
passed=sum(1 for _,ok,_ in checks if ok)
print(f"RESULT {passed}/{len(checks)} {'PASS' if passed==len(checks) else 'FAIL'}")
sys.exit(0 if passed==len(checks) else 1)
