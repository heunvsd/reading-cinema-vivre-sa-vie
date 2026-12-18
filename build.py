"""Build the standalone Reading Cinema site and its film-text finding list."""

from base64 import b64encode
import csv
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
EVENTS = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
EXTRA = json.loads((ROOT / "extra_content.json").read_text(encoding="utf-8"))
CHAPTER10 = json.loads((ROOT / "chapter10.json").read_text(encoding="utf-8"))
CREDITS_EN = json.loads((ROOT / "credits_en.json").read_text(encoding="utf-8"))
CREDITS_EXTRA_EN = json.loads((ROOT / "credits_extra_en.json").read_text(encoding="utf-8"))
SOUNDTRACK = json.loads((ROOT / "soundtrack.json").read_text(encoding="utf-8"))
FILM_TITLES = {"vivre": "Vivre sa vie", "bande": "Bande à part", "femme": "Une femme mariée"}
FONT_ASSET = "assets/fonts/source-sans-pro-latin-400-normal.woff2"
STYLE = (ROOT / "style.css").read_text(encoding="utf-8").replace(
    FONT_ASSET,
    "data:font/woff2;base64," + b64encode((ROOT / FONT_ASSET).read_bytes()).decode("ascii"),
)
SCRIPT = (ROOT / "player.js").read_text(encoding="utf-8")


def data_uri(asset):
    path = ROOT / asset
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64encode(path.read_bytes()).decode('ascii')}"


def soundtrack_markup():
    audio = "".join(
        f'<audio id="sound-{escape(track["id"], quote=True)}" '
        f'preload="none" src="data:audio/mpeg;base64,{b64encode((ROOT / track["asset"]).read_bytes()).decode("ascii")}"></audio>'
        for track in SOUNDTRACK["tracks"]
    )
    plan = json.dumps(SOUNDTRACK["sequence"], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<div hidden aria-hidden="true">{audio}</div><script id="soundtrack-plan" type="application/json">{plan}</script>'


def lines(value):
    return "<br>".join(escape(part) for part in value.split("\n"))


def stagger_lines(value):
    return "".join(f'<span class="line">{escape(part)}</span>' for part in value.split("\n"))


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
    chapters = ['<section class="credit-film" aria-label="Vivre sa vie"><h3>Vivre sa vie</h3></section>']
    for chapter in range(1, 13):
        found = [event for event in EVENTS if event.get("chapter") == chapter and event.get("original")]
        if not found:
            continue
        lines_html = "".join(f'<p class="credit-line" lang="en">{credit_line(line)}</p>'
                             for event in found for line in CREDITS_EN[str(event["time"])].split("\n"))
        chapters.append(f'<section class="credit-chapter" aria-label="Chapter {chapter}">'
                        f'<h3>Chapter <span class="credit-number">{chapter:02}</span></h3>{lines_html}</section>')
    extra_times = {f'{event["film"]}:{event["time"]}' for event in EXTRA if event.get("original")}
    assert extra_times == set(CREDITS_EXTRA_EN), "Other film credit translations must match findings"
    for film in ("bande", "femme"):
        found = [event for event in EXTRA if event["film"] == film and event.get("original")]
        lines_html = ""
        for event in found:
            key = f'{film}:{event["time"]}'
            lines_html += f'<p class="credit-line" lang="en">{credit_line(CREDITS_EXTRA_EN[key])}</p>'
        chapters.append(f'<section class="credit-film" aria-label="{FILM_TITLES[film]}">'
                        f'<h3>{FILM_TITLES[film]}</h3>{lines_html}</section>')
    return "".join(chapters)


def beat(event, index):
    kind = event["kind"]
    chapter = event["chapter"]
    time = event["time"]
    duration = event["duration"]
    film = event.get("film", "vivre")
    attrs = (f'data-kind="{kind}" data-duration="{duration}" data-chapter="{chapter}" '
             f'data-time="{time}" data-film="{film}"')
    if kind == "intro":
        title = FILM_TITLES[film]
        return f'''<section class="beat intro-beat" {attrs} aria-label="Reading Cinema, {escape(title, quote=True)}">
          <div class="intro-copy"><h1>{escape(title)}</h1><p class="intro-author">Jean-Luc Godard</p></div>
          <span class="hint">Scroll to read ↓</span>
        </section>'''
    if kind == "text":
        display_original = event.get("displayOriginal", event["original"])
        label = f"{chapter}장" if film == "vivre" else FILM_TITLES[film]
        return f'''<section class="beat text-beat" {attrs} aria-label="{escape(label, quote=True)}, 영화 속 문자">
          <div class="copy"><p class="original" lang="fr" aria-label="{escape(event['original'].replace(chr(10), ' '), quote=True)}">{stagger_lines(display_original)}</p></div>
          <p class="translation" lang="ko">{stagger_lines(event['ko'])}</p>
        </section>'''
    if kind == "credits":
        return f'''<section class="beat credits-beat" {attrs} aria-label="장별 화면 속 문자 크레딧">
          <div class="credits-roll">{chapter_roll()}</div>
        </section>'''
    asset = event["asset"]
    alt = f"{chapter}장 {time}초 영화 원본 화면" if film == "vivre" else f"{FILM_TITLES[film]} {time}초 영화 원본 화면"
    if event.get("original"):
        alt += ": " + event["original"].replace("\n", " / ")
    reveal = ' data-reveal="true"' if event.get("reveal") else ""
    transition = f' data-transition="{escape(event.get("transition", "cut"), quote=True)}"' if kind == "photo" else ""
    flash = f' data-flash="{escape(event["flash"], quote=True)}"' if kind == "photo" and event.get("flash") else ""
    framing_value = event.get("framing", "pillarbox" if kind == "photo" and asset.startswith("assets/film/") else "")
    framing = f' data-framing="{escape(framing_value, quote=True)}"' if framing_value else ""
    caption = (f'<p class="caption" lang="ko">{lines(event["ko"])}</p>'
               if kind in ("card", "direct") else "")
    source = data_uri(asset)
    if kind == "photo" and event.get("transition") == "split":
        image = (f'<div class="split-panel split-left"><img src="{source}" alt="{escape(alt, quote=True)}" decoding="async"></div>'
                 f'<div class="split-panel split-right" aria-hidden="true"><img src="{source}" alt="" decoding="async"></div>')
    elif kind == "photo" and event.get("transition") == "splice":
        panels = []
        for part in ("top", "middle", "bottom"):
            aria = "" if part == "top" else ' aria-hidden="true"'
            image_alt = escape(alt, quote=True) if part == "top" else ""
            panels.append(f'<div class="splice-panel splice-{part}"{aria}>'
                          f'<img src="{source}" alt="{image_alt}" decoding="async"></div>')
        image = "".join(panels)
    elif kind == "photo" and event.get("transition") == "triptych":
        panels = []
        for part in ("left", "middle", "right"):
            aria = "" if part == "left" else ' aria-hidden="true"'
            image_alt = escape(alt, quote=True) if part == "left" else ""
            panels.append(f'<div class="triptych-panel triptych-{part}"{aria}>'
                          f'<img src="{source}" alt="{image_alt}" decoding="async"></div>')
        image = "".join(panels)
    elif kind == "photo" and event.get("transition") in ("dissolve", "echo"):
        ghost_source = data_uri(event["ghostAsset"])
        image = (f'<img src="{source}" alt="{escape(alt, quote=True)}" decoding="async">'
                 f'<img class="ghost-image" src="{ghost_source}" alt="" aria-hidden="true" decoding="async">')
    else:
        image = f'<img src="{source}" alt="{escape(alt, quote=True)}" decoding="async">'
    if kind == "photo" and framing_value == "document":
        image = f'<div class="document-wash" style="background-image:url({source})" aria-hidden="true"></div>' + image
    return f'''<section class="beat image-beat {kind}-beat" {attrs}{reveal}{transition}{flash}{framing} aria-label="{escape(alt, quote=True)}">
      <div class="image-window">{image}</div>
      {caption}
    </section>'''


timeline = [{"kind": "intro", "film": "vivre", "chapter": 0, "time": 0, "duration": 2.35}]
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
                "flash": event.get("flashMap", {}).get(str(i)),
            })
    else:
        timeline.append(event)
