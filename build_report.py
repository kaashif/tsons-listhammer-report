#!/usr/bin/env python3
import html
import json
import re
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path


OUT = Path(__file__).with_name("index.html")
LIS = "https://listhammer.info"
CORE_RULES = "https://assets.warhammer-community.com/eng_01-06_warhammer40k_new40k_core_rules-was6fbu1ix-hfewhmxyiy.pdf"
FACTION_PACK = "https://assets.warhammer-community.com/eng_10-06_warhammer40000_faction_pack_thousand_sons-qxnr1lbasx-i6ee7zitrl.pdf"


UNIT_SLUGS = {
    "Ahriman": "Ahriman",
    "Chaos Rhino": "Chaos-Rhino",
    "Chaos Spawn": "Chaos-Spawn",
    "Daemon Prince of Tzeentch with Wings": "Daemon-Prince-of-Tzeentch-with-Wings",
    "Winged Daemon Prince": "Daemon-Prince-of-Tzeentch-with-Wings",
    "Winged Demon Prince": "Daemon-Prince-of-Tzeentch-with-Wings",
    "Defiler": "Defiler",
    "Exalted Sorcerer on Disc of Tzeentch": "Exalted-Sorcerer-on-Disc-of-Tzeentch",
    "Forgefiend": "Forgefiend",
    "Magnus the Red": "Magnus-The-Red",
    "Maulerfiend": "Maulerfiend",
    "Rubric Marines": "Rubric-Marines",
    "Scarab Occult Terminators": "Scarab-Occult-Terminators",
    "Sekhetar Robots": "Sekhetar-Robots",
    "Sorcerer": "Sorcerer",
    "Sorcerer in Terminator Armour": "Sorcerer-in-Terminator-Armour",
    "Tzaangor Enlightened": "Tzaangor-Enlightened",
    "Tzaangor Enlightened with Fatecaster Greatbows": "Tzaangor-Enlightened-with-Fatecaster-Greatbows",
    "Tzaangor Shaman": "Tzaangor-Shaman",
}


def get_json(url, params):
    query = urllib.parse.urlencode(params, doseq=True)
    request = urllib.request.Request(
        f"{url}?{query}",
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json,text/plain,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def normalize_list_text(text):
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def unit_link(name):
    slug = UNIT_SLUGS.get(name)
    if not slug:
        return html.escape(name)
    url = f"https://wahapedia.ru/wh40k10ed/factions/thousand-sons/{slug}"
    return f'<a href="{url}" target="_blank" rel="noopener">{html.escape(name)}</a>'


def link_units_in_line(line):
    names = sorted(UNIT_SLUGS, key=len, reverse=True)
    pattern = re.compile(
        rf"(?<![\w-])({'|'.join(re.escape(name) for name in names)})(?![\w-])",
        re.I,
    )
    out = []
    cursor = 0
    for match in pattern.finditer(line):
        out.append(html.escape(line[cursor : match.start()]))
        matched = match.group(0)
        canonical = next(name for name in names if name.lower() == matched.lower())
        out.append(unit_link(canonical))
        cursor = match.end()
    out.append(html.escape(line[cursor:]))
    return "".join(out)


def extract_units(text):
    counts = Counter()
    unit_names = sorted(UNIT_SLUGS, key=len, reverse=True)
    for name in unit_names:
        pattern = re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])", re.I)
        if pattern.search(text):
            counts[name] += len(pattern.findall(text))
    return counts


def render_list_text(text):
    return "\n".join(link_units_in_line(line) for line in text.splitlines())


def record_key(row):
    return (-row["wins"], row["losses"], -row["numberOfPlayers"], row["startDate"])


