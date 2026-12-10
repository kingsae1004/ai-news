#!/usr/bin/env python3
"""AI 뉴스 페이지 생성기.

data/YYYY-MM-DD.json 파일들을 읽어 index.html 과 d-day-0.html ~ d-day-30.html 을 만든다.
- 가장 최근 날짜(또는 --today 로 준 날짜)가 D-0
- D-30 보다 오래된 데이터와 페이지는 지운다 (Git 히스토리에는 남음)
- 스타일은 assets/site.css 하나를 모든 페이지가 같이 쓴다
- 머리(head), 이동 링크, 목록 한 줄, 달력, 바닥글은 아래 공통 함수로 만든다

사용법: python3 build.py [--today 2026-12-10]
"""
import argparse
import calendar
import datetime as dt
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "data"
KEEP_DAYS = 31
SITE_NAME = "AI 쪽에서 있었던 일"
REPO_URL = "https://github.com/kingsae1004/ai-news"
WEEKDAYS = "월화수목금토일"

CATEGORIES = [
    ("model", "모델과 연구"),
    ("product", "제품과 도구"),
    ("industry", "업계와 정책"),
    ("essay", "생각해 볼 글"),
    ("video", "영상과 SNS"),
    ("showgn", "국내 개발자가 만든 것"),
]

e = html.escape


# ── 작은 도우미 ─────────────────────────────────────────────

def lede_html(text):
    """**강조** 를 형광펜으로."""
    return re.sub(r"\*\*(.+?)\*\*", lambda m: f"<mark>{m.group(1)}</mark>", e(text))


def kdate(d, weekday=True):
    s = f"{d.month}월 {d.day}일"
    return f"{s} {WEEKDAYS[d.weekday()]}요일" if weekday else s


def day_file(today, d):
    return f"d-day-{(today - d).days}.html"


def indent(text, n):
    pad = " " * n
    return "\n".join(pad + line if line else line for line in text.split("\n"))


# ── 공통 컴포넌트 ──────────────────────────────────────────

def head(title, description=""):
    desc = f'\n<meta name="description" content="{e(description)}">' if description else ""
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>{desc}
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="icon" href="assets/logo.svg" type="image/svg+xml">
<link rel="icon" href="assets/favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<meta name="theme-color" content="#fdfdfb" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#1b1e24" media="(prefers-color-scheme: dark)">
<meta property="og:title" content="{e(title)}">
<meta property="og:image" content="assets/logo-512.png">
<link rel="preload" href="fonts/KakaoSmallSans-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<div class="page">

  <a class="brand" href="index.html"><img src="assets/logo.svg" width="32" height="32" alt="">{SITE_NAME}</a>
"""


def top_nav(*links, label="이동"):
    """links: (href 또는 None, 글자). href 가 None 이면 흐린 글자로."""
    parts = [f'<a href="{href}">{e(text)}</a>' if href else f'<span class="off">{e(text)}</span>'
             for href, text in links]
    return f'  <nav class="top" aria-label="{label}">\n' + "\n".join("    " + p for p in parts) + "\n  </nav>\n"


def masthead(heading, when, lede):
    return f"""
  <h1>{heading}</h1>
  <p class="when">{when}</p>

  <p class="lede">{lede}</p>
"""


def row(side, body_lines, extra_class=""):
    """목록 한 줄: 왼쪽 메타 + 오른쪽 본문. 기사와 날짜 목록이 같이 쓴다."""
    cls = f"row {extra_class}".strip()
    body = "\n".join("      " + line for line in body_lines)
    return (f'  <article class="{cls}">\n'
            f'    <div class="side">{side}</div>\n'
            f'    <div class="body">\n{body}\n    </div>\n'
            f'  </article>')


def calendar_section(today, available, current=None, title="지난 소식"):
    first = today - dt.timedelta(days=KEEP_DAYS - 1)
    months = []
    y, m = first.year, first.month
    while (y, m) <= (today.year, today.month):
        months.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    cal = calendar.Calendar(firstweekday=6)  # 일요일 시작
    blocks = []
    for y, m in months:
        cells = ["".join(f'<span class="dow">{w}</span>' for w in "일월화수목금토")]
        for d in cal.itermonthdates(y, m):
            if d.month != m:
                cells.append("<span></span>")
            elif d in available:
                marked = d == (current or today)
                cls = ' class="today"' if marked else ""
                aria = ' aria-current="page"' if current and d == current else ""
                cells.append(f'<a{cls} href="{day_file(today, d)}"{aria}>{d.day}</a>')
            else:
                cells.append(f"<span>{d.day}</span>")
        label = f"{y}년 {m}월" if y != today.year else f"{m}월"
        blocks.append(f'      <div class="month">\n        <b>{label}</b>\n'
                      f'        <div class="grid">{"".join(cells)}</div>\n      </div>')
    return f"""
  <section class="cal" aria-label="{title}">
    <h2>{title}</h2>
    <div class="months">
{chr(10).join(blocks)}
    </div>
    <p>최근 31일치만 남겨둡니다. 그보다 오래된 날은 저장소 커밋 기록에서 볼 수 있어요.</p>
  </section>
