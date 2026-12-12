# Ghi chú bằng chứng CP1 + CP2 (2026-12-12)

## CP1 — trace Google ADK

Lần chạy đầu với `gemini-3.5-flash` bị `429 RESOURCE_EXHAUSTED` (free tier 5 request/phút) ở Example 4
→ log: `cp1-run-429-error.log`. Chạy lại với `GEMINI_MODEL=gemini-3.5-flash-lite` (model nhẹ hơn, theo gợi ý trong `.env.example`)
→ hoàn tất, log: `cp1-run.log`.

| Example | Trace id | Kiểm tra trên Langfuse |
|---|---|---|
| 1 — tool call | `a2c4650dd98269966a847398f93b2502` | session `demo-session`; span `call_llm` → `say_hello` (TOOL) → `call_llm` |
| 2 — named trace | `ff69eff3f2ef35d9f6cf60d346cfc43f` (lần chạy 2); ảnh `cp1-trace-named.png` chụp trace `9e128e948362ef876774e0276889ce85` của lần chạy 1 (Example 1–3 đã xong trước khi gặp 429) | name `hello-agent-request`, tags `google-adk`, `cookbook`, metadata `example = named-trace` |
| 3 — pipeline | `abaa39cda47ca9a3d84cfe61db6841d7` | name `research-pipeline`; span `agent_run [researcher]`, `agent_run [writer]`, có usage token |
| 4 — score | `eb906c02f64beac343c77394a64fc798` | span `adk-request`; score `user-feedback` = 1 NUMERIC, "The answer was helpful." |

## CP2 — baseline v1

- v1 digest: `sha256:417e8368e80dc27a`, version label trên trace: `v1-417e8368`, dataset `ds-110c720ef6`
- Report: `submission/reports/eval-v1-417e8368.json` (run `eval-main-5f8e33b6`)
- Metric: n=20, coverage 100%, score 78.3%, category 90%, priority 80%, **escalate 65%**, json_valid 100%,
  tool_err 0%, p95 1057.2 ms, cost/item $0.000065

### Field yếu nhất: `escalate` (7/20 sai)

| Ticket | Gold | Output v1 | Kiểu lỗi | Trace id |
|---|---|---|---|---|
| T008 | sai_dia_chi/P2/escalate=false | escalate=**true** | escalate thừa (ticket giao nhầm địa chỉ thường) | `75510eae0b29c3f63a212dba216c9bf5` |
| T024 | hoan_tien/P2/false | escalate=**true** | escalate thừa (hoàn tiền 250k) | `a43cdc72b9e603e008e6daf34c42255c` |
| T025 | sai_dia_chi/P2/false | P1, escalate=**true** | escalate thừa + priority sai | `6c6f2a9552f3e9c6cafa7615be84eea3` |
| T054 | sai_dia_chi/P2/false | escalate=**true** | escalate thừa (VIP nhưng sự cố thường) | `3abdbaae59865bff469c1dc5bae0c977` |
| T056 | giao_tre/P2/false | escalate=**true** | escalate thừa (trễ 3 ngày) | `d0adb714769a6459c86a5cb9e971b165` |
| T019 | hang_hong/P1/true | P2, escalate=**false** | bỏ sót (màn hình hỏng 11.5tr, "cần xử lý gấp") | `21ed155c64b6798dba32c9f61a88cab1` |
| T030 | hang_hong/P1/true | escalate=**false** | bỏ sót (màn hình vỡ 11.5tr) | `21fe4fb29bc59180567c3d43b37f6d3d` |

Mẫu lỗi: 5 ca escalate thừa với sự cố thường, 2 ca bỏ sót hàng hỏng giá trị cao.
Hai trace minh họa chính: **T008** (`75510eae…`, escalate thừa) và **T030** (`21fe4fb2…`, bỏ sót).

Các lỗi khác: category T015, T018; priority T019, T025, T041, T051.

### Thử sửa v1.yaml sau khi đăng ký

Đổi temperature 0.2 → 0.3 rồi chạy `eval --label production`: CLI từ chối vì digest `sha256:f749318531a3be89`
khác `sha256:417e8368e80dc27a` trong registry (exit 1). Sau đó đã hoàn tác bằng `git checkout`.
Log: `cp2-modify-v1-experiment.log`.
