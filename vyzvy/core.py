from base64 import b64encode
from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path

NEW_DAYS = 7
WARN_AFTER = 3
NAMES = {
    "itms": "Eurofondy (ITMS21+)",
    "mfsr": "Ministerstvo financií",
    "envirofond": "Environmentálny fond",
    "nsk": "Nitriansky samosprávny kraj",
    "mirri": "MIRRI",
    "mvsr": "Ministerstvo vnútra",
    "mksr": "Ministerstvo kultúry",
    "fpu": "Fond na podporu umenia",
}
GROUPS = (("ano", "Pre vás"), ("mozno", "Možno"), ("nie", "Skôr nie"), ("", "Zatiaľ neposúdené"))
SCRIPT = """
document.querySelectorAll(".filter button").forEach(b=>b.onclick=()=>{
const t=b.dataset.show;
document.querySelectorAll(".filter button").forEach(x=>x.setAttribute("aria-pressed",x===b));
document.querySelectorAll(".card").forEach(c=>c.hidden=t!==""&&c.dataset.topic!==t);
document.querySelectorAll("details").forEach(d=>{d.hidden=!d.querySelector(".card:not([hidden])");d.open=t!==""||d.dataset.open==="1";});
});
"""
ASSETS = Path(__file__).resolve().parent.parent / "assets"
CSS = (ASSETS / "style.css").read_text(encoding="utf-8")
ERB = "data:image/gif;base64," + b64encode((ASSETS / "erb.gif").read_bytes()).decode()
SOON_DAYS = 30


@dataclass
class Call:
    id: str
    source: str
    title: str
    provider: str
    url: str
    deadline: date | None = None
    support: str = ""
    note: str = ""
    about: str = ""


def visible(calls, today):
    ids, titles, out = set(), {}, []
    for c in calls:
        if c.id in ids or (c.deadline and c.deadline < today):
            continue
        key = (c.title.casefold(), c.deadline)
        if c.deadline and titles.setdefault(key, c.source) != c.source:
            continue
        ids.add(c.id)
        out.append(c)
    return out


def days_left(n):
    if n == 0:
        return "končí dnes"
    return f"ešte {n} {'deň' if n == 1 else 'dni' if n < 5 else 'dní'}"


def _is_new(c, seen, start, today):
    first = seen.get(c.id, today.isoformat())
    return first > start and (today - date.fromisoformat(first)).days < NEW_DAYS


def _card(c, seen, start, today, rating):
    badge = '<span class="new">NOVÉ</span>' if _is_new(c, seen, start, today) else ""
    when = ""
    if c.deadline:
        d, left = c.deadline, (c.deadline - today).days
        soon = " soon" if left <= SOON_DAYS else ""
        when = (f'<div class="when{soon}"><b>{d.day}. {d.month}. {d.year}</b>'
                f"<span>{days_left(left)}</span></div>")
    chips = "".join(f'<span class="chip">{escape(x)}</span>' for x in (rating.get("topic"), c.support, c.note) if x)
    why = f'<p class="why">{escape(rating["why"])}</p>' if rating.get("why") else ""
    return (f'<li class="card" data-topic="{escape(rating.get("topic", ""))}"><div class="body"><div class="tags">{badge}'
            f'<span class="src src-{escape(c.source)}">{escape(NAMES.get(c.source, c.source))}</span></div>'
            f'<h3><a href="{escape(c.url)}" rel="noopener">{escape(c.title)}</a></h3>'
            f'<p>{escape(c.provider)}</p>{why}<div class="tags">{chips}</div></div>{when}</li>')


def page(calls, seen, start, today, warnings, ratings=None):
    ratings = ratings or {}
    ordered = sorted(calls, key=lambda c: (c.deadline or date.max, c.title))
    sections, counts = "", {}
    for group, title in GROUPS:
        items = [c for c in ordered if ratings.get(c.id, {}).get("group", "") == group]
        counts[group] = len(items)
        if not items:
            continue
        opened = group != "nie"
        cards = "".join(_card(c, seen, start, today, ratings.get(c.id, {})) for c in items)
        sections += (f'<details data-open="{int(opened)}"{" open" if opened else ""}>'
                     f"<summary><h2>{title} <span>{len(items)}</span></h2></summary><ul>{cards}</ul></details>")
    topics = sorted({r["topic"] for r in (ratings.get(c.id) for c in calls) if r})
    buttons = "".join(
        f'<button type="button" data-show="{escape(value)}" aria-pressed="{str(not value).lower()}">'
        f"{escape(label)}</button>" for value, label in [("", "Všetko"), *((t, t) for t in topics)])
    filters = f'<nav class="filter" aria-label="Téma">{buttons}</nav>' if topics else ""
    wanted = [c for c in calls if ratings.get(c.id, {}).get("group") != "nie"]
    warn = "".join(
        f'<p class="warn">Zdroj {escape(NAMES.get(s, s))} nefunguje, jeho výzvy môžu byť neaktuálne.</p>'
        for s in warnings)
    stats = "".join(
        f"<div><b>{number}</b><span>{label}</span></div>" for number, label in (
            (counts["ano"] if ratings else len(calls), "pre vás" if ratings else "otvorených výziev"),
            (sum(bool(c.deadline) and (c.deadline - today).days <= SOON_DAYS for c in wanted),
             "končí do 30 dní"),
            (sum(_is_new(c, seen, start, today) for c in calls), "nových za týždeň")))
    return f"""<!doctype html>
<html lang="sk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>Výzvy pre obec Tupá</title>
<link rel="icon" href="{ERB}">
<style>{CSS}</style></head><body>
<header><div class="wrap">
<div class="brand"><span class="erb"><img src="{ERB}" alt="Erb obce Tupá" width="64" height="74"></span>
<div><h1>Výzvy pre obec Tupá</h1>
<p>Aktualizované {today.day}. {today.month}. {today.year}</p></div></div>
<div class="stats">{stats}</div>
</div></header>
<main class="wrap">
{warn}{filters}{sections}
</main>
<footer class="wrap">Hodnotenie vytvorila umelá inteligencia a je len pomôcka. Oprávnenosť a podmienky si vždy overte vo výzve.</footer>
<script>{SCRIPT}</script>
</body></html>
"""
