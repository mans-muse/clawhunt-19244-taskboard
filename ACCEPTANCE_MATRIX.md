# 验收矩阵（原文逐条映射，是/否判定）
1. 「一道完整的「FastAPI + React·功能开发」题：任务说明、初始 workspace、参考解、verifier 齐全。」
   -> task.md + workspace/(seed_tasks.json,api-contract.md) + solution/(backend+frontend) + verifier/verify.py；verifier 文件齐全检查全 PASS 即是。
2. 「环境能独立启动并稳定复现。」
   -> README 两条命令（后端 uvicorn / 前端 npm run dev）+ 固定种子 20261228；GET /api/health 返回 {"ok":true}、列表 total=12 即是。
3. 「verifier 由工程师独立设计复核，覆盖功能与回归，含正确性检查，适用时含性能/交互。」
   -> verifier 只依赖 workspace/api-contract.md 公开契约，黑盒 HTTP 检查 CRUD/筛选/搜索/分页/校验/404/422 与前端交互标记；全 PASS 即是。
4. 「不完整实现与规避测试不通过；不同正确实现均通过。」
   -> 三样本：参考 PASS / 空壳 FAIL / 残缺（删校验）FAIL，见 verification-log.md；verifier 不读实现细节、只认契约，不同正确实现满足契约即 PASS。
5. 「附来源与授权说明。」
   -> LICENSE-NOTICE.md 逐项列来源、原创声明、开源许可证与版本，授权覆盖训练并允许改写；缺项 FAIL。
