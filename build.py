"""Build the standalone Reading Cinema site and its film-text finding list."""

from base64 import b64encode
import csv
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVENTS = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
CHAPTER10 = json.loads((ROOT / "chapter10.json").read_text(encoding="utf-8"))
CREDITS = json.loads((ROOT / "credits.json").read_text(encoding="utf-8"))
STYLE = (ROOT / "style.css").read_text(encoding="utf-8")
SCRIPT = (ROOT / "player.js").read_text(encoding="utf-8")


def data_uri(asset):
    path = ROOT / asset
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64encode(path.read_bytes()).decode('ascii')}"


def lines(value):
    return "<br>".join(escape(part) for part in value.split("\n"))


def stagger_lines(value):
    return "".join(f'<span class="line">{escape(part)}</span>' for part in value.split("\n"))


viewfinder = '''<div class="camera-grid" aria-hidden="true"><i class="grid-line vertical first"></i><i class="grid-line vertical second"></i><i class="grid-line horizontal first"></i><i class="grid-line horizontal second"></i></div><div class="focus-frame" aria-hidden="true"><i class="focus-tick top"></i><i class="focus-tick right"></i><i class="focus-tick bottom"></i><i class="focus-tick left"></i></div>'''


def beat(event, index):
    kind = event["kind"]
    chapter = event["chapter"]
    time = event["time"]
    duration = event["duration"]
    attrs = (f'data-kind="{kind}" data-duration="{duration}" data-chapter="{chapter}" '
             f'data-time="{time}"')
    if kind == "text":
        note = f'<p class="context-note" lang="ko">{escape(event["note"])}</p>' if event.get("note") else ""
        display_original = event.get("displayOriginal", event["original"])
        return f'''<section class="beat text-beat" {attrs} aria-label="{chapter}장, 영화 속 문자">
          {viewfinder}
          <div class="copy"><p class="original" lang="fr" aria-label="{escape(event['original'].replace(chr(10), ' '), quote=True)}">{stagger_lines(display_original)}</p>
          <p class="translation" lang="ko">{stagger_lines(event['ko'])}</p>{note}</div>
        </section>'''
    if kind == "essay":
        paragraphs = "".join(f'<p class="essay-paragraph" lang="ko">{escape(part)}</p>' for part in event["body"].split("\n\n"))
        return f'''<section class="beat essay-beat" {attrs} aria-label="{chapter}장 읽는 메모">
          {viewfinder}
          <div class="essay-copy"><p class="essay-label">Reading note</p><h2 lang="ko">{escape(event['title'])}</h2>{paragraphs}</div>
        </section>'''
    if kind == "credits":
        rows = "".join(f'<div class="credit-row"><dt>{escape(role)}</dt><dd>{escape(name)}</dd></div>' for role, name in CREDITS["crew"])
        cast = "".join(f'<div class="credit-row"><dt>{escape(role)}</dt><dd>{escape(name)}</dd></div>' for role, name in CREDITS["cast"])
        return f'''<section class="beat credits-beat" {attrs} aria-label="영화 크레딧">
          <div class="credits-roll"><p class="credits-eyebrow">Film en douze tableaux · 1962</p><h2>Vivre sa vie</h2><p class="credits-korean" lang="ko">비브르 사 비</p>
          <dl>{rows}</dl><p class="credits-section">Cast</p><dl>{cast}</dl><p class="credits-end">Fin</p></div>
        </section>'''
    asset = event["asset"]
    alt = f"{chapter}장 {time}초 영화 원본 화면"
    if event.get("original"):
        alt += ": " + event["original"].replace("\n", " / ")
    reveal = ' data-reveal="true"' if event.get("reveal") else ""
    transition = f' data-transition="{escape(event.get("transition", "cut"), quote=True)}"' if kind == "photo" else ""
    framing = ' data-framing="pillarbox"' if kind == "photo" and asset.startswith("assets/film/") else ""
    caption = (f'<p class="caption" lang="ko">{lines(event["ko"])}</p>'
               if kind in ("card", "direct") else "")
    hint = '<span class="hint">Scroll to read ↓</span>' if index == 0 else ""
    return f'''<section class="beat image-beat {kind}-beat" {attrs}{reveal}{transition}{framing} aria-label="{escape(alt, quote=True)}">
      <div class="image-window"><img src="{data_uri(asset)}" alt="{escape(alt, quote=True)}" decoding="async"></div>
      {caption}{hint}
    </section>'''


timeline = []
for event in EVENTS:
    if event["kind"] == "chapter10_run":
        for i in range(event["from"], event["to"]):
            frame = CHAPTER10[i]
            timeline.append({
                "kind": "photo", "chapter": 10, "time": frame["time"],
                "asset": "assets/chapter10/" + frame["key"],
                "duration": event["duration"],
                "reveal": bool(event.get("reveal") and i == event["from"]),
                "transition": event.get("transition", "cut") if i == event["from"] else "cut",
            })
    else:
        timeline.append(event)
timeline.append({"kind": "credits", "chapter": 12, "time": 5030, "duration": 3.4})

assert all(item["time"] <= next_item["time"] for item, next_item in zip(timeline, timeline[1:]))

html = '''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#030405"><title>Reading Cinema — Vivre sa vie</title>
<style>
__STYLE__
</style></head><body>
<main class="screen" aria-label="Reading Cinema — 비브르 사 비의 화면 속 문자">__BEATS__</main>
<div class="runway" aria-hidden="true"></div>
<div class="exposure" aria-hidden="true"></div>
<div class="camera-overlay" aria-hidden="true">__VIEWFINDER__</div>
<div class="vignette" aria-hidden="true"></div>
<svg class="grain" aria-hidden="true" xmlns="http://www.w3.org/2000/svg"><filter id="film-grain"><feTurbulence type="fractalNoise" baseFrequency=".65" numOctaves="3" stitchTiles="stitch" seed="5"/></filter><rect width="100%" height="100%" filter="url(#film-grain)"/></svg>
<script>
__SCRIPT__
</script></body></html>'''

output = ROOT / "index.html"
rendered = html.replace("__BEATS__", "\n".join(beat(item, i) for i, item in enumerate(timeline))).replace("__STYLE__", STYLE).replace("__SCRIPT__", SCRIPT).replace("__VIEWFINDER__", viewfinder)
output.write_text("\n".join(line.rstrip() for line in rendered.splitlines()) + "\n", encoding="utf-8")

with (ROOT / "findings.csv").open("w", newline="", encoding="utf-8-sig") as file:
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(["chapter", "time_seconds", "timecode", "kind", "original", "korean", "capture", "reason"])
    for item in EVENTS:
        if item.get("original"):
            seconds = item["time"]
            writer.writerow([item["chapter"], seconds, f"{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}",
                             item["kind"], item["original"], item["ko"], item["asset"], item["reason"]])

print(f"Created {output.name}: {len(timeline)} beats, {len(CHAPTER10)-1} inherited scene frames, {output.stat().st_size:,} bytes")
