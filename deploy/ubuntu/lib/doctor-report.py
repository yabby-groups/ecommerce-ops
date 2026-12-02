"""Serialize the same observations used by the Ubuntu text doctor."""
import json
import sys
from pathlib import Path

states = {"PASS", "WARN", "FAIL", "UNKNOWN", "WAITING_FOR_HUMAN", "WAITING_FOR_DESKTOP"}
checks = []
for line in Path(sys.argv[1]).read_text().splitlines():
    state, _, evidence = line.partition(" ")
    if state == "BLOCKED":
        state = "FAIL"
    if state not in states:
        state, evidence = "UNKNOWN", line
    checks.append({"state": state, "evidence": evidence})
print(json.dumps({"checks": checks}, ensure_ascii=False, indent=2))
