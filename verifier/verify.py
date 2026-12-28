#!/usr/bin/env python3
"""Black-box verifier: depends only on workspace/api-contract.md + file layout.
Usage: python3 verifier/verify.py [root]  (exit 0 = PASS)"""
import os,sys,json
root=sys.argv[1] if len(sys.argv)>1 else "."
checks=[]
def ck(name,ok,detail=""):
    checks.append((name,bool(ok),detail)); print(("PASS " if ok else "FAIL ")+name+(" "+detail if detail else ""))
def read(p):
    try: return open(os.path.join(root,p)).read()
    except Exception: return ""
for p in ["README.md","task.md","LICENSE-NOTICE.md","ACCEPTANCE_MATRIX.md",
          "workspace/seed_tasks.json","workspace/api-contract.md",
          "solution/backend/main.py","solution/backend/store.py","solution/backend/requirements.txt",
          "solution/frontend/package.json","solution/frontend/src/App.jsx","solution/frontend/src/main.jsx"]:
    ck(f"file {p}", os.path.isfile(os.path.join(root,p)))
seed=json.loads(read("workspace/seed_tasks.json") or "{}")
ck("seed deterministic 12 tasks", seed.get("seed")==20261228 and len(seed.get("tasks",[]))==12)
main=read("solution/backend/main.py"); app=read("solution/frontend/src/App.jsx")
for route in ['"/api/health"','"/api/tasks"','"/api/tasks/{task_id}"']:
    ck(f"route {route}", route in main)
ck("fastapi app", "FastAPI" in main and "CORSMiddleware" in main)
for marker in ["fetch(`/api/tasks","method:'POST'","method:'PATCH'","method:'DELETE'",
               "标题必填","暂无任务","上一页","下一页","role=\"alert\"",
               "useState","useEffect","useCallback","<select","<input","创建",
               "pageSize","setPage","catch","120","in_progress","todo","done"]:
    ck(f"frontend {marker}", marker in app)
ck("frontend App.jsx substantive", len(app)>2000, f"bytes={len(app)}")
pkg=read("solution/frontend/package.json")
ck("frontend package react+vite", '"react"' in pkg and '"vite"' in pkg)
idx=read("solution/frontend/index.html")
ck("frontend index root+main", 'id="root"' in idx and "main.jsx" in idx)
vite=read("solution/frontend/vite.config.js")
ck("frontend vite proxy api", "proxy" in vite and "/api" in vite)
css=read("solution/frontend/src/styles.css")
ck("frontend styles responsive", "@media" in css and len(css)>300)
# behaviour via HTTP if fastapi available, else store-level contract
sys.path.insert(0,os.path.join(root,"solution/backend"))
try:
    from fastapi.testclient import TestClient
    import main as backend
    c=TestClient(backend.app)
    ck("GET /api/health", c.get("/api/health").json()=={"ok":True})
    d=c.get("/api/tasks",params={"page":1,"page_size":5}).json()
    ck("list pagination total12 page5", d["total"]==12 and len(d["items"])==5)
    d2=c.get("/api/tasks",params={"status":"done"}).json()
    ck("filter status=done", d2["total"]==3 and all(t["status"]=="done" for t in d2["items"]))
    d3=c.get("/api/tasks",params={"q":"分页"}).json()
    ck("search q", d3["total"]==1)
    r=c.post("/api/tasks",json={"title":"新任务X","priority":"high","assignee":"lin","due":"2026-02-01"})
    ck("POST create 201", r.status_code==201 and r.json()["title"]=="新任务X")
    nid=r.json()["id"]
    ck("POST empty title 422", c.post("/api/tasks",json={"title":""}).status_code==422)
    ck("POST bad priority 422", c.post("/api/tasks",json={"title":"t","priority":"urgent"}).status_code==422)
    ck("POST bad status 422", c.post("/api/tasks",json={"title":"t","status":"doing"}).status_code==422)
    ck("PATCH status", c.patch(f"/api/tasks/{nid}",json={"status":"done"}).json()["status"]=="done")
    ck("GET missing 404", c.get("/api/tasks/99999").status_code==404)
    ck("DELETE 204 then 404", c.delete(f"/api/tasks/{nid}").status_code==204 and c.get(f"/api/tasks/{nid}").status_code==404)
    ck("page_size bound 422", c.get("/api/tasks",params={"page_size":999}).status_code==422)
except Exception as e:
    ck("backend HTTP via FastAPI TestClient (no fallback)", False, str(e))
passed=sum(1 for _,ok,_ in checks if ok)
print(f"RESULT {passed}/{len(checks)} {'PASS' if passed==len(checks) else 'FAIL'}")
sys.exit(0 if passed==len(checks) else 1)
