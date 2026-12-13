#!/usr/bin/env python3
"""סוכן הקרטרה אוסטרל של מעין.

python3 agent.py ask        # שואל את 30 השאלות ומעדכן data/brief.json
python3 agent.py cost       # טבלת עלות לבן אדם לכל 5 ההצעות
python3 agent.py show 2     # פירוט מלא של הצעה
python3 agent.py check      # מה עוד לא מאומת ושווה לבדוק לפני הזמנה
python3 agent.py html       # בונה proposals.html (דף לטלפון)
python3 agent.py cars       # כל הרכבים בנפרד, עלות לבן אדם
python3 agent.py routes     # כל המסלולים בנפרד
"""
import json, sys, html
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
GROUP = 4


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


CAT = load("catalog.json")
INDEX = {}
for section in ("cars", "car_fees", "transport", "lodging", "gear", "treks", "extreme", "borders"):
    for item in CAT[section]:
        INDEX[item["id"]] = item


def line_cost(line):
    """Return (usd_per_person, label, verified) for one cost line."""
    k = line["kind"]
    if k == "fixed_pp":
        return line["usd"], line["label"], False
    if k == "fuel":
        car = INDEX[line["car"]]
        fu = CAT["fuel"]
        liters_cl = line["km_cl"] * car["consumption_l100"] / 100
        liters_ar = line["km_ar"] * car["consumption_l100"] / 100
        total = liters_cl * fu["chile_usd_l"]["value"] + liters_ar * fu["argentina_usd_l"]["value"]
        km = line["km_cl"] + line["km_ar"]
        return total / GROUP, f"דלק ~{km:,} ק\"מ", False
    it = INDEX[line["ref"]]
    name = line.get("label", it["name"])
    ver = it.get("verified", False)
    n = line.get("n", 1)
    if k == "pp":
        return it["usd_pp"], name, ver
    if k == "night":
        return it["usd_night_pp"] * n, f"{name} × {n} לילות", ver
    if k == "car_days":
        return it["usd_day_jan_est"] * n / GROUP, f"{it['name']} ({it['company']}) × {n} ימים", ver
    if k == "group":
        return it["usd"] / GROUP, name, ver
    if k == "group_days":
        return it["usd_day"] * n * line.get("mult", 1) / GROUP, f"{name} × {n} ימים", ver
    if k == "gear_days":
        return it["usd_pp_day"] * n, f"{name} × {n} ימים", ver
    raise ValueError(k)


def proposal_cost(p):
    rows = [line_cost(l) for l in p["costs"]]
    food_days = 36
    rows.append((food_days * 15, f"אוכל, מבשלים לבד ~15$ ליום × {food_days}", False))
    total = sum(r[0] for r in rows)
    unverified = sum(r[0] for r in rows if not r[2])
    return total, unverified, rows


def proposals():
    return load("proposals.json")["proposals"]


def usd_ils(x):
    return x * CAT["rates"]["USD_ILS"]["value"]


def cmd_cost():
    print(f"{'#':<3}{'הצעה':<42}{'$ לבן אדם':>11}{'₪':>9}{'לא מאומת':>11}")
    for p in proposals():
        t, u, _ = proposal_cost(p)
        star = " ★" if p.get("recommended") else ""
        print(f"{p['id']:<3}{p['name'] + star:<42}{t:>11,.0f}{usd_ils(t):>9,.0f}{u / t:>10.0%}")
    print("\nכולל: מאושוואיה (20.12) עד פוקון (~24.1), ~36 ימים. בלי ביטוח, בלי ברים וקניות.")


