"""Render the HTML and presenter notes using the established course controls."""
import ast
import base64
from html import escape
import json
from pathlib import Path
import re

from week13_content import SOURCES, slides
from week13_lab_notes import CELLS, TRACES, cell_text, cell_title, lab_blocks, trace_text


ROOT = Path(__file__).resolve().parents[1]
PREVIOUS = ROOT / "week12/lecture"
OUT = ROOT / "week13/lecture"
TITLE = "LLM 서비스의 안전성과 운영 정책"
NOTES = [
    ("message", "핵심 메시지"), ("talk", "설명 예시"), ("point", "화면 짚기"),
    ("question", "확인 질문"), ("answer", "기대 답변"),
]
HEAD = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'


def adapt(text):
    return text.replace("week12", "week13").replace("12주차", "13주차").replace('max="64"', f'max="{len(slides)}"')


def embed(path, mime):
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def plain_title(value):
    return value.replace("<br>", " ")


def image_data(body):
    return re.sub(r'(?<=src=")assets/([\w-]+\.png)(?=")',
                  lambda m: embed(OUT / "assets" / m[1], "image/png"), body)


def notes_for(s):
    return lab_blocks(s["page"]) + [(label, s[key]) for key, label in NOTES]


def render_note(label, text):
    body = "<br>".join(escape(line) for line in text.splitlines())
    return f'<section class="note-block"><h4>{escape(label)}</h4><p>{body}</p></section>'


assets_css = (OUT / "layout.css").read_text()
fonts = "".join(
    f"@font-face{{font-family:Course Pretendard;font-weight:{weight};font-display:swap;"
    f"src:url({embed(PREVIOUS / 'assets' / f'Pretendard-{style}.woff2', 'font/woff2')}) format('woff2');}}"
    for weight, style in [(400, "Regular"), (700, "Bold")]
)
css = (PREVIOUS / "deck.css").read_text() + assets_css + fonts
tree = ast.parse((ROOT / "scripts/build_week11_html.py").read_text())
controls = next(
    ast.literal_eval(n.value) for n in tree.body
    if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "controls" for t in n.targets)
)
controls = controls.replace("11주차", "13주차").replace("예: 기권, Langfuse, 실습", "예: 429, 권한, 감사")
deck = adapt((PREVIOUS / "deck.js").read_text())
# The audience and presenter engine is shared. Week 12's sample-size illustration is specific to that deck.
deck = re.sub(r" const slider=\$\('#sample-n'\);.*?(?= const viewer=)", "", deck, flags=re.S)


def render_slide(s):
    page = s["page"]
    tag = "h1" if page == 1 else "h2"
    source = " · ".join(
        f'<a href="{escape(SOURCES[k][1], quote=True)}" target="_blank" rel="noopener">{escape(SOURCES[k][0])}</a>'
        for k in s["sources"]
    ) or "수업용 사례 · 13주차"
    notes = "\n\n".join(label + "\n" + text for label, text in notes_for(s))
    dark = " dark" if s["dark"] else ""
    return (
        f'<section class="slide{dark}" id="slide-{page}" data-kind="{s["kind"]}" data-chapter="{escape(s["chapter"])}" '
        f'aria-label="{page}페이지 {escape(plain_title(s["title"]))}"><header><{tag}>{s["title"]}</{tag}>'
        f'<p class="subtitle">{escape(s["sub"])}</p></header><div class="body">{image_data(s["body"])}</div>'
        f'<footer><span class="source">{source}</span><span class="pageno">{s["chapter"]} / {page:02}</span></footer>'
        f'<aside class="presenter-note">{escape(notes)}</aside></section>'
    )


(OUT / "index.html").write_text(
    HEAD + f"<title>{TITLE} · 13주차</title><style>{css}</style></head>"
    '<body><main class="deck-shell">' + "".join(map(render_slide, slides))
    + f"</main>{controls}<script>{deck}</script></body></html>", encoding="utf-8",
)
(OUT / "preview.html").write_text(
    HEAD.replace('<html lang="ko">', '<html lang="ko" class="js presentation-mode">')
    + '<meta name="robots" content="noindex"><title>13주차 장표 미리보기</title>'
    + f'<style>{css}{(PREVIOUS / "preview.css").read_text()}</style></head>'
    + '<body><main id="preview-root" inert></main>'
    + f'<script>{adapt((PREVIOUS / "preview.js").read_text())}</script></body></html>', encoding="utf-8",
)
for name in ("presenter.html", "presenter.css", "presenter.js"):
    content = adapt((PREVIOUS / name).read_text())
    if name == "presenter.css":
        content = content.replace("#notes section:first-child p{font-size:1.15em;line-height:1.5;font-weight:700}", "")
        content += "\n#notes p{white-space:pre-line}\n"
    (OUT / name).write_text(content, encoding="utf-8")
