import argparse
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.contracts import load_contract
from lib.io import canonical, read_json, read_jsonl, write_json, write_text
from lib.llm import draft
from lib.paths import CONTRACTS, DATA, RESULTS, SCHEMAS
from stretch.draft_review import review


def run(out):
    """Nhận thư mục results cần ghi bản nháp, đối chiếu và usage.
    Trả danh sách vấn đề từ bản nháp so với hợp đồng chuẩn.
    Xử lý YAML sai hoặc YAML bọc trong code fence. Mặc định mock.
    Mẫu tối đa 50 lần nhận cho bản nháp mock có 4 sai lệch.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và B-M1 s97.
    """
    fields = ("order_id", "status", "amount_vnd", "currency")
    sample = [{field: row.get("after", {}).get(field) for field in fields}
              for row in read_jsonl(DATA / "integration/order_events.jsonl")[:50]]
    messages = [
        {"role": "system", "content": "Soạn bản nháp hợp đồng ODCS 3.2.0 dạng YAML từ mẫu tổng hợp. "
         "Khai báo schema, required, enum, primary key và classification; không tự duyệt hợp đồng."},
        {"role": "user", "content": canonical(sample)},
    ]
    text = draft(messages, out).strip()
    if text.startswith("```") and text.endswith("```"):
        text = "\n".join(text.splitlines()[1:-1])
    write_text(out / "draft.odcs.yaml", text + "\n")
    try:
        document = yaml.safe_load(text)
        validator = Draft202012Validator(read_json(SCHEMAS / "odcs-subset-3.2.0.json"))
        if not validator.is_valid(document):
            issues = ["INVALID_DRAFT"]
        else:
            issues = review(document, load_contract(CONTRACTS / "orders.odcs.yaml"),
                            load_contract(CONTRACTS / "customers.odcs.yaml"))
    except (yaml.YAMLError, KeyError, TypeError):
        issues = ["INVALID_DRAFT"]
    write_json(out / "draft_review.json", {"issues": issues, "sample_count": len(sample),
                                           "sample_fields": fields})
    return issues


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="So bản nháp ODCS với hợp đồng chuẩn")
    parser.add_argument("--out", type=Path, default=RESULTS)
    print("\n".join(run(parser.parse_args().out)))
