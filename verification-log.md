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

## Verifier hardening 2 2026-12-28 20:37 CST (GPT counterexamples)
Fixes: static checks run on comment-stripped code; App must export component,
return JSX and not return null/empty; main.jsx must import App, createRoot on
#root and render <App/>; backend denominator fixed (all 12 HTTP checks always
emitted, FAIL when backend unavailable, no fallback).
command: /tmp/venv19244/bin/python verifier/verify.py . -> RESULT 62/62 PASS exit0
mutant App.jsx keywords in /* comment */ + return null: RESULT 37/62 FAIL exit1
mutant main.jsx emptied: RESULT 59/62 FAIL exit1 (imports App/createRoot/render <App/>)
mutant App.jsx emptied: RESULT 37/62 FAIL exit1
mutant backend main.py broken (raise): RESULT 46/62 FAIL exit1 (denominator stays 62)
no FastAPI (system python3): RESULT 50/62 FAIL exit1 (12 backend checks FAIL, denominator 62)

## Verifier hardening 3 2026-12-28 20:44 CST (GPT new counterexamples)
Fixes: App exactly one top-level return (early return FAIL), returned JSX
must contain >=8 task-board elements, no if(false)/false&&, main.jsx
createRoot unconditional top-level (any if wrapper FAIL).
command: /tmp/venv19244/bin/python verifier/verify.py . -> RESULT 66/66 PASS exit0
mutant early return <div/>: RESULT 65/66 FAIL exit1
mutant if(false) wrap createRoot: RESULT 64/66 FAIL exit1
mutant false&&createRoot / if(document) wrap: RESULT 65/66 FAIL exit1
mutant comment+return null: 40/66 FAIL; main empty: 62/66 FAIL; App empty: 39/66 FAIL
- 2026-12-28 GPT 7假阳硬化：verifier 66→68，`RESULT 68/68 PASS`。剥字符串查 createRoot/render/看板；恒假三元/if(true)/恒假包裹 FAIL；main.jsx 顶层白名单（直接挂载），mount 改名/间接调用/注释伪造/字符串伪造均 FAIL（64–67/68）；合法 const root 写法 68/68 PASS。
- 2026-12-28 硬化轮：verifier 68→71，`RESULT 71/71 PASS`。CSS display:none/visibility:hidden 隐藏看板元素（.board/.tasks/form 等）FAIL；index.html script type 必须 module（无引号也检，text/plain/缺失 FAIL）；关键文本 14 项+元素 9 项完整性检查，删文本 FAIL；type=module 无引号合法写法 71/71 PASS。

Hardening 2026-12-28: RESULT 82/82 PASS (see docs/evidence/evidence.log).

## Hardening round 2026-12-28
`verifier/verify.py .` => RESULT 92/92 PASS. Pagination/search-case/PATCH-title/DELETE-exact/
filter-clear/toggle-original/opacity0/JSX-syntax/calendar-date mutations all FAIL; p.append PASS.

Hardening: form submit/title-assignee/submit-disabled/page_size-boundaries/whitespace-title checks; `verifier/verify.py .` => RESULT 98/98 PASS.

Hardening 2026-12-28: title-120 boundary, PATCH/DELETE 404, PATCH clear due/assignee,
page4/beyond total, pagination metadata; `verifier/verify.py .` => RESULT 105/105 PASS.
Mutants (title119 x2, patch/delete ghost, clear broken x2, page4 total0, metadata) all FAIL.
[2026-12-28] hardening: root-id/inert/375-overflow/key-file checks; `verifier/verify.py .` => RESULT 116/116 PASS.

## 2026-12-28 self-audit hardening (126/126)
`python verifier/verify.py .` => RESULT 126/126 PASS. Boundary self-audit:
assignee truncation, title coercion, extra fields, PATCH null, blank/padded/
special-char search, malformed JSON bodies, pagination/id extremes fixed in
delivery and locked by 10 new checks. Mutant (truncate+extra-ignore) 123/126 FAIL.