"""


def footer(year, note):
    return f"""
  <footer>
    <p>{note}</p>
    <p class="copy">© {year} kingsae (<a href="mailto:kingsae1004@gmail.com">kingsae1004@gmail.com</a>)</p>
  </footer>
</div>
</body>
</html>
"""


# ── 페이지 조각 ────────────────────────────────────────────

def item_row(it):
    url = it.get("url") or it["topic"]
    side = e(it.get("source", "GeekNews")).replace(" · ", "<br>")
    if it.get("points"):
        side += f"<br>{it['points']}점"
    lines = [f'<h3><a href="{e(url)}" target="_blank" rel="noopener">{e(it["title"])}</a></h3>']
    if it.get("desc"):
        lines.append(f'<p>{e(it["desc"])}</p>')
    if it.get("topic") and it["topic"] != url:
        lines.append(f'<p class="sub"><a href="{e(it["topic"])}" target="_blank" rel="noopener">GeekNews 토론 보기</a></p>')
    return row(side, lines, "item")


def day_row(today, d, data):
    n = (today - d).days
    rel = "오늘" if n == 0 else ("어제" if n == 1 else f"{n}일 전")
    href = day_file(today, d)
    side = f'<a href="{href}">{kdate(d, False)}</a><br>{WEEKDAYS[d.weekday()]}요일 · {rel}'
    lines = [f'<p>{lede_html(data["lede"])}</p>',
             f'<p class="sub"><a href="{href}">{len(data["items"])}개 소식 보기</a></p>']
    return row(side, lines, "day")


# ── 페이지 ────────────────────────────────────────────────

def day_page(day, data, today, available):
    older = sorted([d for d in available if d < day], reverse=True)
    newer = sorted([d for d in available if d > day])
    nav = top_nav(
        (day_file(today, older[0]), f"{kdate(older[0], False)} 소식 보기") if older else (None, "더 이전 소식 없음"),
        ("index.html", "31일 목록"),
        (day_file(today, newer[0]), f"{kdate(newer[0], False)} 소식 보기") if newer else (None, "오늘이 최신"),
        label="날짜 이동",
    )
    items = data["items"]
    sections = []
    for key, name in CATEGORIES:
        group = [it for it in items if it["cat"] == key]
        if group:
            sections.append(f"  <h2>{name}</h2>\n\n" + "\n\n".join(item_row(it) for it in group))
    return (head(f"{kdate(day, False)} AI 소식")
            + nav
            + masthead(f"{kdate(day)},<br>{SITE_NAME}", f"{len(items)}개 골라 담음", lede_html(data["lede"]))
            + "\n" + "\n\n".join(sections) + "\n"
            + calendar_section(today, available, current=day)
            + footer(today.year, "GeekNews, YouTube, Instagram에서 AI 관련 글을 골라 매일 아침 정리합니다. 제목을 누르면 원문, 아래 링크는 GeekNews 토론으로 갑니다."))


def index_page(today, available, datas):
    nav = top_nav(("d-day-0.html", "오늘 소식 바로 보기"), (REPO_URL, "GitHub 저장소"), label="바로 가기")
    rows = "\n\n".join(day_row(today, d, datas[d]) for d in sorted(available, reverse=True))
    return (head(f"{SITE_NAME} - 최근 31일", "GeekNews, YouTube, Instagram에서 고른 AI 소식을 매일 아침 한 페이지로 정리합니다.")
            + nav
            + masthead(SITE_NAME,
                       f"{kdate(min(available), False)} ~ {kdate(today, False)} · {len(available)}일치",
                       "GeekNews를 중심으로 YouTube와 Instagram에서 고른 AI 소식을 매일 아침 한 페이지로 정리합니다. 날짜를 누르면 그날 소식 전체를 볼 수 있어요.")
            + "\n  <h2>날짜별 요약</h2>\n\n" + rows + "\n"
            + calendar_section(today, available, title="달력으로 찾기")
            + footer(today.year, "매일 아침 6시 전후에 새 소식이 추가됩니다."))


# ── 실행 ──────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today")
    args = ap.parse_args()

    files = {dt.date.fromisoformat(p.stem): p for p in DATA.glob("*.json")}
    if not files:
        raise SystemExit("data/ 폴더에 데이터가 없습니다")
    today = dt.date.fromisoformat(args.today) if args.today else max(files)
    oldest = today - dt.timedelta(days=KEEP_DAYS - 1)

    for d, p in list(files.items()):
        if d < oldest:
            p.unlink()
            del files[d]
            print(f"삭제: {p.name}")

    available = {d for d in files if d <= today}
    datas = {d: json.loads(files[d].read_text(encoding="utf-8")) for d in available}

    for old in ROOT.glob("d-day-*.html"):
        old.unlink()
    for d in available:
        (ROOT / day_file(today, d)).write_text(day_page(d, datas[d], today, available), encoding="utf-8")
    (ROOT / "index.html").write_text(index_page(today, available, datas), encoding="utf-8")
    print(f"D-0 = {today}, 페이지 {len(available)}개 + index.html 생성")


if __name__ == "__main__":
    main()
