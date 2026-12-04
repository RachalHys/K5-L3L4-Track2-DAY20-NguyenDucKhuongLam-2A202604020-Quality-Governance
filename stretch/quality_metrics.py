"""S13: xuất kết quả chất lượng thành metric Prometheus (Track 5 / Module 6: Prometheus + Grafana).

Job batch không sống đủ lâu để Prometheus scrape, nên mẫu chuẩn là đẩy lên Pushgateway
rồi Prometheus scrape Pushgateway với honor_labels: true. Bài này viết định dạng text exposition
bằng tay để hiểu nó; khi làm thật có thể dùng prometheus-client (CollectorRegistry + push_to_gateway).
"""

from math import isfinite
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from lib.clock import parse_utc

ACTION_LEVEL = {"PASS": 0, "WARN": 1, "QUARANTINE": 2, "HOLD": 3}


def render_metrics(rules: list, batch_action: str, finished_at: str) -> str:
    """Nhận kết quả luật [{"rule_id", "dimension", "pass_rate" (0–100 hoặc None), "eligible_count"}],
    hành động của batch (PASS/WARN/QUARANTINE/HOLD) và mốc kết thúc UTC "...Z".
    Trả văn bản text exposition 0.0.4, mỗi họ metric có dòng # HELP và # TYPE gauge:
    - n20_quality_rule_pass_ratio{dimension,rule_id}: pass_rate / 100, làm tròn 4 chữ số.
      Luật có pass_rate None (không có hàng đủ điều kiện) thì bỏ qua, không phát NaN.
    - n20_quality_rule_eligible_rows{dimension,rule_id}: eligible_count (mọi luật).
    - n20_quality_batch_action_level: theo ACTION_LEVEL.
    - n20_quality_last_success_timestamp_seconds: epoch giây của finished_at, chỉ khi batch PASS hoặc WARN.
    Nhãn sắp theo tên; giá trị nhãn thoát \\ thành \\\\, " thành \\" và xuống dòng thành \\n.
    Mẫu trong cùng họ sắp theo rule_id. Văn bản kết thúc bằng một ký tự xuống dòng.
    """
    def labels(row):
        def escape(value):
            return str(value).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        return '{' + ','.join(f'{key}="{escape(row[key])}"' for key in ["dimension", "rule_id"]) + '}'

    ordered = sorted(rules, key=lambda row: row["rule_id"])
    ratios, eligible = [], []
    for row in ordered:
        count = row["eligible_count"]
        if not isfinite(count) or count < 0:
            raise ValueError("Số hàng đủ điều kiện không hợp lệ")
        eligible.append(f'n20_quality_rule_eligible_rows{labels(row)} {count}')
        rate = row["pass_rate"]
        if rate is not None:
            if not isfinite(rate) or not 0 <= rate <= 100:
                raise ValueError("Tỷ lệ đạt phải hữu hạn trong [0, 100]")
            ratios.append(f'n20_quality_rule_pass_ratio{labels(row)} {round(rate / 100, 4)}')
    families = [
        ("n20_quality_rule_pass_ratio", "Fraction of eligible units passing each rule.", ratios),
        ("n20_quality_rule_eligible_rows", "Eligible units measured by each rule.", eligible),
        ("n20_quality_batch_action_level", "Batch action severity.",
         [f'n20_quality_batch_action_level {ACTION_LEVEL[batch_action]}']),
    ]
    if batch_action in {"PASS", "WARN"}:
        name = "n20_quality_last_success_timestamp_seconds"
        families.append((name, "Unix timestamp of the last successful batch.",
                         [f'{name} {parse_utc(finished_at).timestamp()}']))
    lines = []
    for name, description, samples in families:
        lines.extend([f"# HELP {name} {description}", f"# TYPE {name} gauge", *samples])
    return "\n".join(lines) + "\n"


def push_metrics(text: str, gateway_url: str, job: str = "n20_quality") -> int:
    """Tùy chọn, cần Pushgateway (compose profile obs). Gửi PUT {gateway_url}/metrics/job/{job}
    với Content-Type "text/plain; version=0.0.4". Trả mã HTTP. Chỉ chạy với địa chỉ 127.0.0.1.
    """
    parsed = urlsplit(gateway_url)
    if parsed.hostname != "127.0.0.1" or parsed.scheme not in {"http", "https"}:
        raise ValueError("Chỉ gửi metric đến Pushgateway cục bộ 127.0.0.1")
    url = gateway_url.rstrip("/") + "/metrics/job/" + quote(job, safe="")
    request = Request(url, data=text.encode("utf-8"), method="PUT",
                      headers={"Content-Type": "text/plain; version=0.0.4"})
    with urlopen(request, timeout=10) as response:
        return response.status
