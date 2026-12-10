import html
import json
import re
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urljoin

from .core import Call

ITMS = "https://api.itms21.sk/public/v1/"
REGION = "SK023"
MONTHS = ["jan", "feb", "mar", "apr", "máj", "jún", "júl", "aug", "sep", "okt", "nov", "dec"]


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 vyzvy-monitor"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read().decode("utf-8", "replace")
        except OSError:
            if attempt == 2:
                raise
            time.sleep(5)


def text_of(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def local_date(ms):
    # API vracia miestnu polnoc, posun pokryje zimný aj letný čas
    return datetime.fromtimestamp(ms / 1000, timezone(timedelta(hours=2))).date()


def describe(url):
    if url.lower().endswith((".pdf", ".rtf", ".doc", ".docx")):
        return ""
    try:
        page_html = fetch(url)
    except OSError:
        return ""
    start = re.search(r"<h1[^>]*>", page_html)
    body = re.sub(r"<(script|style)\b.*?</\1>", " ", page_html[start.start() if start else 0:], flags=re.S)
    return text_of(body)[:1200]


def itms_about(d):
    parts = [d.get("cielVyzvy") or ""]
    parts += [p.get("popisSk") or "" for p in d.get("podmienkaPoskytnutiaPrispevku") or []
              if "žiadateľ" in (p.get("nazovSk") or "")]
    return " ".join(text_of(p)[:700] for p in parts if p)


def itms_call(d, today=None):
    today = today or date.today()
    applicants = [a.get("nazovSk", "") for a in d.get("ziadatel") or []]
    regions = [r.get("kodZdroj", "") for r in d.get("miestoRealizacie") or []]
    if applicants and not any(a.startswith("Obec") for a in applicants):
        return None
    if regions and not any(r and REGION.startswith(r) for r in regions):
        return None
    notes = [] if applicants and regions else ["oprávnenosť overte"]
    deadline = local_date(d["datumUkoncenia"]) if d.get("datumUkoncenia") else None
    if not deadline:
        rounds = [local_date(r["datumUzavierky"])
                  for r in d.get("posudzovaneObdobie") or [] if r.get("datumUzavierky")]
        deadline = min((r for r in rounds if r >= today), default=None)
        if deadline:
            notes.append("uzávierka najbližšieho kola")
    rate = d.get("maxMiera")
    return Call(
        d.get("kod") or f"itms-{d['id']}", "itms", " ".join(d["nazovSk"].split()),
        (d.get("poskytovatel") or {}).get("nazov", "Program Slovensko"),
        f"https://portal.itms21.sk/vyhlasena-vyzva/?id={d['id']}", deadline,
        f"podpora najviac {float(rate):g} %" if rate else "",
        ", ".join(notes), itms_about(d))


def itms():
    listing = json.loads(fetch(ITMS + "vyzva?limit=-1"))["results"]
    open_ids = [x["id"] for x in listing
                if x.get("vyhlasena") and not x.get("uzavreta") and not x.get("zrusena")]
    calls = (itms_call(json.loads(fetch(f"{ITMS}vyzva/id/{i}"))) for i in open_ids)
    return [c for c in calls if c]


def mfsr_call(page_html, url):
    text = text_of(page_html)
    code = re.search(r"Výzva na predkladanie žiadostí (\d+/\d{4})", text)
    end = re.search(r"Lehota na predkladanie žiadostí (\d{1,2})\.\s*(\w+)\s+(\d{4})", text)
    if not code or not end:
        raise ValueError("stránka MF SR sa zmenila")
    month = next(i for i, m in enumerate(MONTHS, 1) if end[2].lower().startswith(m))
    return Call(f"MFSR-{code[1]}", "mfsr", f"Dotácia na individuálne potreby obcí, výzva {code[1]}",
                "Ministerstvo financií SR", url, date(int(end[3]), month, int(end[1])),
                "spoluúčasť 5 %")


def mfsr():
    url = ("https://www.mfsr.sk/sk/financie/dotacie/moznosti-podpory/"
           "na-zaklade-vyzvy-poskytnutie-dotacie/-2-dotacia-individualne-potreby-obci/")
    return [mfsr_call(fetch(url), url)]


def links(page_html, base, href_re, text_re, year):
    found = []
    for href, label in re.findall(r'<a\b[^>]*?href="([^"#]+)"[^>]*>(.*?)</a>', page_html, re.S | re.I):
        url, title = urljoin(base, html.unescape(href)), text_of(label)
        years = [int(y) for y in re.findall(r"\b20\d\d\b", title)]
        if (re.search(href_re, url, re.I) and re.search(text_re, title, re.I)
                and not title.startswith(("Zoznam", "Usmernenie")) and not (years and max(years) < year)):
            found.append((url, title))
    return found


def envirofond():
    url = "https://envirofond.sk/aktualne-vyzva-a-specifikacie/"
    content = fetch(url).partition("<main")[2].partition("</main>")[0]
    return [Call(u, "envirofond", t, "Environmentálny fond", u, note="oprávnenosť overte")
            for u, t in links(content, url, r"^https://envirofond\.sk/[^/]+/$",
                              r"výzv|\([A-Z]\)|obnovy dediny", date.today().year)]


def nsk():
    found, year = {}, date.today().year
    for section in ("aktualne-dotacne-vyzvy", "vyzvy-na-predkladanie-projektov"):
        url = "https://www.unsk.sk/zobraz/sekciu/" + section
        for u, t in links(fetch(url), url, r"/zobraz/obsah/\d+$", r"výzv", year):
            first_year = re.search(r"20\d\d", t)
            # druhá sekcia je zároveň archív, preto z nej berieme len tohtoročné a novšie
            if section.startswith("vyzvy") and not (first_year and int(first_year[0]) >= year):
                continue
            if "udelenie Ceny" not in t:
                found[u.lower()] = t
    return [Call(u, "nsk", t, "Nitriansky samosprávny kraj", u, note="oprávnenosť overte")
            for u, t in found.items()]


def yearly(source, url_for, years, href_re, text_re):
    # nová ročná stránka môže na začiatku roka ešte chýbať
    for year in years:
        url = url_for(year)
        try:
            found = links(fetch(url), url, href_re, text_re, date.today().year)
        except OSError:
            continue
        if found:
            return found
    raise ValueError(f"{source}: na stránke nie sú výzvy")


def mirri():
    year = date.today().year
    found = yearly("mirri", lambda y: f"https://mirri.gov.sk/sekcie/regionalny-rozvoj-2/dotacie/vyzvy/{y}-2/",
                   (year, year - 1), r"\.pdf$", r"^Výzva č")
    return [Call(u, "mirri", re.sub(r"\s*\(PDF.*$", "", t), "Ministerstvo investícií (MIRRI)", u,
                 note="termín overte") for u, t in found]


def mvsr():
    year = date.today().year
    found = yearly("mvsr", lambda y: f"https://www.minv.sk/?vyzvy-rok-{y}",
                   (year, year - 1), r"\.(pdf|rtf)$", r"^Výzva")
    calls = []
    for u, t in found:
        area = "prevencia kriminality" if "-scp-" in u else "hasiči" if "PHaZZ" in t else ""
        title = re.sub(r"\s*\((PDF|RTF).*$", "", t)
        calls.append(Call(u, "mvsr", f"{title} ({area})" if area else title,
                          "Ministerstvo vnútra SR", u, note="termín overte"))
    return calls


def mksr():
    year = date.today().year
    found = yearly("mksr", lambda y: f"https://www.culture.gov.sk/sk/dotacie-{y}",
                   (year + 1, year), r"\.pdf$", r"^\d\.\d ")
    return [Call(u, "mksr", t, "Ministerstvo kultúry SR", u, note="termín overte")
            for u, t in found if "dodatok" not in t]


def fpu():
    url = "https://www.fpu.sk/sk/vyzvy/"
    found = links(fetch(url), url, r"/sk/vyzvy/vyzva-c-[\d-]+/$", r"^Výzva č", date.today().year)
    return [Call(u, "fpu", f"Fond na podporu umenia: {t}", "Fond na podporu umenia", u, note="termín overte")
            for u, t in dict(found).items()]


SOURCES = {"itms": itms, "mfsr": mfsr, "envirofond": envirofond, "nsk": nsk,
           "mirri": mirri, "mvsr": mvsr, "mksr": mksr, "fpu": fpu}
