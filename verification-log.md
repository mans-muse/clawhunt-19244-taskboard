# 验证记录（2026-12-28 19:53 CST 巡查建包，真实运行）
环境：Python 3.12.3，FastAPI 0.169.1（TestClient/httpx），Node v24.22.1（前端未 npm install，JSX 仅静态标记检查）。
命令1：python3 -m py_compile solution/backend/main.py solution/backend/store.py verifier/verify.py -> PY_COMPILE_OK
命令2：python3 verifier/verify.py . -> RESULT 38/38 PASS exit0（含 GET /api/health={"ok":true}、列表 total=12 分页5、status=done 筛选3条、搜索「分页」1条、POST 201、空标题/坏priority/坏status 422、PATCH、404、DELETE 204后404、page_size越界422、前端 POST/PATCH/DELETE/校验/空状态/分页/错误态标记）
命令3（空壳样本）：python3 verifier/verify.py /tmp/empty19244 -> RESULT 0/27 FAIL exit1
命令4（残缺样本，删 store 状态/优先级校验）：python3 verifier/verify.py /tmp/broken19244 -> FAIL POST bad priority 422 / FAIL POST bad status 422，RESULT 36/38 FAIL

## Verifier hardening 2026-12-28 (GPT review)
command: python verifier/verify.py . (FastAPI installed)
RESULT 56/56 PASS
mutant frontend-empty App.jsx: RESULT 33/56 FAIL
mutant backend main.py broken: RESULT 40/45 FAIL
no FastAPI installed: RESULT 44/45 FAIL (no store-level fallback)
