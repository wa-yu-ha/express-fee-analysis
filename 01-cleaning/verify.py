"""从仓库根目录运行。用 SQLite 汇总费用分，独立检查两套结果及原始行去向。"""
import csv
import sqlite3
import subprocess
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def verify(policy, folder, source):
    subprocess.run([sys.executable, "01-cleaning/clean.py", "--policy", policy,
                    "--out", str(folder)], check=True)
    rows = read(folder / "cleaned.csv")
    audit = read(folder / "exceptions.csv")
    samples = read(folder / "samples.csv")
    kept = {int(r["source_row"]) for r in rows}
    removed = {int(r["source_row"]) for r in audit if r["action"] == "隔离"}
    assert kept.isdisjoint(removed) and kept | removed == set(range(2, len(source)+2))
    assert len(kept) == len(rows) == len({r["id"] for r in rows})
    for r in rows + audit + samples:
        original = source[int(r["source_row"])-2]
        assert original["id"] == r["id"]
        if "action" in r:
            assert all(original[k] == r[k] for k in original)
    assert sorted(Counter(r["category"] for r in samples).values()) == [5]*6
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE fees(cents INTEGER, high INTEGER)")
        db.executemany("INSERT INTO fees VALUES (?, ?)",
                       [(int(Decimal(r["amount"])*100), int(r["is_outlier"])) for r in rows])
        metrics = db.execute("SELECT count(*), sum(cents), sum(high) FROM fees").fetchone()
    return rows, metrics


if __name__ == "__main__":
    source = read("data/raw/10_快递费用统计系统.csv")
    with TemporaryDirectory() as temp:
        keep, a = verify("keep", Path(temp)/"keep", source)
        drop, b = verify("drop", Path(temp)/"drop", source)
        assert [r for r in keep if r["is_outlier"] == "0"] == drop
        assert (a, b) == ((5853, 13650670, 33), (5820, 12495670, 0))
        for f in (Path(temp)/"keep").iterdir():
            assert f.read_bytes() == (Path("01-cleaning/results")/f.name).read_bytes()
        print("通过：原始行全覆盖，编号唯一，原值追溯，每类五条抽查，重复运行逐字节相同。")
        print("SQLite 复核（行数、总费用分、高额数）：", a, b)
