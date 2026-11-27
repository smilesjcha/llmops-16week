"""Build Week 14 HTML, presenter views, and accessible narrated playback."""
import ast
import base64
from html import escape
import json
from pathlib import Path
import re

from week14_content import slides


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'week14/lecture'
PREVIOUS = ROOT / 'week13/lecture'
TEMPLATE = ROOT / 'week12/lecture'
TITLE = 'LLM 서비스의 비용·지연시간·용량 계획'
HEAD = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
NARRATION = '''<section id="narration-panel" aria-label="장표별 강의 음성">
<div class="narration-tools">
<button id="watch-auto" aria-pressed="false">연속 재생</button>
<button id="watch-slide">현재 장표 듣기</button>
<audio id="narrator" controls preload="metadata" aria-label="현재 장표 내레이션"></audio>
<label for="narration-speed">배속</label><select id="narration-speed"><option value="1">1×</option><option value="1.25">1.25×</option><option value="1.5">1.5×</option><option value="2">2×</option></select>
<button id="narration-subs" aria-pressed="true">자막 켜짐</button>
<button id="resume-lesson" hidden>해설 이어 보기</button>
</div><p class="narration-status" id="narration-status" aria-live="polite"></p><p class="narration-caption" id="narration-caption"></p></section>
<p class="presentation-caption" id="presentation-caption" aria-hidden="true"></p>'''


def adapt(text):
    return text.replace('week12','week14').replace('week13','week14').replace(
        '13주차','14주차').replace('max="56"','max="48"').replace('max="64"','max="48"')


font = ''
for weight, style in ((400,'Regular'),(700,'Bold')):
    data = base64.b64encode((TEMPLATE/'assets'/f'Pretendard-{style}.woff2').read_bytes()).decode()
    font += f'@font-face{{font-family:Course Pretendard;font-weight:{weight};font-display:swap;src:url(data:font/woff2;base64,{data}) format("woff2");}}'
css = (TEMPLATE/'deck.css').read_text().replace('64-page','48-page') + '\n' + (OUT/'layout.css').read_text() + font
ast_tree = ast.parse((ROOT/'scripts/build_week11_html.py').read_text())
controls = next(ast.literal_eval(n.value) for n in ast_tree.body if isinstance(n,ast.Assign)
                and any(isinstance(t,ast.Name) and t.id=='controls' for t in n.targets))
controls = controls.replace('11주차','14주차').replace('예: 기권, Langfuse, 실습','예: 대기열, p95, 실습')
engine = adapt((TEMPLATE/'deck.js').read_text())
engine = re.sub(r" const slider=\$\('#sample-n'\);.*?(?= const viewer=)", '',engine, flags=re.S)
engine = engine.replace('(innerHeight-144)/810','(innerHeight-261)/810')
engine = engine.replace("rememberPresenter(update?'#slide-'+(current+1):location.href);",
                        "rememberPresenter(update?'#slide-'+(current+1):location.href);\n"
                        "  window.dispatchEvent(new CustomEvent('course-slide',{detail:{page:current+1}}));")
manifest_file=OUT/'audio/manifest.json'
track_list=json.loads(manifest_file.read_text()) if manifest_file.exists() else [{'page':s['page'],'cues':[]} for s in slides]
assert len(track_list)==len(slides)
for s,t in zip(slides,track_list):
    assert s['page']==t['page']
    if t['cues']:
        assert s['narration']==[c['text'] for c in t['cues']]
narration_data=json.dumps(track_list,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')


def render(s):
    page=s['page']
    tag='h1' if page==1 else 'h2'
    heading=escape(s['title']).replace('의 비용', '의<br>비용', 1) if page==1 else escape(s['title'])
    source='수업용 사례 · 14주차'
    if s['source']:
        label,url=s['source']
        source=f'<a href="{escape(url,quote=True)}" target="_blank" rel="noopener">{escape(label)}</a>'
    note='설명 원고\n'+'\n'.join(s['narration'])
    return (f'<section class="slide{" dark" if s["dark"] else ""}" id="slide-{page}" data-chapter="{escape(s["chapter"])}" '
            f'aria-label="{page}페이지 {escape(s["title"])}"><header><{tag}>{heading}</{tag}>'
            f'<p class="subtitle">{escape(s["sub"])}</p></header><div class="body">{s["body"]}</div>'
            f'<footer><span class="source">{source}</span><span class="pageno">{s["chapter"]} / {page:02}</span></footer>'
            f'<aside class="presenter-note">{escape(note)}</aside></section>')


(OUT/'index.html').write_text(
    HEAD+f'<title>{TITLE} · 14주차</title><style>{css}</style></head><body>'+NARRATION+
    '<main class="deck-shell">'+''.join(render(s) for s in slides)+'</main>'+controls+
    f'<script type="application/json" id="narration-data">{narration_data}</script>'+
    f'<script>{engine}</script><script>{(OUT/"narration.js").read_text()}</script></body></html>',encoding='utf-8')
(OUT/'preview.html').write_text(
    HEAD.replace('<html lang="ko">','<html lang="ko" class="js presentation-mode">')+
    '<meta name="robots" content="noindex"><title>14주차 장표 미리보기</title>'+
    f'<style>{css}{(TEMPLATE/"preview.css").read_text()}</style></head><body><main id="preview-root" inert></main>'+
    f'<script>{adapt((TEMPLATE/"preview.js").read_text())}</script></body></html>',encoding='utf-8')
for name in ('presenter.html','presenter.js','presenter.css'):
    (OUT/name).write_text(adapt((PREVIOUS/name).read_text()),encoding='utf-8')
(OUT/'slide-manifest.json').write_text(json.dumps([{k:v for k,v in s.items() if k!='body'} for s in slides],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(OUT/'lecture-notes.md').write_text('# 14주차 내레이션 원고\n\n'+'\n\n'.join(
    f"## {s['page']:02}. {s['title']}\n\n"+'\n\n'.join(s['narration']) for s in slides)+'\n',encoding='utf-8')
instructor=OUT/'instructor'
instructor.mkdir(exist_ok=True)
(instructor/'handbook.css').write_text((PREVIOUS/'instructor/handbook.css').read_text(),encoding='utf-8')
(instructor/'index.html').write_text(
    HEAD+'<title>14주차 · 내레이션 원고</title><link rel="stylesheet" href="handbook.css"></head><body>'+
    '<header class="masthead"><a href="../">14주차 강의안</a><a href="../#slide-30">자율 실습</a></header>'+
    '<main><header class="intro"><h1>장표별 내레이션 원고</h1><p>14주차 · 비용·지연시간·용량 계획</p></header><section>'+
    ''.join(f'<article id="page-{s["page"]}"><h3>{s["page"]:02}. {escape(s["title"])}</h3>'
            f'<a href="../#slide-{s["page"]}">장표 열기</a>'+''.join('<p>'+escape(p)+'</p>' for p in s['narration'])+'</article>'
            for s in slides)+'</section></main></body></html>',encoding='utf-8')
print(f'Built {len(slides)} slides; {sum(bool(t["cues"]) for t in track_list)} narrated tracks')
