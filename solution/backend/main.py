"""FastAPI app wrapping store.TaskStore. Run: uvicorn main:app --port 8000"""
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional
try:
    from store import TaskStore, ValidationError, NotFoundError
except ImportError:
    from .store import TaskStore, ValidationError, NotFoundError

app=FastAPI(title="Task Board API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173"],allow_methods=["*"],allow_headers=["*"])
store=TaskStore()

class TaskIn(BaseModel):
    title:str=Field(min_length=1,max_length=120)
    status:str="todo"; priority:str="medium"; assignee:str=""; due:str=""
class TaskPatch(BaseModel):
    title:Optional[str]=Field(default=None,min_length=1,max_length=120)
    status:Optional[str]=None; priority:Optional[str]=None
    assignee:Optional[str]=None; due:Optional[str]=None

def _wrap(fn):
    try: return fn()
    except NotFoundError: raise HTTPException(404,"task not found")
    except ValidationError as e: raise HTTPException(422,str(e))

@app.get("/api/health")
def health(): return {"ok":True}
@app.get("/api/tasks")
def list_tasks(status:Optional[str]=None,q:Optional[str]=None,
               page:int=Query(1,ge=1),page_size:int=Query(5,ge=1,le=50)):
    return _wrap(lambda: store.list(status=status,q=q,page=page,page_size=page_size))
@app.post("/api/tasks",status_code=201)
def create_task(body:TaskIn): return _wrap(lambda: store.create(body.model_dump()))
@app.get("/api/tasks/{task_id}")
def get_task(task_id:int): return _wrap(lambda: store.get(task_id))
@app.patch("/api/tasks/{task_id}")
def patch_task(task_id:int,body:TaskPatch):
    data={k:v for k,v in body.model_dump().items() if v is not None}
    return _wrap(lambda: store.update(task_id,data))
@app.delete("/api/tasks/{task_id}",status_code=204)
def delete_task(task_id:int):
    _wrap(lambda: store.delete(task_id)); return Response(status_code=204)
