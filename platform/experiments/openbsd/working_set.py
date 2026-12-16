"""Derive compiler and linker read-ahead lists from one cold split measurement."""
import hashlib
import json
from pathlib import Path
import sys


def partition(record, trace):
    if (record["trial"] != "split" or record["readAhead"] or record.get("error")
            or record["output"] != "Hello, C!" or record["diskPin"] != trace["pin"]):
        raise ValueError("Expected a successful demand split run on the same disk")
    steps = record["steps"]
    if [s["label"] for s in steps[:3]] != ["first-cc", "first-ld", "first"]:
        raise ValueError("Missing stage boundaries")
    order = trace["order"]
    start = record["source"]["chunks"]
    end = start + steps[0]["chunks"]
    stop = end + steps[1]["chunks"]
    if (not 0 < start < end < stop <= len(order) or len(set(order)) != len(order)
            or any(type(i) is not int or i < 0 for i in order)
            or stop + steps[2]["chunks"] != record["first"]["chunks"]):
        raise ValueError("Inconsistent disk trace")
    return {"object": order[start:end], "link": order[end:stop], "build": order[start:stop]}


if __name__ == "__main__":
    result, source, dest = map(Path, sys.argv[1:])
    record, data = json.loads(result.read_text()), source.read_bytes()
    if record["traceHash"] != hashlib.sha256(data).hexdigest():
        raise ValueError("Wrong trace for this measurement")
    trace = json.loads(data)
    for name, indices in partition(record, trace).items():
        with (dest / (name + ".json")).open("x") as f:
            json.dump({"pin": trace["pin"], "order": indices}, f)
        print(name, len(indices))
