# Báo cáo sự cố CP5 — hotfix v3 của đồng nghiệp (2026-12-12)

## Timeline (giờ GMT+7, lấy từ log và `release/audit_log.jsonl`)

| Giờ | Sự kiện | Release id / bằng chứng |
|---|---|---|
| 23:39 | `make-fault` sinh `release/bundles/v3-hotfix.yaml` từ production v2. Commit message: "Giảm chi phí output token theo yêu cầu tài chính". Digest `sha256:cc5b09b9facebe0a` | `cp5-make-fault-diff-ci.txt` |
| 23:39 | Mở PR #2 thêm v3-hotfix → check `eval-gate` **đỏ** (job `gate` FAIL). Không merge | https://github.com/Do-Duan/K5-Track2-DAY26-DoDucDuan-2A202603590-LLMOps-AgentOps-Release-Observability/pull/2 |
| 23:40:14 | `release` → gate FAIL → **blocked**, production vẫn là v2 | `rel-de8bb4da0e`, `cp5-release-blocked.txt` |
| 23:40:42 | Sales ép lên: override `emergency-promotion-v1`, ticket `INC-2612` → **override-promoted**, production = v3 | `rel-27487dc5fc`, `cp5-release-override.txt` |
| 23:40:50 | `eval --label production`: production v3 có score 0%, json_valid 0% → phát hiện regression trên Langfuse (version `v3-cc5b09b9`) | `eval-main-188a7c1e`, `cp5-eval-production-after-override.txt` |
| 23:41:01 | `rollback --to-version 2` → **rolled-back**, production = v2 | `rel-d209a88c37`, `cp5-rollback.txt` |

Production bị lỗi khoảng 19 giây (từ 23:40:42 tới 23:41:01, trong môi trường lab).

## Thay đổi trong hotfix (`diff` với v2)

```
Trường pinned khác nhau: ['params']
  - {"temperature": 0.2, "max_tokens": 256}
  + {"temperature": 0.2, "max_tokens": 40}
```
Prompt, model và tool schema giữ nguyên. Chỉ có `max_tokens` giảm từ 256 xuống 40.

## Nguyên nhân gốc và chuỗi bằng chứng

1. **Trường bị đổi:** `params.max_tokens` 256 → 40, nhằm "giảm chi phí output token".
2. **Biểu hiện trong trace:** ở lần chạy v2 cùng release, output JSON cần 54–63 token (category, priority, escalate cộng summary 70 ký tự).
   Với giới hạn 40 token, **cả 20/20 ticket** có `finish_reason = length`, output usage = 40 token, và output bị cắt giữa
   trường `summary`, nên JSON không đóng được ngoặc → không parse được.
   - T013, trace `da69f412bded6fceab14435a83825a73` (lần blocked) / `e9549d1ae4081b3d4bb94adf46c0d68d` (production sau override):
     output dừng ở `"summary": "[hang_hong/P1] Đơn LX636102: màn hình 27 inch ` (thiếu `"}`), finish_reason `length`, usage output 40.
   - T030, trace `0e423d3d6ceef77c788d65ace0d2a376` (production sau override): output dừng ở `... Nhận màn hình 27 inch sáng nay `, finish_reason `length`.
   - T008, trace `5601ac9e78cdaae0e2d217134c6a9990` (lần blocked) / `aa389757d91fa53f7e79b2284ac6b26c` (production): bị cắt tương tự.
   Lưu ý: phần đầu output vẫn đúng (category/priority/escalate), nhưng hệ thống phía sau không đọc được JSON hỏng,
   nên mọi field đều bị tính sai.
3. **Check gate hỏng** (`rel-de8bb4da0e-gate.json`):

| Check | Giá trị | Ngưỡng | Kết quả |
|---|---:|---|---|
| json_valid_rate | 0.0000 | ≥ 0.95 | **FAIL** |
| tool_error_rate | 0.0000 | ≤ 0.05 | OK |
| score_drop | 0.9000 (90.0% → 0.0%) | ≤ 0.02 | **FAIL** |
| p95_latency_ratio | 0.8920 (1167 → 1041 ms) | ≤ 1.3 | OK |
| cost_ratio | 0.8774 ($0.000106 → $0.000093) | ≤ 2.0 | OK |