def cmd_show(pid):
    p = next(x for x in proposals() if x["id"] == int(pid))
    t, u, rows = proposal_cost(p)
    print(f"{p['emoji']} {p['name']}\n{p['tagline']}\n")
    c = p["car"]
    if c["main"]:
        m = INDEX[c["main"]]
        print(f"רכב: {m['name']} | {m['company']} | ~{m['usd_day_jan_est']}$ ליום | איסוף {c['pickup']} | החזרה {c['dropoff']}")
        for a in c["alts"]:
            a = INDEX[a]
            print(f"   חלופה: {a['name']} ({a['company']}, {a['pickup']}) ~{a['usd_day_jan_est']}$ ליום")
    print(f"\nמסלול: {p['route']}\n")
    for d in p["itinerary"]:
        rest = "  [מנוחה]" if d.get("rest") else ""
        sleep = " / ".join(INDEX[s]["name"] for s in d.get("sleep", []))
        print(f"  {d['date']:<11}{d['place']} — {d['plan']}{rest}\n{'':13}לינה: {sleep}")
    for k, ids in p["treks"].items():
        print(f"\nטרקים {k}: " + " | ".join(INDEX[i]["name"] for i in ids))
    print("\nאקסטרים: " + " | ".join(f"{INDEX[i]['name']} ({INDEX[i]['usd_pp']}$)" for i in p["extreme"]))
    print("מעברי גבול: " + " | ".join(INDEX[i]["name"] for i in p["borders"]))
    print("\nעלויות לבן אדם:")
    for v, label, ver in rows:
        print(f"  {v:>7,.0f}$  {label}{'' if ver else '  (הערכה)'}")
    print(f"  {'-' * 7}\n  {t:>7,.0f}$  סה\"כ  (~{usd_ils(t):,.0f} ₪)")


CAR_ORDER = ["suv_mitta_coy", "pickup_keddy_coy", "suv_big_coy", "van_coy", "camper_yeti_nomad", "sedan_mitta_coy", "car_calafate_mid", "pickup_calafate", "camper_jb_4x4", "camper_andes"]


def car_rows(days=20):
    out = []
    for cid in CAR_ORDER:
        c = INDEX[cid]
        pp = c["usd_day_jan_est"] * days / GROUP
        out.append((c, pp))
    return out


def cmd_cars():
    print("רכב | חברה | איסוף | $ ליום (ינואר) | $ לבן אדם ל-20 יום")
    for c, pp in car_rows():
        print(f"{c['name']} | {c['company']} | {c['pickup']} | {c['usd_day_jan_est']} | {pp:,.0f}\n   {c['notes']}")


def cmd_routes():
    for r in load("routes.json")["routes"]:
        print(f"{r['id']}. {r['name']}{' ★' if r.get('recommended') else ''} — {r['days']} ימים, ~{r['km']:,} ק\"מ, החזרה: {r['car_return']}")
        print("   " + " → ".join(r["stops"]))
        print(f"   👍 {r['pros']}  👎 {r['cons']}")


def cmd_check():
    print("לבדוק לפני הזמנה (לא מאומת או הערכה):")
    for sec in ("cars", "car_fees", "transport", "lodging", "treks", "extreme"):
        for it in CAT[sec]:
            if not it.get("verified"):
                print(f"  [{sec}] {it['name']} — {it.get('notes', '')}")
    print("\nשאלות לחברת ההשכרה: גיל 22? מותר חצץ בקרטרה? מותר מעבורות? one-way לפוקון/טמוקו? אישור ארגנטינה ומחיר?")


