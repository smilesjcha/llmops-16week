"""Render the standalone public assignment page with Mistune 3."""
from pathlib import Path

import mistune


ASSIGNMENT = Path(__file__).resolve().parents[1] / 'week14/assignment'
SELF_LINK = '[학생용 과제 페이지](https://smilesjcha.github.io/llmops-16week/week14/assignment/) · '
HEADINGS = {
    '첫째 주 · 현업 사례와 안전 기준': 'week-one',
    '둘째 주 · 같은 조건에서 변경 하나 비교': 'week-two',
    '제출물 · 운영 판단 메모': 'submission',
}

source = (ASSIGNMENT / 'README.md').read_text(encoding='utf-8').replace(SELF_LINK, '')
render = mistune.create_markdown(escape=False, plugins=['table'])
hero, week_one, rest = render(source).partition('<h2>첫째 주 · 현업 사례와 안전 기준</h2>')
assert week_one
body = week_one + rest
for title, anchor in HEADINGS.items():
    heading = f'<h2>{title}</h2>'
    assert body.count(heading) == 1
    body = body.replace(heading, f'<h2 id="{anchor}">{title}</h2>')
body = body.replace('<table>', '<div class="table-wrap" tabindex="0"><table>')
body = body.replace('</table>', '</table></div>')

page = '''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="2주 동안 공개 운영 사례를 읽고 동일한 안전 기준으로 상담 AI의 개선안을 검증하는 LLMOps 과제">
<title>14주차 과제 · 상담 AI 운영 개선 검토</title>
<style>
:root { color-scheme: light; --ink: #151f31; --blue: #163c76; --muted: #455573; --line: #d5dfed; --paper: #f5f8fe; --navy: #111e35; }
* { box-sizing: border-box; }
body { margin: 0; background: #fff; color: var(--ink); font: 1rem/1.75 system-ui, -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif; word-break: keep-all; overflow-wrap: anywhere; }
a { color: var(--blue); text-underline-offset: .18em; }
a:hover { text-decoration-thickness: 2px; }
:focus-visible { outline: 3px solid #4b83dc; outline-offset: 3px; }
.shell { width: min(100% - 2.5rem, 67rem); margin-inline: auto; }
.mast { background: var(--navy); color: white; padding: clamp(2rem, 6vw, 4rem) 0 2.25rem; }
.mast h1 { max-width: 20ch; margin: 0 0 .65rem; font-size: clamp(2rem, 5vw, 3.5rem); line-height: 1.15; letter-spacing: -.045em; }
.mast p { max-width: 75ch; margin: .75rem 0; color: #e0e9f8; }
.mast strong, .mast a { color: #fff; }
nav { border-bottom: 1px solid var(--line); }
nav .shell { padding-block: .8rem; display: flex; flex-wrap: wrap; gap: .35rem 1.5rem; }
nav a { font-weight: 700; }
main { padding-block: 2rem 4rem; }
main h2 { margin: 2.8rem 0 .8rem; border-top: 1px solid var(--line); padding-top: 1.55rem; font-size: clamp(1.45rem, 3vw, 2rem); line-height: 1.3; letter-spacing: -.03em; }
main p { margin: 1rem 0; }
.flow { margin: 0; padding: 0; list-style: none; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .65rem; }
.flow li { min-width: 0; padding: .85rem 1rem; margin: 0; background: var(--paper); border-top: 2px solid var(--blue); }
.flow b { display: block; margin-bottom: .25rem; color: var(--blue); }
.flow span { display: block; font-size: .94rem; color: var(--muted); }
.table-wrap { overflow-x: auto; margin: 1.2rem 0; border: 1px solid var(--line); border-radius: .35rem; }
table { width: 100%; border-collapse: collapse; min-width: 32rem; text-align: left; }
th, td { padding: .62rem .85rem; border-bottom: 1px solid var(--line); vertical-align: top; }
th { background: var(--paper); color: var(--blue); }
td:first-child { font-weight: 650; }
tr:last-child td { border-bottom: 0; }
li { margin-block: .45rem; }
code { background: var(--paper); border-radius: .2rem; padding: .08em .22em; overflow-wrap: anywhere; }
@media (max-width: 39rem) {
  .shell { width: calc(100% - 1.8rem); }
  .flow { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media print {
  body, .mast, .mast p, .mast a, .mast strong { color: #111; background: white; }
  .mast, main { padding-block: 0; }
  .shell { width: 100%; }
  nav { display: none; }
  .table-wrap { overflow: visible; }
  table { min-width: 0; }
  h2, tr, .flow { break-inside: avoid; }
  h2 { break-after: avoid; }
}
</style>
</head>
<body>
<header class="mast"><div class="shell">
__HERO__
</div></header>
<nav aria-label="과제 구성"><div class="shell">
  <a href="#week-one">첫째 주 사례·기준</a>
  <a href="#week-two">둘째 주 실습·비교</a>
  <a href="#submission">제출물·평가</a>
</div></nav>
<main class="shell">
<ol class="flow" aria-label="상담 응답의 검사 순서">
  <li><b>01 입력·문서</b><span>위험 신호 확인 · 의심 문서 검토</span></li>
  <li><b>02 권한·근거</b><span>본인 주문 확인 · 공개 규정만 제공</span></li>
  <li><b>03 생성·응답 검사</b><span>민감정보·형식·답변 의미 확인</span></li>
  <li><b>04 표시·감사</b><span>답변 또는 임시 안내 · 판단 근거 기록</span></li>
</ol>
__BODY__
</main>
</body>
</html>
'''

(ASSIGNMENT / 'index.html').write_text(
    page.replace('__HERO__', hero).replace('__BODY__', body), encoding='utf-8'
)
