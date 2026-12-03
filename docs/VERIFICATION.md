# Verification report

Local authoring environment: Python 3, installed FastAPI/Pydantic/HTTPX/Pillow/pytest. Executed the following from the repository root:

- `python -m pytest -q`: **15 passed, 1 skipped**.
- `python -m examples.run_demo`: succeeded; results saved in `examples/sample_results.json`.
- `node --check web/app.js`: passed syntax check.
- `python -m compileall -q creativegraph examples tests`: passed.
- `.env.example`: parsed successfully; admin and independent reviewer roles accepted.

Test coverage: transitive expired source licenses, unknown license expiry and derivative rights, forecast arithmetic, brand migration, invalid relationships/cycles, replacement brand association, deterministic replay tamper detection, tenant isolation and role checks, idempotency, independent and stale approval, concurrent atomic approval, historical approval restriction, actual raster upload and retrieval, invalid/oversized images, mocked Firefly request, and invalid LLM evidence rejection.

The native LangGraph parity test was skipped because LangGraph is not installed in the local runtime. It is included in CI, which installs full dependencies, but CI has not been executed here. The Docker container, browser UI behavior (beyond JS syntax), live Firefly, live LLM, and MCP runtime have not been exercised. No external API calls or cloud credentials were required for the local tests. No production load, security or legal certification has been performed.

## Sample fixture results

- Expired source: 3 affected assets, 2 campaigns, 2 rights findings, change blocked.
- Brand v3 migration: 6 affected assets, 4 campaigns, 6 brand findings, analysis only.
- Creative replacement: baseline $27,000; scenario $31,185; delta $4,185; independent approval required. Sensitivity values derive solely from the fictional fixture and user-supplied lift.