def cmd_ask():
    brief = load("brief.json")
    print("עונים קצר. אנטר = משאיר את התשובה הקיימת.\n")
    for a in brief["answers"]:
        new = input(f"{a['q']}. {a['question']} [{a['answer']}]: ").strip()
        if new:
            a["answer"] = new
    (DATA / "brief.json").write_text(json.dumps(brief, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nנשמר. עכשיו תגיד ל-Claude: 'תעדכן את ההצעות לפי brief.json'")


def esc(s):
    return html.escape(str(s))


def cmd_html():
    cards = []
    summary = []
    car_tbl = "".join(
        f"<tr><td><b>{esc(c['name'])}</b><br><small>{esc(c['company'])} · {esc(c['pickup'])}</small><br><small>{esc(c['notes'])}</small></td>"
        f"<td>${c['usd_day_jan_est']}</td><td>${pp:,.0f}</td></tr>" for c, pp in car_rows())
    route_cards = "".join(
        f"<div class='rt'><h3>{r['id']}. {esc(r['name'])}{' <span class=badge>ההמלצה שלי</span>' if r.get('recommended') else ''}</h3>"
        f"<p><b>{r['days']} ימים · ~{r['km']:,} ק\"מ</b> · החזרה: {esc(r['car_return'])} · אחרי: {esc(r['after'])}</p>"
        f"<p class='stops'>{' → '.join(esc(x) for x in r['stops'])}</p><p>👍 {esc(r['pros'])}<br>👎 {esc(r['cons'])}</p></div>"
        for r in load("routes.json")["routes"])
    for p in proposals():
        t, u, rows = proposal_cost(p)
        rec = p.get("recommended")
        summary.append(f"<tr class='{'rec' if rec else ''}'><td>{p['emoji']} {esc(p['name'])}{' ★' if rec else ''}</td><td>${t:,.0f}</td><td>₪{usd_ils(t):,.0f}</td></tr>")
        c = p["car"]
        car_html = ""
        if c["main"]:
            opts = [c["main"]] + c["alts"]
            car_html = "".join(
                f"<li><b>{esc(INDEX[o]['name'])}</b> · {esc(INDEX[o]['company'])} · {esc(INDEX[o]['pickup'])} · ~${INDEX[o]['usd_day_jan_est']}/יום"
                f" <a href='{esc(INDEX[o]['source'])}' target='_blank'>מקור</a><br><small>{esc(INDEX[o]['notes'])}</small></li>" for o in opts)
        else:
            car_html = "<li>בלי רכב (אופציה: SUV ל-2-3 ימים בקויאייקה)</li>"
        days = "".join(
            f"<tr class='{'rest' if d.get('rest') else ''}'><td>{esc(d['date'])}</td><td><b>{esc(d['place'])}</b><br><small>{esc(d['plan'])}</small></td>"
            f"<td><small>{esc(' / '.join(INDEX[s]['name'] for s in d.get('sleep', [])))}</small></td></tr>" for d in p["itinerary"])
        treks = "".join(
            f"<li><b>{k}</b>: " + " · ".join(f"{esc(INDEX[i]['name'])} <small>({INDEX[i]['km']} ק\"מ, {esc(INDEX[i]['level'])})</small>" for i in ids) + "</li>"
            for k, ids in p["treks"].items())
        ext = "".join(f"<li>{esc(INDEX[i]['name'])} · ${INDEX[i]['usd_pp']} <small>{esc(INDEX[i]['notes'])}</small></li>" for i in p["extreme"])
        bord = "".join(f"<li><b>{esc(INDEX[i]['name'])}</b> <small>{esc(INDEX[i]['notes'])}</small></li>" for i in p["borders"])
        cost = "".join(f"<tr><td>{esc(l)}{'' if v_ else ' <span class=est>הערכה</span>'}</td><td>${v:,.0f}</td></tr>" for v, l, v_ in rows)
        pros = "".join(f"<li>👍 {esc(x)}</li>" for x in p["pros"]) + "".join(f"<li>👎 {esc(x)}</li>" for x in p["cons"])
        cards.append(f"""
<section class='card {'rec' if rec else ''}' id='p{p['id']}'>
 <h2>{p['emoji']} {p['id']}. {esc(p['name'])}{' <span class=badge>ההמלצה שלי</span>' if rec else ''}</h2>
 <p class='tag'>{esc(p['tagline'])}</p>
 <p class='big'>${t:,.0f} <small>לבן אדם · ₪{usd_ils(t):,.0f} · {u / t:.0%} מזה הערכה</small></p>
 <ul class='pc'>{pros}</ul>
 <details><summary>🚗 רכב והשכרה</summary><p><b>איסוף:</b> {esc(c['pickup'])} · <b>החזרה:</b> {esc(c['dropoff'])}<br>{esc(c['why'])}</p><ul>{car_html}</ul></details>
 <details><summary>🗺️ מסלול יום-יום</summary><p>{esc(p['route'])}</p><table class='days'>{days}</table></details>
 <details><summary>🛏️ לינה</summary><p>{esc(p['lodging_mix'])}</p></details>
 <details><summary>🥾 טרקים: יום / 2-3 / 4 ימים</summary><ul>{treks}</ul></details>
 <details><summary>🔥 אקסטרים</summary><ul>{ext}</ul></details>
 <details><summary>🛂 מעברי גבול</summary><ul>{bord}</ul></details>
 <details><summary>💸 עלויות לבן אדם</summary><table class='cost'>{cost}<tr class='tot'><td>סה"כ</td><td>${t:,.0f}</td></tr></table></details>
</section>""")
    page = f"""<!DOCTYPE html><html lang='he' dir='rtl'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>סוכן הקרטרה — 5 הצעות</title><meta name='claude:search' content='Five road-trip plans for the Carretera Austral and Patagonia for a group of four, comparing car, camper and bus options. Each plan has a day-by-day route, lodging, treks, extreme activities, border crossings and a per-person cost. Dark mobile page with expandable sections.'><style>
:root{{--bg:#0f1716;--card:#17221f;--ink:#e9f1ec;--mut:#9db3a9;--acc:#4fd1a5;--warn:#f2b76b}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,'Segoe UI',Arial,sans-serif}}
main{{max-width:760px;margin:auto;padding:20px 14px 60px}}h1{{font-size:1.7rem;margin:.2em 0}}
.sub{{color:var(--mut)}}table{{width:100%;border-collapse:collapse}}td{{padding:7px 6px;border-bottom:1px solid #26332f;vertical-align:top}}
.sum tr.rec td{{color:var(--acc);font-weight:700}}.card{{background:var(--card);border-radius:14px;padding:16px;margin:18px 0;border:1px solid #26332f}}
.card.rec{{border-color:var(--acc)}}.badge{{background:var(--acc);color:#06231a;font-size:.75rem;padding:2px 8px;border-radius:99px;vertical-align:middle}}
.tag{{color:var(--mut)}}.big{{font-size:1.5rem;font-weight:800;margin:.3em 0}}.big small{{font-size:.8rem;font-weight:400;color:var(--mut)}}
details{{border-top:1px solid #26332f;padding:8px 0}}summary{{cursor:pointer;font-weight:700}}ul{{padding-inline-start:18px}}li{{margin:6px 0}}
small{{color:var(--mut)}}tr.rest td{{background:#1f2b27}}.est{{color:var(--warn);font-size:.75rem}}.tot td{{font-weight:800}}
.pc{{list-style:none;padding:0}}.rt{{border-top:1px solid #26332f;padding:6px 0}}.rt h3{{margin:.4em 0;font-size:1.1rem}}.stops{{color:var(--mut);font-size:.9rem}}a{{color:var(--acc)}}.note{{background:#1f2b27;border-radius:10px;padding:10px 12px;color:var(--mut);font-size:.9rem}}
</style></head><body><main>
<h1>🏔️ הקרטרה אוסטרל — 5 הצעות</h1>
<p class='sub'>4 אנשים · 3 נהגים · אושוואיה 20.12 → קלפטה → סילבסטר בצ'אלטן → קרטרה 14 ימים → שבוע חזרה → פוקון ~24.1 · יום מנוחה כל שבת בלי נסיעה</p>
<table class='sum'><tr><td><b>הצעה</b></td><td><b>לבן אדם</b></td><td></td></tr>{''.join(summary)}</table>
<p class='note'>מחירים נבדקו 12-13.12.2026. מה שמסומן "הערכה" לא אומת ועוד יבדק לפני הזמנה. ₪ לפי {CAT['rates']['USD_ILS']['value']} לדולר. בלי ביטוח, ברים וקניות.
רוצים להגיע לפוקון עד 20.1? מקצרים את הקרטרה ל-11 יום או את השבוע בארגנטינה ל-4 ימים.</p>
<section class='card'><h2>🚗 רכב בנפרד</h2><p class='tag'>מחיר ליום בינואר (הערכה לפי מחירי דצמבר) ולבן אדם ל-20 יום. בלי דלק ועמלות: one-way ~500$ לקבוצה, אישור ארגנטינה 105-290$, נהג נוסף ~6$ ליום, נהג צעיר בארגנטינה 15$ ליום.</p>
<table><tr><td><b>רכב</b></td><td><b>ליום</b></td><td><b>לבן אדם</b></td></tr>{car_tbl}</table></section>
<section class='card'><h2>🗺️ מסלול בנפרד</h2><p class='tag'>כל מסלול עובד עם כל רכב. טרנטה רק במסלול ה'.</p>{route_cards}</section>
<h2 style='margin-top:30px'>📦 5 חבילות מלאות (רכב + מסלול + הכל)</h2>
{''.join(cards)}
<p class='note'>נבנה מהקוד ב-carretera-agent/ (agent.py + data/*.json). משנים נתון בקובץ ומריצים <code>python3 agent.py html</code>.</p>
</main></body></html>"""
    (ROOT / "proposals.html").write_text(page, encoding="utf-8")
    print("proposals.html נבנה")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "cost"
    {"cost": cmd_cost, "cars": cmd_cars, "routes": cmd_routes, "check": cmd_check, "ask": cmd_ask, "html": cmd_html}.get(cmd, lambda: cmd_show(sys.argv[2]))()
