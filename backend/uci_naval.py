"""UCI Naval Propulsion Plants 数据集适配器。"""

from __future__ import annotations

import threading
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "uci_naval_propulsion.txt"

FEATURES = [
    ("lever-position", "操纵杆位置", ""),
    ("ship-speed", "航速", "kn"),
    ("gt-torque", "燃气轮机轴扭矩", "kN·m"),
    ("gt-rpm", "燃气轮机转速", "rpm"),
    ("gg-rpm", "燃气发生器转速", "rpm"),
    ("starboard-torque", "右舷螺旋桨扭矩", "kN"),
    ("port-torque", "左舷螺旋桨扭矩", "kN"),
    ("hp-turbine-exit-temp", "高压涡轮出口温度", "°C"),
    ("compressor-inlet-temp", "压气机进口温度", "°C"),
    ("compressor-outlet-temp", "压气机出口温度", "°C"),
    ("hp-turbine-exit-pressure", "高压涡轮出口压力", "bar"),
    ("compressor-inlet-pressure", "压气机进口压力", "bar"),
    ("compressor-outlet-pressure", "压气机出口压力", "bar"),
    ("exhaust-pressure", "排气压力", "bar"),
    ("turbine-injection-control", "涡轮喷射控制", "%"),
    ("fuel-flow", "燃油流量", "kg/s"),
    ("compressor-decay", "压气机性能衰减系数", ""),
    ("turbine-decay", "涡轮性能衰减系数", ""),
]

_lock = threading.Lock()
_records: list[list[float]] = []
_index = 0


def _load() -> list[list[float]]:
    records = []
    for line in DATA_FILE.read_text(encoding="utf-8").splitlines():
        values = line.split()
        if len(values) != 18:
            continue
        try:
            records.append([float(value) for value in values])
        except ValueError:
            continue
    return records


def _status(feature_id: str, value: float) -> str:
    if feature_id in {"compressor-decay", "turbine-decay"}:
        if value < 0.95:
            return "danger"
        if value < 0.98:
            return "warning"
    return "normal"


def _ranges(records: list[list[float]]) -> dict:
    ranges = {}
    for index, (feature_id, _, _) in enumerate(FEATURES):
        values = [record[index] for record in records]
        ranges[feature_id] = (min(values), max(values), values[0])
    return ranges


def next_snapshot() -> dict:
    global _index
    with _lock:
        records = _load() if not _records else _records
        if not records:
            raise RuntimeError("UCI 数据为空")
        record = records[_index % len(records)]
        _index += 1
        ranges = _ranges(records)
        metrics = []
        for index, (feature_id, name, unit) in enumerate(FEATURES):
            value = round(record[index], 4)
            low, high, baseline = ranges[feature_id]
            metrics.append(
                {
                    "id": feature_id,
                    "name": name,
                    "unit": unit,
                    "value": value,
                    "min": round(low, 4),
                    "max": round(high, 4),
                    "baseline": round(baseline, 4),
                    "status": _status(feature_id, value),
                    "trend": "stable",
                }
            )
        return {
            "vessel": "UCI Naval Propulsion Plant",
            "source": "uci-naval-propulsion",
            "generated_at": f"sample-{_index % len(records)}",
            "metrics": metrics,
        }


def count() -> int:
    global _records
    if not _records:
        _records = _load()
    return len(_records)
