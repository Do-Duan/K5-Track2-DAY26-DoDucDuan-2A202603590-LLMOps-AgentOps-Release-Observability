# Ghi chú bằng chứng CP4 — Candidate v2 và phát hành (2026-12-12)

## Thiết kế v2 (`release/bundles/v2.yaml`, digest `sha256:a6a88b7822dd7775`)

Điểm yếu tìm thấy ở CP2: escalate 65% (7/20 sai: 5 ca escalate thừa với sự cố thường, 2 ca bỏ sót hàng hỏng giá trị cao).

Chỉ đổi `prompt`; model `logix-mini`, temperature 0.2, max_tokens 256 và tool schema giữ nguyên như v1.
1. **Luật escalate:** escalate = true khi và chỉ khi là sự cố nghiêm trọng (hàng hỏng từ 5.000.000đ, trễ từ 7 ngày,
   khách VIP bị trễ từ 5 ngày hoặc nhận hàng hỏng, khách dọa khiếu nại công khai). Nêu rõ trường hợp KHÔNG escalate:
   hoàn tiền chậm, giao nhầm địa chỉ thông thường, trễ dưới 5 ngày, câu hỏi; khách VIP một mình không đủ.
2. **Luật priority** P1/P2/P3, mỗi mức một dòng định nghĩa.
3. **Một ví dụ** cho một ca escalate (hàng vỡ 11.5tr) và một ca không escalate (giao nhầm địa chỉ).

## Đóng góp của từng thay đổi (thử bằng `ci`, không ghi report)

| Biến thể | score | cat | pri | esc | p95 | cost/item |
|---|---:|---:|---:|---:|---:|---:|
| v1 (baseline) | 78.3% | 90% | 80% | 65% | 1057 ms | $0.000065 |
| v1 + chỉ luật escalate | 86.7% | 90% | 80% | **90%** | 1100 ms | $0.000081 |
| + luật priority (chưa có ví dụ) | 88.3% | 90% | 85% | 90% | 1132 ms | $0.000092 |
| **v2 = + ví dụ** | **90.0%** | 90% | **90%** | 90% | 1167 ms | $0.000106 |

Luật escalate là thay đổi chính: escalate +25 điểm. Luật priority và ví dụ mỗi cái thêm 5 điểm cho priority.

Ticket đổi kết quả v1 → v2 (cùng lần release `rel-cf7f4c01ec`): escalate đúng thêm ở T019, T025, T030, T054, T056;
priority đúng thêm ở T025, T041. Vẫn còn escalate thừa ở T008 và T024.

## Đánh đổi cost / latency (so với policy gate-v1)

- p95 latency: 1057 → 1167 ms, **ratio 1.10** (giới hạn 1.3) → còn dư khoảng 20% headroom.
- cost/item: $0.000065 → $0.000106, **ratio 1.63** (giới hạn 2.0). Prompt dài hơn nên tốn thêm token input.
  Đây là đánh đổi lớn nhất: nếu prompt dài thêm khoảng 40% nữa sẽ chạm ngưỡng cost.

## Phát hành

| Bước | Release id | Gate | Action | Evidence |
|---|---|---|---|---|
| `release --judge-timeout 0.3` | `rel-5739e17b91` | INCONCLUSIVE (judge_coverage 0.55 < 0.9 ở cả baseline và candidate) | **paused**, production vẫn v1 | `cp4-release-paused.txt`, `submission/reports/rel-5739e17b91-*.json` |
| `release` | `rel-cf7f4c01ec` | PASS (5/5 check) | **promoted**, production → v2 | `cp4-release-promoted.txt`, `submission/reports/rel-cf7f4c01ec-*.json` |

Lần paused: dù candidate trông tốt hơn trên 11 ticket đã chấm (90.9% so với 84.8%), gate vẫn không cho đi vì chưa đủ bằng chứng.

## So sánh trace v1 và v2 trên cùng ticket (lần release `rel-cf7f4c01ec`)

| Ticket | v1 (`v1-417e8368`) | v2 (`cand-a6a88b78`) | Thay đổi |
|---|---|---|---|
| T030 (màn hình vỡ 11.5tr) | `8d574491784837b040ca41f5f0d604c8`, escalate=false (sai) | `c1cae1cca94ba3653ac049a111b95d0c`, escalate=true (đúng) | sửa bỏ sót |
| T056 (trễ 3 ngày) | `04d3ce5d42d8e9d076721b4cfae14bc5`, escalate=true (sai) | `580c4ebf7f1cbfd0bba3322932cb1f39`, escalate=false (đúng) | sửa escalate thừa |

PR: https://github.com/Do-Duan/K5-Track2-DAY26-DoDucDuan-2A202603590-LLMOps-AgentOps-Release-Observability/pull/1 (check `eval-gate` xanh: `cp4-pr-green.png`, merge commit `c96a250`)

Ảnh so trace T030: `cp4-trace-T030-v1.png` (v1, escalate=false) và `cp4-trace-T030-v2.png` (v2, escalate=true).
