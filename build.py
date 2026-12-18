"""Build the standalone Reading Cinema site and its film-text finding list."""

from base64 import b64encode
import csv
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVENTS = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
CHAPTER10 = json.loads((ROOT / "chapter10.json").read_text(encoding="utf-8"))


def data_uri(asset):
    path = ROOT / asset
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{b64encode(path.read_bytes()).decode('ascii')}"


def lines(value):
    return "<br>".join(escape(part) for part in value.split("\n"))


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
        return f'''<section class="beat text-beat" {attrs} aria-label="{chapter}장, 영화 속 문자">
          <div class="ornate" aria-hidden="true">{corners}</div>
          <div class="copy"><p class="original" lang="fr">{lines(event['original'])}</p>
          <p class="translation" lang="ko">{lines(event['ko'])}</p></div>
        </section>'''
    asset = event["asset"]
    alt = f"{chapter}장 {time}초 영화 원본 화면"
    if event.get("original"):
        alt += ": " + event["original"].replace("\n", " / ")
    reveal = ' data-reveal="true"' if event.get("reveal") else ""
    caption = (f'<p class="caption" lang="ko">{lines(event["ko"])}</p>'
               if kind in ("card", "direct") else "")
    hint = '<span class="hint">SCROLL TO READ ↓</span>' if index == 0 else ""
    return f'''<section class="beat image-beat {kind}-beat" {attrs}{reveal} aria-label="{escape(alt, quote=True)}">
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
            })
    else:
        timeline.append(event)

assert all(item["time"] <= next_item["time"] for item, next_item in zip(timeline, timeline[1:]))

html = '''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#030405"><title>Reading Cinema — Vivre sa vie</title>
<style>
*{box-sizing:border-box}html{scrollbar-color:#444 #030405}body{margin:0;background:#030405;color:#f4f0e9;-webkit-font-smoothing:antialiased;overscroll-behavior-y:none}::selection{color:#fff;background:#73354b}
.screen{position:fixed;inset:0;overflow:hidden;background:#030405;isolation:isolate}.beat{position:absolute;inset:0;display:none;overflow:hidden;opacity:0;will-change:opacity}.beat.visible{display:flex}
.text-beat{align-items:center;justify-content:center;text-align:center}.copy{position:relative;z-index:1;width:min(58vw,870px);display:grid;gap:1.05em;justify-items:center;will-change:transform}.original{width:100%;margin:0;font:400 clamp(25px,3.25vw,54px)/1.34 Georgia,'Times New Roman',serif;text-wrap:balance}.translation{width:100%;margin:0;color:#bcb7b1;font:400 clamp(15px,1.38vw,22px)/1.5 Georgia,'Noto Serif CJK KR','AppleMyungjo',serif;letter-spacing:-.035em;word-break:keep-all}
.ornate{position:absolute;width:min(70vw,1200px);height:82vh;border:1px solid #dfddda;box-shadow:0 0 0 8px #030405,0 0 0 9px #dfddda;pointer-events:none;opacity:.9;will-change:transform,opacity}.ornate:before{content:'';position:absolute;inset:8px;border:1px solid #dfddda}.corner{position:absolute;width:100px;height:100px;color:#dfddda}.corner svg{display:block;width:100%;height:100%}.corner.tl{top:-28px;left:-28px}.corner.tr{top:-28px;right:-28px;transform:rotate(90deg)}.corner.br{bottom:-28px;right:-28px;transform:rotate(180deg)}.corner.bl{bottom:-28px;left:-28px;transform:rotate(270deg)}
.image-beat{align-items:center;justify-content:center}.image-window{position:relative;width:min(100vw,133.333vh);height:100vh;overflow:hidden;will-change:transform}.image-window img{width:100%;height:100%;object-fit:cover;object-position:center;display:block}.card-beat .image-window{width:100vw}.card-beat .image-window img{object-fit:contain}.caption{position:absolute;bottom:6.5vh;left:5vw;right:5vw;margin:0;text-align:center;color:#dedbd6;font:400 clamp(15px,1.35vw,21px)/1.5 Georgia,'Noto Serif CJK KR','AppleMyungjo',serif;text-shadow:0 1px 9px #000;word-break:keep-all;will-change:opacity}.direct-beat .caption{color:#fff;background:#030405cf;width:max-content;max-width:85vw;margin-inline:auto;padding:5px 15px;bottom:4vh}.hint{position:absolute;bottom:2.2vh;left:0;right:0;text-align:center;color:#b9b6b1;font:10px/1.4 Georgia,'Times New Roman',serif;letter-spacing:.17em}
.flash{position:fixed;inset:0;z-index:20;background:#fff;opacity:0;pointer-events:none}.flash.burst{animation:flash .22s ease-out both}@keyframes flash{0%{opacity:0}12%{opacity:.88}45%{opacity:.4}100%{opacity:0}}
.chapter-indicator{position:fixed;z-index:5;top:20px;left:24px;color:#aea9a1;font:11px/1.2 Georgia,'Times New Roman',serif;letter-spacing:.17em;pointer-events:none;mix-blend-mode:difference}.progress{position:fixed;z-index:5;bottom:0;left:0;height:2px;background:#c6c0b7;transform-origin:left center;transform:scaleX(0);pointer-events:none}
@media(max-width:700px){.ornate{width:83vw;height:77vh;box-shadow:0 0 0 5px #030405,0 0 0 6px #dfddda}.ornate:before{inset:5px}.corner{width:53px;height:53px}.corner.tl{top:-17px;left:-17px}.corner.tr{top:-17px;right:-17px}.corner.br{bottom:-17px;right:-17px}.corner.bl{bottom:-17px;left:-17px}.copy{width:71vw;gap:1.2em}.original{font-size:clamp(20px,5.1vw,34px)}.translation{font-size:clamp(14px,3.3vw,20px)}.caption{font-size:14px}.image-window{width:min(100vw,133.333vh)}.chapter-indicator{top:12px;left:14px}}
@media(prefers-reduced-motion:reduce){.flash{display:none}}
</style></head><body>
<main class="screen" aria-label="Reading Cinema — 비브르 사 비의 화면 속 문자">__BEATS__</main>
<div class="runway" aria-hidden="true"></div><div class="flash" aria-hidden="true"></div>
<div class="chapter-indicator" aria-hidden="true"><span id="chapter">01</span> / 12</div><div class="progress" aria-hidden="true"></div>
<script>
const beats=[...document.querySelectorAll('.beat')];
const durations=beats.map(beat=>Number(beat.dataset.duration));
const starts=[];let total=0;for(const d of durations){starts.push(total);total+=d}
const runway=document.querySelector('.runway'),flash=document.querySelector('.flash');
const progress=document.querySelector('.progress'),chapter=document.querySelector('#chapter');
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
let active=-1,scheduled=false;
const clamp=x=>Math.max(0,Math.min(1,x));
function flashPhoto(index){
 if(reduced||index===0||beats[index].dataset.kind!=='photo')return;
 const previousKind=beats[index-1].dataset.kind;
 if(!['text','card','direct'].includes(previousKind))return;
 flash.classList.remove('burst');void flash.offsetWidth;flash.classList.add('burst');
}
function render(){
 const u=scrollY/innerHeight;
 let index=beats.length-1;
 for(let i=0;i<beats.length;i++){if(u<starts[i]+durations[i]){index=i;break}}
 const beat=beats[index];
 if(index!==active){
  if(active>=0){beats[active].classList.remove('visible');beats[active].style.opacity=0}
  beat.classList.add('visible');if(active>=0)flashPhoto(index);active=index;
  chapter.textContent=String(beat.dataset.chapter).padStart(2,'0');
 }
 const p=clamp((u-starts[index])/durations[index]);
 const enter=index===0?1:clamp(p/.16),leave=clamp((1-p)/.17);
 beat.style.opacity=reduced?1:Math.min(enter,leave);
 if(beat.dataset.kind==='text'){
  const frame=beat.querySelector('.ornate'),original=beat.querySelector('.original'),translation=beat.querySelector('.translation');
  frame.style.transform=reduced?'none':`scale(${(.95+.08*p).toFixed(4)})`;
  frame.style.opacity=reduced?1:clamp(p/.15);
  original.style.opacity=reduced?1:clamp((p-.06)/.16);
  translation.style.opacity=reduced?1:clamp((p-.2)/.18);
  beat.querySelector('.copy').style.transform=reduced?'none':`translateY(${((1-p)*10).toFixed(2)}px)`;
 }else{
  const win=beat.querySelector('.image-window');
  const reveal=beat.dataset.reveal==='true';
  const zoom=beat.dataset.kind==='card' ? (1.0+.07*p) : (reveal ? (.58+.68*p) : (1.0+.2*p));
  win.style.transform=reduced?'none':`scale(${zoom.toFixed(4)})`;
  const caption=beat.querySelector('.caption');
  if(caption)caption.style.opacity=reduced?1:clamp((p-.16)/.18);
 }
 progress.style.transform=`scaleX(${clamp(u/total)})`;
 scheduled=false;
}
function size(){runway.style.height=Math.ceil((total+1)*innerHeight)+'px';render()}
addEventListener('scroll',()=>{if(!scheduled){scheduled=true;requestAnimationFrame(render)}},{passive:true});
addEventListener('resize',size);size();
</script></body></html>'''

output = ROOT / "index.html"
output.write_text(html.replace("__BEATS__", "\n".join(beat(item, i) for i, item in enumerate(timeline))), encoding="utf-8")

with (ROOT / "findings.csv").open("w", newline="", encoding="utf-8-sig") as file:
    writer = csv.writer(file)
    writer.writerow(["chapter", "time_seconds", "timecode", "kind", "original", "korean", "capture", "reason"])
    for item in EVENTS:
        if item.get("original"):
            seconds = item["time"]
            writer.writerow([item["chapter"], seconds, f"{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}",
                             item["kind"], item["original"], item["ko"], item["asset"], item["reason"]])

print(f"Created {output.name}: {len(timeline)} beats, {len(CHAPTER10)-1} inherited scene frames, {output.stat().st_size:,} bytes")