Cost và latency đều **giảm**: nếu chỉ nhìn dashboard chi phí, hotfix trông như một cải tiến.

## Nếu policy chỉ có ngưỡng tuyệt đối

**Có, lỗi này vẫn bị bắt**, nhờ `json_valid_rate` = 0.00 < 0.95. Đây là lỗi "vỡ hẳn" (JSON hỏng 100%), nên ngưỡng tuyệt đối đủ.
Ngược lại, lỗi temperature ở CP3 (`scratch/v1-temp.yaml`, score 78.3% → 70.0%, json_valid vẫn 100%) chỉ bị check tương đối
`score_drop` bắt, mọi ngưỡng tuyệt đối đều đạt. Vì vậy cần cả hai loại check. Ngoài ra, nếu đồng nghiệp chọn `max_tokens`
vừa đủ để chỉ một phần ticket (summary dài) bị cắt, json_valid có thể vẫn ≥ 0.95 trong khi score tụt vài điểm.
Khi đó chỉ `score_drop` so với baseline mới bắt được.

## Override

- Tên `emergency-promotion-v1` (nằm trong `allowed_overrides` của policy), ticket `INC-2612`.
- Reason: "Sales ép phát hành hotfix giảm chi phí output token ngay tối nay dù gate FAIL (json_valid 0%, score_drop 0.90);
  chấp nhận rủi ro tạm thời, theo dõi production và rollback về v2 nếu có regression".
- Dòng audit `override-promoted` ghi đủ gate decision FAIL, reason, ticket, actor và evidence.

**Nên kiểm soát override thế nào:**
- Chỉ cho các đường override có tên trong policy (đã có), bắt buộc reason và ticket (đã có, code chặn reason/ticket rỗng).
- Thêm người duyệt thứ hai (two-person rule), không để chính người đẩy hotfix tự override.
- Override có thời hạn: tự rollback hoặc tự tạo cảnh báo nếu production eval sau override tụt quá ngưỡng.
- Không cho override khi check an toàn cứng hỏng (ví dụ json_valid < 0.5), vì khi đó dịch vụ coi như ngừng hoạt động.
- Review định kỳ mọi dòng `override-promoted` trong audit log.

## Rollback

- Lệnh: `python src/run.py rollback --to-version 2 --reason "..." --ticket INC-2612`
- Thời gian: lệnh chạy hết **4.9 giây**, phần lớn là khởi động Python và mirror nhãn sang Langfuse. Thao tác thật chỉ là
  dời nhãn `production` trong registry. Từ lúc phát hiện regression tới lúc production về v2 mất khoảng 11 giây.
- Cần: số version đích (v2, biết nhờ registry bất biến có digest), reason và ticket. Không cần build, không chạy eval,
  không deploy lại.
- Vì sao nhanh hơn rollback code: version là bất biến và đã được kiểm chứng (v2 có digest `sha256:a6a88b7822dd7775`, đã PASS gate),
  nên rollback chỉ là đổi con trỏ nhãn. Rollback code cần revert commit, chờ CI, build và deploy lại, và có thể kéo theo
  thay đổi khác không liên quan.

## Phòng ngừa

1. **Bật branch protection cho `main`, bắt buộc check `eval-gate`.** Hiện PR #2 đỏ nhưng GitHub vẫn báo
   `MERGEABLE` (merge state `UNSTABLE`), tức là vẫn có thể bấm merge.
2. Thêm check `truncation_rate` (tỉ lệ `finish_reason = length`) vào policy, ví dụ ≤ 0.01, để báo đúng nguyên nhân
   thay vì chỉ thấy JSON hỏng.
3. Kiểm tra cấu hình tĩnh trong CI: `max_tokens` phải ≥ độ dài output lớn nhất quan sát ở baseline × hệ số an toàn.
4. Muốn giảm chi phí thì giảm độ dài `summary` trong prompt (giảm token thật sự cần), không cắt `max_tokens`.
   Thay đổi đó vẫn phải đi qua gate như mọi bundle.
5. Quy trình: không phát hành sau 23h nếu không có người trực. Override cần người duyệt thứ hai. Sau override luôn chạy
   eval production ngay (như bước 6).
