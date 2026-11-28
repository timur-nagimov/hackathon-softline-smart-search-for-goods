# Frozen live evaluation recording

Frozen product `72b7405f7eff5951898af90056fa97d8db57a5cf`; Qwen3.6 35B, Yandex AI Studio, reasoning=none. 176 successful parse/judge response files, each addressed by the SHA-256 of its canonical request. Authored frozen queries and catalogue candidates only. Reviewed for credentials and auth headers before committing.

This directory is directly readable by search.agent.llm.ReplayProvider. The evidence directory retains plans, safe usage ledger, input manifest, harness text and acceptance-test text. Reports contain per-row outcomes, coverage and recorded hashes. Provider timeouts/errors have no response file: missing keys must remain missing, never replaced with invented model answers.

For offline product evaluation, use SEARCH_LLM_PROVIDER=replay and SEARCH_LLM_REPLAY_DIR=knowledge/agent_replay/final_eval with python -m search.agent.evaluate --index <verified-local-index> --feed <verified-feed> --split test --final --out <offline-output>. Never rerun the live harness. Offline timings are replay timings, not measured network latency. Different router/tool decisions can request responses absent from this recording.
