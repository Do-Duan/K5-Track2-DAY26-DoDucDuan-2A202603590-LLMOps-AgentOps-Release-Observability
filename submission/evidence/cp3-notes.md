# Ghi chú bằng chứng CP3 — Eval gate (2026-12-12)

Baseline dùng cho cả hai lần: `submission/reports/eval-v1-417e8368.json` (v1, n=20, score 78.3%, p95 1057.2 ms, cost $0.000065).
Policy `gate-v1`: min_samples 15, min_judge_coverage 0.9, json_valid ≥ 0.95, tool_error ≤ 0.05,
score_drop ≤ 0.02, p95 ratio ≤ 1.3, cost ratio ≤ 2.0.

## Lần 1 — INCONCLUSIVE (log: `cp3-gate-inconclusive.txt`)

- Candidate: chính v1 nhưng chỉ chạy 10 ticket đầu (`--limit 10`) → `submission/reports/eval-v1-limit10.json`
  (n=10, score 73.3%, cat 80%, pri 80%, esc 60%).
- Gate → **INCONCLUSIVE**, exit 2, lý do `candidate: n=10 < min_samples=15`. Gate report: `submission/reports/gate-cp3-inconclusive.json`.
- Nhận xét: trên 10 ticket, score thấp hơn baseline 5 điểm (73.3 so với 78.3). Nếu tính check thì `score_drop` sẽ FAIL,
  dù đây là **cùng một bundle**. Mẫu nhỏ thì phương sai lớn, nên gate không kết luận gì cả (không PASS, cũng không FAIL),
  và CI vẫn chặn merge (exit ≠ 0).

## Lần 2 — FAIL với bundle scratch (log: `cp3-gate-scratch.txt`)

- `scratch/v1-temp.yaml`: bản sao v1, chỉ đổi `params.temperature` 0.2 → 0.7. Digest `sha256:6def21dee4a79b1e`
  (`diff` chỉ ra đúng một trường pinned khác là `params`). Trace có version `cand-6def21de`.
- Eval (20 ticket, có trace) → `submission/reports/eval-v1-temp-6def21de.json`: score 70.0%
  (cat 85%, pri 70%, esc 55%), json_valid 100%, tool_err 0%, p95 1057 ms, cost $0.000065.
- Gate → **FAIL**, exit 1. Gate report: `submission/reports/gate-cp3-scratch-temp.json`.

| Check | Giá trị | Ngưỡng | Kết quả |
|---|---:|---|---|
| json_valid_rate | 1.0000 | ≥ 0.95 | OK |
| tool_error_rate | 0.0000 | ≤ 0.05 | OK |
| score_drop | 0.0833 | ≤ 0.02 | **FAIL** |
| p95_latency_ratio | 1.0000 | ≤ 1.3 | OK |
| cost_ratio | 1.0000 | ≤ 2.0 | OK |

- Giải thích: temperature cao làm decoding ngẫu nhiên hơn, nên cả ba field đều tụt (category −5, priority −10,
  escalate −10 điểm). Mọi check tuyệt đối vẫn đạt: JSON vẫn hợp lệ, không lỗi tool, latency và cost không đổi.
  Chỉ check **so với baseline** (`score_drop` 8.3 điểm > 2 điểm) bắt được regression. Đây đúng là kiểu thay đổi
  "đổi temperature lúc 23h" trong tình huống của đề.
