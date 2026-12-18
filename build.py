"""Build the standalone Reading Cinema site and its film-text finding list."""

from base64 import b64encode
import csv
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVENTS = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
CHAPTER10 = json.loads((ROOT / "chapter10.json").read_text(encoding="utf-8"))
STYLE = (ROOT / "style.css").read_text(encoding="utf-8")
SCRIPT = (ROOT / "player.js").read_text(encoding="utf-8")
FONT_PATH = "assets/fonts/Hebrew-Regular.ttf.woff"
INLINE_STYLE = STYLE.replace(FONT_PATH, "data:font/woff;base64," + b64encode((ROOT / FONT_PATH).read_bytes()).decode("ascii"))


def data_uri(asset):
    path = ROOT / asset
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64encode(path.read_bytes()).decode('ascii')}"


def lines(value):
    return "<br>".join(escape(part) for part in value.split("\n"))


def stagger_lines(value):
    return "".join(f'<span class="line">{escape(part)}</span>' for part in value.split("\n"))


corner = '''<svg viewBox="0 0 100 100" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.1"><path d="M0 100V0H100 M8 100V8H100 M16 100V16H100 M24 100V24H100 M32 82V32H82"/><path d="M0 70H70V0 M8 78H78V8 M16 86H86V16 M24 94H94V24"/><path d="M0 35L35 0 M8 43L43 8 M16 51L51 16 M24 59L59 24"/></g></svg>'''
corners = "".join(f'<span class="corner {name}">{corner}</span>' for name in ("tl", "tr", "br", "bl"))


def beat(event, index):
    kind = event["kind"]
    chapter = event["chapter"]
    time = event["time"]
    duration = event["duration"]
    attrs = (f'data-kind="{kind}" data-duration="{duration}" data-chapter="{chapter}" '
             f'data-time="{time}"')
    if kind == "text":
        note = f'<p class="context-note" lang="ko">{escape(event["note"])}</p>' if event.get("note") else ""
        return f'''<section class="beat text-beat" {attrs} aria-label="{chapter}장, 영화 속 문자">
          <div class="ornate" aria-hidden="true">{corners}</div>
          <div class="copy"><p class="original" lang="fr">{stagger_lines(event['original'])}</p>
          <p class="translation" lang="ko">{stagger_lines(event['ko'])}</p>{note}</div>
        </section>'''
    asset = event["asset"]
    alt = f"{chapter}장 {time}초 영화 원본 화면"
    if event.get("original"):
        alt += ": " + event["original"].replace("\n", " / ")
    reveal = ' data-reveal="true"' if event.get("reveal") else ""
    transition = f' data-transition="{escape(event.get("transition", "cut"), quote=True)}"' if kind == "photo" else ""
    caption = (f'<p class="caption" lang="ko">{lines(event["ko"])}</p>'
               if kind in ("card", "direct") else "")
    hint = '<span class="hint">SCROLL TO READ ↓</span>' if index == 0 else ""
    return f'''<section class="beat image-beat {kind}-beat" {attrs}{reveal}{transition} aria-label="{escape(alt, quote=True)}">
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
<div class="frame-echo" aria-hidden="true"><div class="ornate">__FRAME_CORNERS__</div></div>
<div class="vignette" aria-hidden="true"></div>
<svg class="grain" aria-hidden="true" xmlns="http://www.w3.org/2000/svg"><filter id="film-grain"><feTurbulence type="fractalNoise" baseFrequency=".65" numOctaves="3" stitchTiles="stitch" seed="5"/></filter><rect width="100%" height="100%" filter="url(#film-grain)"/></svg>
<div class="chapter-indicator" aria-hidden="true"><span id="chapter">01</span> / 12</div>
<div class="site-label" aria-hidden="true">READING CINEMA · VIVRE SA VIE</div>
<div class="film-time" aria-hidden="true" id="film-time">00:00:00</div>
<div class="progress" aria-hidden="true"></div>
<script>
__SCRIPT__
</script></body></html>'''

output = ROOT / "index.html"
rendered = html.replace("__BEATS__", "\n".join(beat(item, i) for i, item in enumerate(timeline))).replace("__STYLE__", INLINE_STYLE).replace("__SCRIPT__", SCRIPT).replace("__FRAME_CORNERS__", corners)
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
