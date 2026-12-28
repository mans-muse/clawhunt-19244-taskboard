# API 契约（公开契约，verifier 只依赖本契约）
- GET /api/health -> 200 {"ok": true}
- GET /api/tasks?status=&q=&page=1&page_size=5 -> 200 {"items":[...],"total":N,"page":1,"page_size":5}
  status 取值 todo|in_progress|done；q 按标题子串（不区分大小写）；page>=1，1<=page_size<=50，越界 422。
- POST /api/tasks {title(1-120字必填),status,priority(low|medium|high),assignee,due(YYYY-MM-DD)} -> 201 任务对象；校验失败 422。
- GET /api/tasks/{id} -> 200 / 404
- PATCH /api/tasks/{id} 部分字段更新 -> 200 / 404 / 422
- DELETE /api/tasks/{id} -> 204 / 404
任务对象字段：id,title,status,priority,assignee,due。
