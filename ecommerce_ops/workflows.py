import json

from . import platforms
from .local import ROOT


def definitions():
    return json.loads((ROOT / "workflows/business.json").read_text(encoding="utf-8"))


def plan(name, query):
    workflow = definitions().get(name)
    if workflow is None:
        raise ValueError("Unknown business workflow")
    platform = platforms.discover(query)
    if platform["category"] not in workflow["categories"]:
        raise ValueError("Platform category does not match workflow")
    candidates = [*workflow["skills"], "platform-" + platform["id"]]
    skills = [f".agents/skills/{name}/SKILL.md" for name in candidates]
    return workflow | {"platform": platform["id"],
                       "load": [path for path in skills if (ROOT / path).is_file()],
                       "missing": [path for path in skills if not (ROOT / path).is_file()]}