(OUT / "slide-manifest.json").write_text(
    json.dumps([{k: v for k, v in s.items() if k != "body"} for s in slides], ensure_ascii=False, indent=2)
    + "\n", encoding="utf-8",
)
(OUT / "lecture-notes.md").write_text(
    "# 13주차 페이지별 설명 노트\n\n"
    + "\n".join(
        f'## {s["page"]:02}. {plain_title(s["title"])}\n\n'
        + "\n\n".join(f'**{label}**\n\n' + "\n".join(f'- {line}' for line in text.splitlines())
                      if "\n" in text else f'**{label}** · {text}' for label, text in notes_for(s))
        + "\n" for s in slides
    ), encoding="utf-8",
)

instructor = OUT / "instructor"
instructor.mkdir(exist_ok=True)
(instructor / "handbook.css").write_text(
    (PREVIOUS / "instructor/handbook.css").read_text().replace("../assets/Pretendard", "../../../week12/lecture/assets/Pretendard"),
    encoding="utf-8",
)
intro = """
<header class="masthead"><a href="../">13주차 강의안</a><a href="https://github.com/smilesjcha/llmops-16week/blob/main/week13/lab/README.md">VS Code 실습</a></header>
<main><header class="intro"><p>13주차 · 100분</p><h1>LLM 서비스의 안전성과 운영 정책</h1>
<p class="lead">권한 · 개인정보 · 감사 기록 · 공급자 오류 대응</p></header>
<nav class="local-nav"><a href="#plan">수업 진행</a><a href="#lab-cells">실습 셀별 진행</a><a href="#langfuse-demo">Langfuse 시연</a><a href="#overview">페이지별 핵심</a><a href="#page-notes">설명 노트</a></nav>
<section id="plan"><h2>100분 진행</h2><p>0–8분 공개 범위 → 8–20분 신뢰 경계 → 20–33분 안전 정책 → 33–53분 공급자 오류와 필터 → 53–85분 실습 → 85–100분 운영 책임과 Q&amp;A.</p>
<p>40쪽에서 VS Code로 전환합니다. 01은 학생과 함께, 02는 교수 시연 후 개별 재현. C01 실제 응답의 수령일·조건을 확인하고 C02와 C03에 모델 호출 기록이 없는지 비교합니다.</p>
<p>강의 창에서 발표자 모드를 열고, 온라인 회의에는 강의 창만 공유합니다. P는 전체화면, Esc는 종료, O는 목차입니다.</p></section>
"""
overview = "".join(
    f'<tr><td>{s["page"]:02}</td><td><a href="#page-{s["page"]}">{escape(plain_title(s["title"]))}</a></td><td>{escape(s["message"])}</td></tr>'
    for s in slides
)
sections = "".join(
    f'<article id="page-{s["page"]}"><h3>{s["page"]:02}. {escape(plain_title(s["title"]))}</h3>'
    f'<a href="../index.html#slide-{s["page"]}">장표 열기</a>'
    + "".join(render_note(label, text) for label, text in notes_for(s))
    + "</article>" for s in slides
)
lab_sections = ['<section id="lab-cells"><h2>VS Code 실습 셀별 진행</h2>']
for book, title in (("01", "권한·개인정보·오류 응답"), ("02", "실제 Ollama와 Langfuse")):
    lab_sections.append(f"<h3>{book}번 · {title}</h3>")
    for number, note in enumerate(CELLS[book], 1):
        lab_sections.append(render_note(
            f"{cell_title(book, number)} · 강의안 {note.slide}쪽", cell_text(note),
        ))
lab_sections.append('<h3 id="langfuse-demo">Langfuse 화면 시연</h3><p>02번 코드 셀 4에서 서버 저장을 확인한 뒤 이번 실행의 링크를 엽니다.</p>')
lab_sections.extend(render_note(trace.case, trace_text(trace)) for trace in TRACES)
lab_sections.append("</section>")
(instructor / "index.html").write_text(
    HEAD + '<title>13주차 · 강의 준비</title><link rel="stylesheet" href="handbook.css"></head><body>' + intro
    + "".join(lab_sections)
    + '<section id="overview"><h2>페이지별 핵심</h2><div class="table-scroll"><table>'
    + "<thead><tr><th>쪽</th><th>장표</th><th>전달할 한 문장</th></tr></thead><tbody>"
    + overview + '</tbody></table></div></section><section id="page-notes"><h2>설명 노트</h2>'
    + sections + "</section></main></body></html>", encoding="utf-8",
)
print(f"Built {len(slides)} slides and presenter views")
