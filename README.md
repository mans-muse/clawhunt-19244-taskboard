# 任务看板 Task Board v1.2 — B5 FastAPI + React 功能开发（problem 19244）
原创全栈题：任务增删改查、状态筛选、标题搜索、分页（每页5）、表单校验（标题必填≤120字、优先级枚举、日期格式）、错误/空状态、窄屏适配。合成种子数据 seed=20261228 共12条，无真实数据/账号。
## 运行（两条命令）
后端（Python 3.12，依赖见 solution/backend/requirements.txt）：
```bash
cd solution/backend && pip install -r requirements.txt && uvicorn main:app --port 8000
```
前端（Node 20+，React 18 + Vite 5）：
```bash
cd solution/frontend && npm install && npm run dev
```
浏览器打开前端开发服务器地址（端口 5173，/api 代理到后端 8000 端口）。健康检查 GET /api/health 返回 {"ok":true}。
## 验证（一条命令）
```bash
python3 verifier/verify.py .
```
真实命令与原始输出见 verification-log.md（三样本：参考 PASS / 空壳 FAIL / 残缺 FAIL）。
## 结构
- task.md 任务说明与不做范围；workspace/ 初始素材（种子数据+API契约）
- solution/backend/ FastAPI 参考解（main.py 路由 + store.py 纯逻辑）；solution/frontend/ React 参考解
- verifier/verify.py 黑盒验证器（只依赖公开契约）；ACCEPTANCE_MATRIX.md rubric；LICENSE-NOTICE.md 来源授权
