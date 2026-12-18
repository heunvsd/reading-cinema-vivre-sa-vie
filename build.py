"""Build the standalone Reading Cinema site and its film-text finding list."""

from base64 import b64encode
import csv
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
EVENTS = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
CHAPTER10 = json.loads((ROOT / "chapter10.json").read_text(encoding="utf-8"))
CREDITS_EN = json.loads((ROOT / "credits_en.json").read_text(encoding="utf-8"))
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


def essay_words(value):
    return " ".join(f'<span class="essay-word">{escape(word)}</span>' for word in value.split())


def mixed(value):
    return "".join(f'<span class="credit-number">{part}</span>' if part.isdecimal() else escape(part)
                   for part in re.split(r'(\d+)', value))


def credit_line(value):
    if " · " in value:
        first, rest = value.split(" · ", 1)
        return f'<span class="credit-term">{mixed(first)}</span><span class="credit-detail"> | {mixed(rest)}</span>'
    return mixed(value)


def chapter_roll():
    found_times = {str(event["time"]) for event in EVENTS if event.get("original")}
    assert found_times == set(CREDITS_EN), "English credit translations must match film text findings"
    chapters = []
    for chapter in range(1, 13):
        found = [event for event in EVENTS if event.get("chapter") == chapter and event.get("original")]
        if not found:
            continue
        lines_html = "".join(f'<p class="credit-line" lang="en">{credit_line(line)}</p>'
                             for event in found for line in CREDITS_EN[str(event["time"])].split("\n"))
        chapters.append(f'<section class="credit-chapter" aria-label="Chapter {chapter}">'
                        f'<h3>Chapter <span class="credit-number">{chapter:02}</span></h3>{lines_html}</section>')
    return "".join(chapters)


def beat(event, index):
    kind = event["kind"]
    chapter = event["chapter"]
    time = event["time"]
    duration = event["duration"]
    attrs = (f'data-kind="{kind}" data-duration="{duration}" data-chapter="{chapter}" '
             f'data-time="{time}"')
    if kind == "text":
        display_original = event.get("displayOriginal", event["original"])
        return f'''<section class="beat text-beat" {attrs} aria-label="{chapter}장, 영화 속 문자">
          <div class="copy"><p class="original" lang="fr" aria-label="{escape(event['original'].replace(chr(10), ' '), quote=True)}">{stagger_lines(display_original)}</p></div>
          <p class="translation" lang="ko">{stagger_lines(event['ko'])}</p>
        </section>'''
    if kind == "essay":
        paragraphs = "".join(f'<p class="essay-paragraph" lang="ko" aria-label="{escape(part, quote=True)}">{essay_words(part)}</p>' for part in event["body"].split("\n\n"))
        return f'''<section class="beat essay-beat" {attrs} aria-label="{chapter}장 읽는 메모">
          <div class="essay-copy"><h2 lang="en">{escape(event['title'])}</h2>{paragraphs}</div>
        </section>'''
    if kind == "credits":
        return f'''<section class="beat credits-beat" {attrs} aria-label="장별 화면 속 문자 크레딧">
          <div class="credits-roll"><h2 lang="en">Words on Screen</h2>{chapter_roll()}</div>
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
timeline.append({"kind": "credits", "chapter": 12, "time": 5030, "duration": 6.2})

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
<div class="vignette" aria-hidden="true"></div>
<svg class="grain" aria-hidden="true" xmlns="http://www.w3.org/2000/svg"><filter id="film-grain"><feTurbulence type="fractalNoise" baseFrequency=".65" numOctaves="3" stitchTiles="stitch" seed="5"/></filter><rect width="100%" height="100%" filter="url(#film-grain)"/></svg>
<script>
__SCRIPT__
</script></body></html>'''

output = ROOT / "index.html"
rendered = html.replace("__BEATS__", "\n".join(beat(item, i) for i, item in enumerate(timeline))).replace("__STYLE__", STYLE).replace("__SCRIPT__", SCRIPT)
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
