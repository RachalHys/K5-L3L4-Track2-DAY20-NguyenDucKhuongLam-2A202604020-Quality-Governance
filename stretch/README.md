# Phần mở rộng

Các phần S1–S14 đã có phần triển khai trong khung của đề. Bảng dưới phân biệt kết quả đã kiểm với phần cần dịch vụ ngoài.

| Phần | Kết quả và bằng chứng |
|---|---|
| S1 · GX | Checkpoint phát hiện hàng thiếu, sai miền và trùng khóa ghép. |
| S2 · DCC | Ba ca đều được báo breaking và qua kiểm dữ liệu; core vẫn trả BLOCK, BLOCK, PASS theo phê duyệt. [Đối chiếu](../results/stretch/dcc_parity.json). |
| S3 · OPA | Sáu policy test đạt; 20 input cho kết quả khớp PDP Python. [Log OPA](../results/checks/opa.txt). |
| S4 · Marquez | Chạy Marquez 0.51.1 thật, nhận đủ 8 mã HTTP 201; bốn run ID và quan hệ giữa các dataset khớp sự kiện full. [Job đã nhận](../results/stretch/marquez_jobs.json), [đối chiếu](../results/stretch/marquez_verification.json), [log S4](../results/checks/s4.txt). |
| S5 · Nháp hợp đồng | Mock tìm đủ bốn sai lệch, dùng tối đa 50 mẫu đã lọc trường và có một lượt 0 USD. [Rà soát](../results/draft_review.json), [usage](../results/llm_usage.jsonl). |
| S6–S10 | Kiểm tín hiệu quan sát, leakage, kế hoạch xóa, đơn vị đo và RACI. [Quan sát](../results/stretch/s6-s14-observations.json), [kế hoạch xóa](../results/stretch/erasure_plan.json). |
| S11 · Airflow | Mô phỏng 10 event khi thành công, 8 khi task lỗi; schema và parent/root được kiểm. [Sự kiện](../results/stretch/airflow_events.jsonl). |
| S12 · MLflow | Ghim dataset input và tag snapshot; kiểm round-trip thực tế với backend sqlite. |
| S13 · Prometheus | Xuất và parse đúng text exposition. [Metric](../results/stretch/quality.prom); chưa chạy Pushgateway thật. |
| S14 · Retention | Kiểm hạn lưu, legal hold và hạn phản hồi/thực hiện yêu cầu theo mô hình của đề. |

Bộ test chính đạt 114 test; hai test dịch vụ ngoài không được chọn trong lượt đó. S2 và S4 được chạy riêng, mỗi phần đạt một test. [Log tổng kiểm](../results/checks/test.txt), [log S2](../results/checks/s2.txt), [log S4](../results/checks/s4.txt).

Ở S4, giao diện web trả HTTP 200 nhưng truy vấn đồ thị theo tên chưa xử lý đúng namespace URN của lab và trả 404. Vì vậy, quan hệ được đối chiếu qua input/output của từng job đã lưu trong Marquez; cả ba đường dataset trong đồ thị full đều khớp.

## Chạy lại

