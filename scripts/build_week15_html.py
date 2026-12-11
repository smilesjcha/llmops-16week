"""Build the workshop using the course deck and presenter controls."""
import ast
import base64
from html import escape
from pathlib import Path
import re

from week15_content import CHAPTERS, SOURCES, slides
from week15_presenter_cues import CUES

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / 'week12/lecture'
PREVIOUS = ROOT / 'week13/lecture'
OUT = ROOT / 'week15/lecture'
TITLE = '기말 프로젝트와 AI 제작 사례'
HEAD = '<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'


def adapt(text):
    return (text.replace('week12', 'week15').replace('week13', 'week15')
            .replace('12주차', '15주차').replace('13주차', '15주차')
            .replace('max="56"', f'max="{len(slides)}"')
            .replace('max="64"', f'max="{len(slides)}"'))


def data_url(path, mime):
    encoded = base64.b64encode(path.read_bytes()).decode('ascii')
    return f'data:{mime};base64,{encoded}'


def note_blocks(slide):
    if slide['page'] in CUES:
        return [*CUES[slide['page']], ('질문이 나올 때', slide['question'] + '\n' + slide['answer'])]
    blocks = [('설명과 진행', slide['note']), ('확인 질문', slide['question']), ('기대 답변', slide['answer'])]
    if slide['sources']:
        blocks.append(('참고 자료', '\n'.join(SOURCES[key][0] for key in slide['sources'])))
    return blocks


def render(slide):
    number = slide['page']
    tag = 'h1' if number == 1 else 'h2'
    title = slide['title'].replace('<br>', ' ')
    modifiers = ' dark' if slide['dark'] else ''
    source = ' · '.join(
        f'<a href="{escape(SOURCES[key][1], quote=True)}">'
        f'{escape(SOURCES[key][0])}</a>' for key in slide['sources']
    ) or 'LLMOps 15주차'
    notes = '\n\n'.join(f'{label}\n{text}' for label, text in note_blocks(slide))
    return (
        f'<section class="slide{modifiers}" id="slide-{number}" data-kind="{slide["kind"]}" '
        f'data-chapter="{escape(slide["chapter"])}" aria-label="{number}페이지 {escape(title)}">'
        f'<header><{tag}>{slide["title"]}</{tag}><p class="subtitle">{escape(slide["sub"])}</p></header>'
        f'<div class="body">{slide["body"]}</div>'
        f'<footer><span class="source">{source}</span><span class="pageno">{slide["chapter"]} / {number:02}</span></footer>'
        f'<aside class="presenter-note">{escape(notes)}</aside></section>'
    )


fonts = ''.join(
    f'@font-face{{font-family:Course Pretendard;font-weight:{weight};font-display:swap;'
    f'src:url({data_url(TEMPLATE / "assets" / f"Pretendard-{style}.woff2", "font/woff2")}) format("woff2");}}'
    for weight, style in [(400,'Regular'), (700,'Bold')]
)
styles = (TEMPLATE/'deck.css').read_text() + (OUT/'layout.css').read_text() + fonts
def presenter_links(script, paragraph_name):
    original = paragraph_name + ".textContent=lines.join('\\n')"
    assert original in script
    script = script.replace(original, f"appendNoteText({paragraph_name},lines.join('\\n'))")
    detail = 'https://github.com/smilesjcha/llmops-16week/blob/main/week15/lecture/lecture-notes.md#note-'
    script = script.replace("'instructor/index.html#page-'+", f"'{detail}'+")
    return (OUT/'note-links.js').read_text() + '\n' + script


engine = presenter_links(adapt((TEMPLATE/'deck.js').read_text()), 'paragraph')
engine = re.sub(r" const slider=\$\('#sample-n'\);.*?(?= const viewer=)", '', engine, flags=re.S)
controls_ast = ast.parse((ROOT/'scripts/build_week11_html.py').read_text())
controls = next(ast.literal_eval(node.value) for node in controls_ast.body if isinstance(node,ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'controls' for t in node.targets))
controls = controls.replace('11주차','15주차').replace('예: 기권, Langfuse, 실습','예: 고양이섬, 복구, 리허설')

(OUT/'index.html').write_text(
    HEAD + f'<title>{TITLE} · 15주차</title><style>{styles}</style></head><body>'
    + '<main class="deck-shell">' + ''.join(map(render, slides)) + '</main>'
    + controls + f'<script>{engine}</script></body></html>', encoding='utf-8')
(OUT/'preview.html').write_text(
    HEAD.replace('<html lang="ko">','<html lang="ko" class="js presentation-mode">')
    + f'<meta name="robots" content="noindex"><title>15주차 장표 미리보기</title>'
    + f'<style>{styles}{(TEMPLATE/"preview.css").read_text()}</style></head>'
    + '<body><main id="preview-root" inert></main>'
    + f'<script>{adapt((TEMPLATE/"preview.js").read_text())}</script></body></html>', encoding='utf-8')
for name in ('presenter.html','presenter.css','presenter.js'):
    content = adapt((PREVIOUS/name).read_text())
    if name == 'presenter.js':
        content = presenter_links(content, 'p')
    (OUT/name).write_text(content, encoding='utf-8')

notes = ['# 15주차 발표자 노트\n', '강의 창에서 **발표자 모드**를 열고 학생에게는 강의 창만 공유합니다. 전체화면은 **P**, 목차는 **O**입니다.\n']
start = 1
for end, chapter, time in CHAPTERS:
    notes.append(f'\n## {chapter} ({time})\n\n{start}–{end}쪽\n')
    for slide in slides[start-1:end]:
        title = slide['title'].replace('<br>',' ')
        notes.append(f'\n<a id="note-{slide["page"]}"></a>\n')
        notes.append(f'\n### {slide["page"]:02}. {title}\n')
        for label, text in note_blocks(slide):
            if label == '참고 자료':
                text = ' · '.join(f'[{SOURCES[key][0]}]({SOURCES[key][1] if key != "sheet" else "../rehearsal-worksheet.md"})'
                                  for key in slide['sources'])
            notes.append(f'\n- **{label}** {text}')
        notes.append('\n')
    start = end+1
(OUT/'lecture-notes.md').write_text('\n'.join(notes).rstrip() + '\n', encoding='utf-8')
print(f'Built {len(slides)} slides and presenter view')