for film in ("bande", "femme"):
    timeline.append({"kind": "intro", "film": film, "chapter": 0, "time": 0, "duration": 1.35})
    timeline.extend(event for event in EXTRA if event["film"] == film)
timeline.append({"kind": "credits", "chapter": 12, "time": 5030, "duration": 9.2})

vivre_timeline = [item for item in timeline if item.get("film", "vivre") == "vivre" and item["kind"] != "credits"]
assert all(item["time"] <= next_item["time"] for item, next_item in zip(vivre_timeline, vivre_timeline[1:]))
for film in ("bande", "femme"):
    film_events = [event for event in EXTRA if event["film"] == film]
    assert all(item["time"] <= next_item["time"] for item, next_item in zip(film_events, film_events[1:]))

html = '''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#030405"><title>Reading Cinema — Vivre sa vie, Bande à part, Une femme mariée</title>
<style>
__STYLE__
</style></head><body>
<main class="screen" aria-label="Reading Cinema — 세 편의 영화 속 문자">__BEATS__</main>
<button id="sound-toggle" class="sound-toggle" type="button" aria-pressed="false" aria-label="Turn on the film soundtrack"><span class="sound-icon" aria-hidden="true">♫</span><span class="sound-label">Sound on</span></button>
__AUDIO__
<div class="runway" aria-hidden="true"></div>
<div class="exposure" aria-hidden="true"></div>
<div class="blackout" aria-hidden="true"></div>
<div class="light-leak" aria-hidden="true"></div>
<div class="vignette" aria-hidden="true"></div>
<svg class="grain" aria-hidden="true" xmlns="http://www.w3.org/2000/svg"><filter id="film-grain"><feTurbulence type="fractalNoise" baseFrequency=".65" numOctaves="3" stitchTiles="stitch" seed="5"/></filter><rect width="100%" height="100%" filter="url(#film-grain)"/></svg>
<script>
__SCRIPT__
</script></body></html>'''

output = ROOT / "index.html"
rendered = html.replace("__BEATS__", "\n".join(beat(item, i) for i, item in enumerate(timeline))).replace("__STYLE__", STYLE).replace("__AUDIO__", soundtrack_markup()).replace("__SCRIPT__", SCRIPT)
output.write_text("\n".join(line.rstrip() for line in rendered.splitlines()) + "\n", encoding="utf-8")

with (ROOT / "findings.csv").open("w", newline="", encoding="utf-8-sig") as file:
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(["film", "chapter", "time_seconds", "timecode", "kind", "original", "korean", "capture", "reason"])
    for item in EVENTS + EXTRA:
        if item.get("original"):
            seconds = item["time"]
            writer.writerow([FILM_TITLES[item.get("film", "vivre")], item["chapter"], seconds, f"{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}",
                             item["kind"], item["original"], item["ko"], item["asset"], item["reason"]])

print(f"Created {output.name}: {len(timeline)} beats, {len(CHAPTER10)-1} inherited scene frames, {output.stat().st_size:,} bytes")