def main():
    recent = get_json(f"{LIS}/api/recentLists", {"gameType": "40k", "faction": "Thousand Sons"})
    rows = sorted(recent["result"], key=record_key)[:10]

    full_lists = []
    total_units = Counter()
    for row in rows:
        payload = get_json(
            f"{LIS}/api/eventList",
            {"eventId": row["eventId"], "playerId": row["playerId"]},
        )
        text = normalize_list_text(payload.get("list") or "We haven't pulled this list yet.")
        units = extract_units(text)
        total_units.update(units.keys())
        full_lists.append({"row": row, "text": text, "units": units})

    detachment_counts = Counter(row["detachment"] for row in recent["result"])
    disposition_counts = Counter(row.get("disposition") or "Unlisted" for row in recent["result"])

    rows_html = []
    for item in full_lists:
        row = item["row"]
        rows_html.append(
            f"""
            <tr>
              <td><a href="#list-{row['listUid']}">{html.escape(row['playerName'])}</a></td>
              <td>{row['wins']}-{row['losses']}</td>
              <td><a href="{html.escape(row['eventLink'])}" target="_blank" rel="noopener">{html.escape(row['eventName'])}</a><span>{row['numberOfPlayers']} players</span></td>
              <td>{html.escape(row['detachment'])}</td>
              <td>{html.escape(row.get('disposition') or 'Unlisted')}</td>
            </tr>"""
        )

    list_sections = []
    for item in full_lists:
        row = item["row"]
        unit_chips = " ".join(f"<li>{unit_link(name)}</li>" for name in sorted(item["units"]))
        list_url = f"{LIS}/list/{row['listUid']}"
        list_sections.append(
            f"""
            <section class="list-card" id="list-{row['listUid']}">
              <div class="list-head">
                <div>
                  <p class="eyebrow">{row['wins']}-{row['losses']} / {html.escape(row['eventName'])}</p>
                  <h2>{html.escape(row['playerName'])}</h2>
                  <p>{html.escape(row['detachment'])} · {html.escape(row.get('disposition') or 'Unlisted')}</p>
                </div>
                <div class="actions">
                  <a href="{list_url}" target="_blank" rel="noopener">Listhammer list</a>
                  <a href="{html.escape(row['eventLink'])}" target="_blank" rel="noopener">Event</a>
                </div>
              </div>
              <ul class="unit-chips">{unit_chips}</ul>
              <pre>{render_list_text(item['text'])}</pre>
            </section>"""
        )

    det_html = "".join(
        f"<li><strong>{count}</strong><span>{html.escape(name)}</span></li>"
        for name, count in detachment_counts.most_common()
    )
    disp_html = "".join(
        f"<li><strong>{count}</strong><span>{html.escape(name)}</span></li>"
        for name, count in disposition_counts.most_common()
    )
    unit_html = "".join(
        f"<li>{unit_link(name)}</li>" for name in sorted(total_units)
    )

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Thousand Sons Top Lists - Listhammer Report</title>
  <style>
    :root {{
      --bg: #f4f2ec;
      --panel: #ffffff;
      --ink: #181716;
      --muted: #67615a;
      --line: #d9d2c7;
      --blue: #0d6a8f;
      --red: #a5362c;
      --gold: #b6892f;
      --green: #27685c;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.45;
    }}
    a {{ color: var(--blue); text-decoration-thickness: 1px; text-underline-offset: 3px; }}
    header {{
      padding: 32px clamp(18px, 5vw, 64px) 24px;
      border-bottom: 1px solid var(--line);
      background: linear-gradient(90deg, #fff 0%, #efe8db 100%);
    }}
    h1 {{ margin: 0 0 10px; font-size: clamp(2rem, 5vw, 4.2rem); line-height: 1; letter-spacing: 0; }}
    h2 {{ margin: 0 0 4px; font-size: 1.25rem; }}
    .lede {{ max-width: 920px; color: var(--muted); font-size: 1.05rem; margin: 0; }}
    .toolbar {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 20px;
    }}
    .toolbar a, .actions a {{
      display: inline-flex;
      align-items: center;
      min-height: 36px;
      padding: 7px 11px;
      border: 1px solid var(--line);
      background: #fff;
      border-radius: 6px;
      color: var(--ink);
      text-decoration: none;
      font-weight: 650;
      font-size: .92rem;
    }}
    main {{ padding: 24px clamp(18px, 5vw, 64px) 48px; }}
    .grid {{
      display: grid;
      grid-template-columns: minmax(0, 1.4fr) minmax(260px, .6fr);
      gap: 18px;
      align-items: start;
    }}
    .panel, .list-card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: .95rem; }}
    th, td {{ text-align: left; vertical-align: top; border-bottom: 1px solid var(--line); padding: 10px 8px; }}
    th {{ color: var(--muted); font-size: .78rem; text-transform: uppercase; letter-spacing: .06em; }}
    td span {{ display: block; color: var(--muted); font-size: .82rem; margin-top: 2px; }}
    .stats {{ display: grid; gap: 12px; }}
    .stat-list {{ margin: 0; padding: 0; list-style: none; display: grid; gap: 7px; }}
    .stat-list li {{ display: grid; grid-template-columns: 34px 1fr; gap: 8px; align-items: baseline; }}
    .stat-list strong {{ color: var(--red); font-size: 1.1rem; }}
    .unit-index {{ margin-top: 18px; }}
    .unit-index ul, .unit-chips {{ display: flex; flex-wrap: wrap; gap: 7px; list-style: none; padding: 0; margin: 10px 0 0; }}
    .unit-index li a, .unit-chips li a {{
      display: inline-flex;
      padding: 5px 8px;
      border: 1px solid #c8ddd9;
      background: #eef7f5;
      border-radius: 999px;
      color: var(--green);
      text-decoration: none;
      font-size: .82rem;
      font-weight: 650;
    }}
    .lists {{ display: grid; gap: 18px; margin-top: 18px; }}
    .list-head {{
      display: flex;
      justify-content: space-between;
      gap: 16px;
      border-bottom: 1px solid var(--line);
      padding-bottom: 12px;
      margin-bottom: 12px;
    }}
    .list-head p {{ margin: 0; color: var(--muted); }}
    .eyebrow {{ color: var(--red) !important; font-size: .78rem; text-transform: uppercase; letter-spacing: .08em; font-weight: 800; }}
    .actions {{ display: flex; flex-wrap: wrap; align-content: flex-start; justify-content: flex-end; gap: 8px; min-width: 170px; }}
    pre {{
      margin: 14px 0 0;
      padding: 14px;
      max-height: 620px;
      overflow: auto;
      background: #171717;
      color: #f4efe6;
      border-radius: 6px;
      font-family: "SFMono-Regular", Consolas, "Liberation Mono", monospace;
      font-size: .86rem;
      line-height: 1.5;
      white-space: pre-wrap;
      word-break: break-word;
    }}
    pre a {{ color: #76d7ff; font-weight: 700; }}
    footer {{ padding: 16px clamp(18px, 5vw, 64px) 32px; color: var(--muted); border-top: 1px solid var(--line); }}
    @media (max-width: 900px) {{
      .grid {{ grid-template-columns: 1fr; }}
      .list-head {{ display: block; }}
      .actions {{ justify-content: flex-start; margin-top: 12px; }}
      table {{ font-size: .86rem; }}
      th:nth-child(4), td:nth-child(4) {{ display: none; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>Thousand Sons Top Lists</h1>
    <p class="lede">Current Listhammer snapshot of recent undefeated and X-1 Thousand Sons lists, expanded with full roster text and unit links. Generated from Listhammer on July 18, 2026.</p>
    <nav class="toolbar" aria-label="External rules and sources">
      <a href="https://listhammer.info/?faction=Thousand+Sons" target="_blank" rel="noopener">Listhammer Thousand Sons</a>
      <a href="{CORE_RULES}" target="_blank" rel="noopener">Warhammer 40K 11th Ed Core Rules</a>
      <a href="{FACTION_PACK}" target="_blank" rel="noopener">Thousand Sons Faction Pack</a>
      <a href="https://wahapedia.ru/wh40k11ed/the-rules/core-rules/" target="_blank" rel="noopener">Wahapedia Core Rules</a>
      <a href="https://wahapedia.ru/wh40k10ed/factions/thousand-sons/" target="_blank" rel="noopener">Wahapedia Thousand Sons</a>
    </nav>
  </header>
  <main>
    <div class="grid">
      <section class="panel">
        <h2>Top List Index</h2>
        <table>
          <thead><tr><th>Player</th><th>Result</th><th>Event</th><th>Detachments</th><th>Disposition</th></tr></thead>
          <tbody>{''.join(rows_html)}</tbody>
        </table>
      </section>
      <aside class="stats">
        <section class="panel">
          <h2>Detachments In Current Thousand Sons Results</h2>
          <ul class="stat-list">{det_html}</ul>
        </section>
        <section class="panel">
          <h2>Dispositions</h2>
          <ul class="stat-list">{disp_html}</ul>
        </section>
      </aside>
    </div>
    <section class="panel unit-index">
      <h2>Linked Unit Index</h2>
      <ul>{unit_html}</ul>
    </section>
    <div class="lists">{''.join(list_sections)}</div>
  </main>
  <footer>
    List summaries and roster text are sourced from Listhammer list/event endpoints. Unit links point to the currently working Wahapedia Thousand Sons unit pages.
  </footer>
</body>
</html>
"""
    OUT.write_text(page, encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
