import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import duckdb
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.harness import ci_matrix
from lib.io import read_jsonl, read_yaml, write_json
from lib.paths import CONTRACTS, FIXTURES, RESULTS, ROOT, SCHEMAS


def run(out):
    """Nhận thư mục đích cho JUnit và JSON parity.
    Trả danh sách kết quả DCC và core theo ca, đồng thời ghi out/dcc_parity.json dạng
    {"cases": [{"case", "core", "breaking_exit", "ci_exit", ...}], "explanation": "..."}.
    Báo lỗi rõ nếu thiếu CLI. Ghi kết quả CLI kể cả khi phát hiện breaking.
    Ghi 3 ca đối chiếu cho 1 minor và 2 major.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s38–s44.
    """
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    binary = shutil.which("datacontract")
    if binary:
        command = [binary]
    elif shutil.which("uvx"):
        command = ["uvx", "--python", sys.executable, "--from",
                   "datacontract-cli[duckdb]==1.2.12", "datacontract"]
    else:
        raise RuntimeError("Cần datacontract-cli 1.2.12 hoặc uvx để chạy S2")
    core = ci_matrix(out / "core")
    rows = read_jsonl(FIXTURES / "cp3/orders_v2.jsonl")
    cases = []
    with TemporaryDirectory(prefix="day20-dcc-") as folder:
        folder = Path(folder)
        for name, candidate in (("minor_rename", "minor_rename"),
                                ("major_unapproved", "major"), ("major_approved", "major")):
            original = FIXTURES / "cp3" / f"{candidate}.odcs.yaml"
            document = read_yaml(original)
            database = folder / f"{name}.duckdb"
            columns = document["schema"][0]["properties"]
            types = {"string": "VARCHAR", "varchar": "VARCHAR", "integer": "INTEGER",
                     "int": "INTEGER", "bigint": "BIGINT", "boolean": "BOOLEAN"}
            projection = ", ".join(f'"{column["name"]}" {types[column["logicalType"]]}' for column in columns)
            with duckdb.connect(str(database), config={"storage_compatibility_version": "v1.4.0"}) as con:
                con.execute(f"CREATE TABLE orders ({projection})")
                placeholders = ", ".join("?" for _ in columns)
                con.executemany(f"INSERT INTO orders VALUES ({placeholders})",
                                [[row.get(column["name"]) for column in columns] for row in rows])
            document["servers"] = [{"server": "lab", "type": "duckdb", "database": str(database)}]
            proposed = folder / f"{name}.odcs.yaml"
            proposed.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
            breaking = subprocess.run(command + ["breaking", str(CONTRACTS / "orders.odcs.yaml"),
                                                 str(original), "--no-inline-references"],
                                      capture_output=True, text=True, timeout=120)
            junit = out / f"{name}.xml"
            ci = subprocess.run(command + ["ci", str(proposed), "--server", "lab", "--json-schema",
                                           str(SCHEMAS / "odcs-3.2.0.json"), "--output-format", "junit",
                                           "--output", str(junit), "--no-inline-references"],
                                capture_output=True, text=True, timeout=120)
            (out / f"{name}.breaking.txt").write_text(breaking.stdout + breaking.stderr, encoding="utf-8")
            (out / f"{name}.ci.txt").write_text(ci.stdout + ci.stderr, encoding="utf-8")
            cases.append({"case": name, "core": core[name].decision,
                          "core_reason": core[name].reason, "breaking_exit": breaking.returncode,
                          "ci_exit": ci.returncode, "junit": junit.name})
            if breaking.returncode not in (0, 1) or ci.returncode != 0 or not junit.is_file():
                raise RuntimeError(f"DCC chưa kiểm được ca {name}; xem log trong {out}")
    write_json(out / "dcc_parity.json", {
        "cases": cases,
        "explanation": "DCC kiểm thay đổi cấu trúc và dữ liệu theo hợp đồng; cổng core còn kiểm "
                       "mức tăng phiên bản, phê duyệt đúng candidate và migration của consumer.",
    })
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chạy so chéo datacontract-cli")
    parser.add_argument("--out", type=Path, default=RESULTS / "stretch")
    run(parser.parse_args().out)