Từ thư mục gốc, dùng Python trong môi trường của lab. OPA cài theo [hướng dẫn S3](../docs/STRETCH.md#s3--kiểm-binary-opa) và đặt `LAB_OPA_BIN` tới binary đã kiểm checksum.

```bash
uvx --from uv==0.13.10 uv sync --locked --extra gx --extra obs
.venv/bin/python run.py test
.venv/bin/python stretch/dcc_parity.py
.venv/bin/python stretch/draft_contract.py
.venv/bin/python stretch/erasure.py
```

Lượt gọi nháp mới sẽ thêm usage; để giữ nguyên bằng chứng cũ, dùng `--out` với thư mục riêng khi chạy lại. DCC tự gọi phiên bản 1.2.12 qua uvx nếu chưa có CLI riêng. Kiểm tra bằng `"$LAB_OPA_BIN" test policy/` và các lệnh trong [hướng dẫn stretch](../docs/STRETCH.md).

<details>
<summary>Tái tạo quan sát S6–S14, sự kiện mô phỏng và metric</summary>

Đoạn lệnh dùng fixture công khai cùng hai hàng tổng hợp minh họa leakage. Sự kiện Airflow là mô phỏng; bản ghi MLflow trong JSON là fixture, còn round-trip sqlite được kiểm trong bộ test.

```bash
.venv/bin/python - <<'PY'
from pathlib import Path

from lib.io import read_json, write_json, write_jsonl, write_text
from stretch import escalation, orchestrated_lineage, quality_metrics, retention
from stretch import training_gate, training_lineage, unit_drift, volume

fixtures, out = Path('tests/fixtures'), Path('results/stretch')
signals = read_json(fixtures / 's6/signals.json')
units = read_json(fixtures / 's9/contracts.json')
charter = read_json(fixtures / 's10/charter.json')
dag = read_json(fixtures / 's11/dag.json')
training = read_json(fixtures / 's12/training.json')
quality = read_json(fixtures / 's13/quality.json')
privacy = read_json(fixtures / 's14/retention.json')
cutoff = '2026-12-03T02:00:00Z'
rows = [dict(order_id='O-1', feature_id='late', split='train', prediction_at=cutoff,
             available_at='2026-12-03T02:00:01Z'),
        dict(order_id='O-1', feature_id='ok', split='test', prediction_at=cutoff, available_at=cutoff)]
events = orchestrated_lineage.dag_run_events(dag['dag_id'], dag['logical_date'], dag['tasks'])
failed = orchestrated_lineage.dag_run_events(dag['dag_id'], dag['logical_date'], dag['tasks'], 'publish_gold')
write_jsonl(out / 'airflow_events.jsonl', events)
write_jsonl(out / 'airflow_failed_events.jsonl', failed)
write_text(out / 'quality.prom', quality_metrics.render_metrics(quality['rules'], 'WARN', quality['finished_at']))
write_json(out / 's6-s14-observations.json', {
    'S6': {
        'volume': volume.volume_check(signals['volume']['normal'], signals['volume']['observed']),
        'freshness': volume.freshness_check(**signals['freshness']),
        'baseline': volume.baseline_band(signals['volume']['history'], signals['volume']['observed']),
        'distribution': volume.distribution_check(signals['distribution']['history'], signals['distribution']['observed']),
        'slo': volume.slo_check(**signals['slo']),
    },
    'S7': training_gate.check_training(rows),
    'S9': {'contract': unit_drift.classify_unit_change(units['base'], units['candidate']),
           'runtime': unit_drift.unit_drift_check(units['baseline_values'], units['observed_values'])},
    'S10': {'raci': escalation.validate_raci(charter['change_raci']),
            'incident': escalation.escalation_decision(charter['incident'], charter)},
    'S11': {'events': len(events), 'failed_events': len(failed),
            'graph': orchestrated_lineage.derive_task_graph(events)},
    'S12': {'fixture_record': training_lineage.training_run_record(training['gate_publish'], training['snapshot'], training['params']),
            'hold': training_lineage.training_run_record(training['gate_hold'], training['snapshot'], training['params'])},
    'S14': {'retention_days': retention.contract_retention_days(privacy['contract']),
            'plan': retention.retention_plan(privacy['assets'], privacy['now']),
            'dsar': retention.dsar_deadlines('delete', '2026-12-30T09:00:00Z', privacy['holidays'])},
})
print('S6–S14 fixture observations, DAG events and metric text generated.')
PY
```

</details>

Khi đối chiếu căn cứ lưu giữ, nội dung về thời gian phù hợp mục đích nằm ở Điều 3 khoản 3 của [Luật 91/2025/QH15](https://congbao.cdnchinhphu.vn/CongBaoCP/VanBan/2025/6/45578/57730-1-2025971-97291-2025-qh15.pdf#page=2). Phần triển khai dùng đơn vị và cách tính ngày giản lược của lab; không thay thế đánh giá cho hệ thống vận hành thật.
