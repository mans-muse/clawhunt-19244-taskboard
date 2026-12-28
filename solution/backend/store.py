"""Framework-independent task store: CRUD, filter, pagination, validation.
Seed data is synthetic and deterministic (seed 20261228)."""
import re, copy
from datetime import date
STATUSES={"todo","in_progress","done"}
PRIORITIES={"low","medium","high"}
SEED=[
 (1,"设计任务看板信息架构","done","high","lin","2026-01-05"),
 (2,"实现任务列表接口","done","high","zhou","2026-01-06"),
 (3,"实现新建任务表单校验","in_progress","high","lin","2026-01-07"),
 (4,"分页与筛选联调","in_progress","medium","chen","2026-01-08"),
 (5,"错误态与空状态文案","todo","medium","chen","2026-01-09"),
 (6,"窄屏布局适配","todo","low","zhou","2026-01-10"),
 (7,"接口回归用例补齐","todo","high","lin","2026-01-11"),
 (8,"种子数据固定化","done","low","chen","2026-01-12"),
 (9,"优先级排序规则确认","todo","medium","zhou","2026-01-13"),
 (10,"删除确认交互","in_progress","medium","lin","2026-01-14"),
 (11,"搜索防抖处理","todo","low","chen","2026-01-15"),
 (12,"发布检查清单","todo","high","zhou","2026-01-16"),
]
class ValidationError(ValueError): pass
class NotFoundError(KeyError): pass

def validate(data, partial=False):
    out={}
    if not partial or "title" in data:
        if not isinstance(data.get("title"),str): raise ValidationError("title must be a string")
        t=data["title"].strip()
        if not (1<=len(t)<=120): raise ValidationError("title must be 1-120 chars")
        if any(ord(ch)<32 or ord(ch)==127 for ch in t): raise ValidationError("title must not contain control characters")
        out["title"]=t
    if "status" in data or not partial:
        s=data.get("status","todo")
        if s not in STATUSES: raise ValidationError("invalid status")
        out["status"]=s
    if "priority" in data or not partial:
        p=data.get("priority","medium")
        if p not in PRIORITIES: raise ValidationError("invalid priority")
        out["priority"]=p
    if "assignee" in data or not partial:
        if not isinstance(data.get("assignee",""),str): raise ValidationError("assignee must be a string")
        a=data.get("assignee","").strip()
        if len(a)>40: raise ValidationError("assignee must be <=40 chars")
        if any(ord(ch)<32 or ord(ch)==127 for ch in a): raise ValidationError("assignee must not contain control characters")
        out["assignee"]=a
    if "due" in data or not partial:
        if not isinstance(data.get("due",""),str): raise ValidationError("due must be a string")
        d=data.get("due","").strip()
        if d:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",d): raise ValidationError("due must be YYYY-MM-DD")
            try: date(int(d[0:4]),int(d[5:7]),int(d[8:10]))
            except ValueError: raise ValidationError("due must be a real calendar date")
        out["due"]=d
    return out

class TaskStore:
    def __init__(self):
        self._tasks={r[0]:{"id":r[0],"title":r[1],"status":r[2],"priority":r[3],"assignee":r[4],"due":r[5]} for r in SEED}
        self._next=max(self._tasks)+1
    def list(self,status=None,q=None,page=1,page_size=5):
        if page<1 or not (1<=page_size<=50): raise ValidationError("invalid pagination")
        if status and status not in STATUSES: raise ValidationError("invalid status filter")
        items=sorted(self._tasks.values(),key=lambda t:t["id"])
        if status: items=[t for t in items if t["status"]==status]
        q=q.strip() if isinstance(q,str) else q
        if q: items=[t for t in items if q.lower() in t["title"].lower()]  # literal substring, not regex
        total=len(items); start=(page-1)*page_size
        return {"items":copy.deepcopy(items[start:start+page_size]),"total":total,"page":page,"page_size":page_size}
    def get(self,tid):
        if tid not in self._tasks: raise NotFoundError(tid)
        return copy.deepcopy(self._tasks[tid])
    def create(self,data):
        v=validate(data); v["id"]=self._next; self._next+=1
        self._tasks[v["id"]]=v; return copy.deepcopy(v)
    def update(self,tid,data):
        if tid not in self._tasks: raise NotFoundError(tid)
        self._tasks[tid].update(validate(data,partial=True))
        return copy.deepcopy(self._tasks[tid])
    def delete(self,tid):
        if tid not in self._tasks: raise NotFoundError(tid)
        del self._tasks[tid]
