【待填：公开仓库地址 + commit + tag，mans 建仓后替换本行】
任务看板 Task Board v1.2（problem 19244，FastAPI + React 功能开发）：任务增删改查、状态筛选、标题搜索、分页、表单校验与错误/空状态，合成种子数据 seed=20261228 共12条。
运行：后端 cd solution/backend && pip install -r requirements.txt && uvicorn main:app --port 8000；前端 cd solution/frontend && npm install && npm run dev，打开 http://localhost:5173。验证：python3 verifier/verify.py .（71/71 PASS，前端置空33/56 FAIL，后端损坏40/45 FAIL，原始输出见 verification-log.md）。
验收逐条：1) 完整题：task.md+workspace/(seed_tasks.json,api-contract.md)+solution/(backend FastAPI+frontend React)+verifier/verify.py 齐全。2) 独立启动复现：固定种子、GET /api/health={"ok":true}、列表total=12。3) verifier独立黑盒：只依赖api-contract公开契约，覆盖CRUD/筛选/搜索/分页/校验/404/422与前端交互标记。4) 不完整/规避不通过、不同正确实现满足契约即通过：三样本证据见上。5) 来源授权：LICENSE-NOTICE.md 原创合成、开源依赖MIT/BSD版本、授权覆盖训练并允许改写。
