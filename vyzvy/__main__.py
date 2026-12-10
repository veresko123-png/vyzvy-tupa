import json
import sys
from dataclasses import asdict
from datetime import date
from pathlib import Path

from .core import WARN_AFTER, Call, page, visible
from .sources import SOURCES, describe
from .triage import rate


def run(sources, state_path, site_dir, today, triage=False):
    now = today.isoformat()
    state = (json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists()
             else {"start": now, "seen": {}, "calls": {}, "fail": {}})
    calls, warnings = [], []
    for name, source in sources.items():
        try:
            found = source()
            if not found:
                raise ValueError("zdroj nevrátil žiadnu položku")
            state["calls"][name] = [
                {**asdict(c), "deadline": c.deadline and c.deadline.isoformat()} for c in found]
            state["fail"].pop(name, None)
        except Exception as error:
            print(f"{name}: {error!r}", file=sys.stderr)
            fail = state["fail"].setdefault(name, {"count": 0, "date": ""})
            if fail["date"] != now:
                fail.update(count=fail["count"] + 1, date=now)
            if fail["count"] >= WARN_AFTER:
                warnings.append(name)
        calls += [Call(**{**c, "deadline": c["deadline"] and date.fromisoformat(c["deadline"])})
                  for c in state["calls"].get(name, [])]
    calls = visible(calls, today)
    for c in calls:
        state["seen"].setdefault(c.id, now)
    ratings = state.setdefault("ratings", {})
    if triage:
        for c in calls:
            if c.id not in ratings and not c.about:
                c.about = describe(c.url)
        rate(calls, ratings)
    site_dir.mkdir(parents=True, exist_ok=True)
    (site_dir / "index.html").write_text(
        page(calls, state["seen"], state["start"], today, warnings, ratings), encoding="utf-8")
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"výziev na stránke: {len(calls)}")


if __name__ == "__main__":
    run(SOURCES, Path("state.json"), Path("site"), date.today(), "--triage" in sys.argv)
