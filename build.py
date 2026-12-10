#!/usr/bin/env python3
"""AI 뉴스 페이지 생성기.

data/YYYY-MM-DD.json 파일들을 읽어 d-day-0.html ~ d-day-30.html 을 만든다.
- 가장 최근 날짜(또는 --today 로 준 날짜)가 D-0
- D-30 보다 오래된 데이터와 페이지는 지운다 (Git 히스토리에는 남음)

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
FONT_BASE = "https://cdn.jsdelivr.net/gh/kingsae1004/ai-news@main/fonts"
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


def lede_html(text):
    # **강조** → 형광펜
    return re.sub(r"\*\*(.+?)\*\*", lambda m: f"<mark>{m.group(1)}</mark>", e(text))


def kdate(d, weekday=True):
    s = f"{d.month}월 {d.day}일"
    return f"{s} {WEEKDAYS[d.weekday()]}요일" if weekday else s


def item_html(it):
    url = it.get("url") or it["topic"]
    src = e(it.get("source", "GeekNews")).replace(" · ", "<br>")
    pts = it.get("points")
    side = f"{src}<br>{pts}점" if pts else src
    parts = [
        '  <article class="item">',
        f'    <div class="src">{side}</div>',
        '    <div class="body">',
        f'      <h3><a href="{e(url)}" target="_blank" rel="noopener">{e(it["title"])}</a></h3>',
    ]
    if it.get("desc"):
        parts.append(f'      <p>{e(it["desc"])}</p>')
    if it.get("topic") and it["topic"] != url:
        parts.append(f'      <p class="disc"><a href="{e(it["topic"])}" target="_blank" rel="noopener">GeekNews 토론 보기</a></p>')
    parts += ["    </div>", "  </article>"]
    return "\n".join(parts)


def calendar_html(today, available):
    first = today - dt.timedelta(days=KEEP_DAYS - 1)
    months = []
    y, m = first.year, first.month
    while (y, m) <= (today.year, today.month):
        months.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    out = []
    cal = calendar.Calendar(firstweekday=6)  # 일요일 시작
    for y, m in months:
        cells = ['<span class="dow">일</span><span class="dow">월</span><span class="dow">화</span><span class="dow">수</span><span class="dow">목</span><span class="dow">금</span><span class="dow">토</span>']
        for d in cal.itermonthdates(y, m):
            if d.month != m:
                cells.append("<span></span>")
            elif d in available:
                n = (today - d).days
                cls = ' class="today"' if n == 0 else ""
                cells.append(f'<a{cls} href="d-day-{n}.html">{d.day}</a>')
            else:
                cells.append(f"<span>{d.day}</span>")
        label = f"{y}년 {m}월" if y != today.year else f"{m}월"
        out.append(f'      <div class="month">\n        <b>{label}</b>\n        <div class="grid">{"".join(cells)}</div>\n      </div>')
    return "\n".join(out)


def page(day, data, today, available, cal):
    n = (today - day).days
    older = sorted([d for d in available if d < day], reverse=True)
    newer = sorted([d for d in available if d > day])
    prev_link = (f'<a href="d-day-{(today - older[0]).days}.html">{kdate(older[0], False)} 소식 보기</a>'
                 if older else '<span class="off">더 이전 소식 없음</span>')
    next_link = (f'<a href="d-day-{(today - newer[0]).days}.html">{kdate(newer[0], False)} 소식 보기</a>'
                 if newer else '<span class="off">오늘이 최신</span>')
    items = data["items"]
    sections = []
    for key, name in CATEGORIES:
        group = [it for it in items if it["cat"] == key]
        if group:
            sections.append(f"  <h2>{name}</h2>\n\n" + "\n\n".join(item_html(it) for it in group))
    body = "\n\n".join(sections)
    cal_html = cal.replace(f'href="d-day-{n}.html"', f'href="d-day-{n}.html" aria-current="page"')
    if n != 0:
        cal_html = cal_html.replace(' class="today"', "")
        cal_html = cal_html.replace(f'<a href="d-day-{n}.html" aria-current="page">', f'<a class="today" href="d-day-{n}.html" aria-current="page">')
    return TEMPLATE.format(
        title=f"{kdate(day, False)} AI 소식",
        font=FONT_BASE,
        prev=prev_link,
        next=next_link,
        heading=f"{kdate(day)},<br>AI 쪽에서 있었던 일",
        when=f"{len(items)}개 골라 담음 · GeekNews 기준",
        lede=lede_html(data["lede"]),
        body=body,
        calendar=cal_html,
        year=today.year,
    )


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
    for old in ROOT.glob("d-day-*.html"):
        old.unlink()

    cal = calendar_html(today, available)
    for d in sorted(available):
        data = json.loads(files[d].read_text(encoding="utf-8"))
        n = (today - d).days
        (ROOT / f"d-day-{n}.html").write_text(page(d, data, today, available, cal), encoding="utf-8")
    entries = []
    for d in sorted(available, reverse=True):
        data = json.loads(files[d].read_text(encoding="utf-8"))
        n = (today - d).days
        label = "오늘" if n == 0 else ("어제" if n == 1 else f"{n}일 전")
        entries.append(
            f'  <article class="day">\n'
            f'    <div class="src"><a href="d-day-{n}.html">{kdate(d, False)}</a><br>{WEEKDAYS[d.weekday()]}요일 · {label}</div>\n'
            f'    <div class="body">\n'
            f'      <p>{lede_html(data["lede"])}</p>\n'
            f'      <p class="more"><a href="d-day-{n}.html">{len(data["items"])}개 소식 보기</a></p>\n'
            f'    </div>\n'
            f'  </article>')
    style = TEMPLATE[TEMPLATE.index("<style>"):TEMPLATE.index("</style>") + 8].format(font=FONT_BASE)
    (ROOT / "index.html").write_text(INDEX.format(
        style=style, font=FONT_BASE, year=today.year,
        range=f"{kdate(min(available), False)} ~ {kdate(today, False)}",
        days="\n\n".join(entries), calendar=cal, count=len(available),
    ), encoding="utf-8")
    print(f"D-0 = {today}, 페이지 {len(available)}개 생성")


INDEX = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI 쪽에서 있었던 일 - 최근 31일</title>
<meta name="description" content="GeekNews, YouTube, Instagram에서 고른 AI 소식을 매일 아침 한 페이지로 정리합니다.">
<link rel="preload" href="{font}/KakaoSmallSans-Regular.woff2" as="font" type="font/woff2" crossorigin>
{style}
<style>
  .day{{display:grid;grid-template-columns:1fr;gap:2px;padding:20px 0;border-bottom:1px solid var(--rule)}}
  .day .src{{font-size:13.5px;color:var(--faint)}}
  .day .src a{{color:var(--ink);font-weight:700;font-size:17px;text-decoration:none}}
  .day .src a:hover{{text-decoration:underline}}
  .day p{{margin:6px 0 0}}
  .day .more{{font-size:14px}}
  @media (min-width:700px){{
    .day{{grid-template-columns:128px 1fr;gap:0 24px}}
    .day .body p:first-child{{margin-top:0}}
  }}
</style>
</head>
<body>
<div class="page">

  <nav class="top" aria-label="바로 가기">
    <a href="d-day-0.html">오늘 소식 바로 보기</a>
    <a href="https://github.com/kingsae1004/ai-news">GitHub 저장소</a>
  </nav>

  <h1>AI 쪽에서 있었던 일</h1>
  <p class="when">{range} · {count}일치</p>

  <p class="lede">GeekNews를 중심으로 YouTube와 Instagram에서 고른 AI 소식을 매일 아침 한 페이지로 정리합니다. 날짜를 누르면 그날 소식 전체를 볼 수 있어요.</p>

  <h2>날짜별 요약</h2>

{days}

  <section class="cal" aria-label="달력">
    <h2>달력으로 찾기</h2>
    <div class="months">
{calendar}
    </div>
    <p>최근 31일치만 남겨둡니다. 그보다 오래된 날은 저장소 커밋 기록에서 볼 수 있어요.</p>
  </section>

  <footer>
    <p>매일 아침 6시 전후에 새 소식이 추가됩니다.</p>
    <p class="copy">© {year} kingsae (<a href="mailto:kingsae1004@gmail.com">kingsae1004@gmail.com</a>)</p>
  </footer>
</div>
</body>
</html>
"""

TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preload" href="{font}/KakaoSmallSans-Regular.woff2" as="font" type="font/woff2" crossorigin>
<style>
  @font-face{{font-family:"Kakao Small Sans";src:url("{font}/KakaoSmallSans-Light.woff2") format("woff2");font-weight:300;font-display:swap}}
  @font-face{{font-family:"Kakao Small Sans";src:url("{font}/KakaoSmallSans-Regular.woff2") format("woff2");font-weight:400;font-display:swap}}
  @font-face{{font-family:"Kakao Small Sans";src:url("{font}/KakaoSmallSans-Bold.woff2") format("woff2");font-weight:700;font-display:swap}}
  :root{{
    --paper:#fdfdfb; --ink:#1d2330; --soft:#5a6170; --faint:#9298a3; --rule:#e6e7ea;
    --marker:#ffe45c; --link:#1d4fd8;
  }}
  @media (prefers-color-scheme: dark){{
    :root{{ --paper:#1b1e24; --ink:#e7e9ee; --soft:#aab0bb; --faint:#6f7682; --rule:#2d313a;
      --marker:#7a6a12; --link:#8db0ff; }}
  }}
  *{{box-sizing:border-box}}
  body{{margin:0;background:var(--paper);color:var(--ink);
    font-family:"Kakao Small Sans","Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif;font-size:16.5px;line-height:1.7;word-break:keep-all}}
  a{{color:var(--link);text-underline-offset:3px}}
  a:focus-visible{{outline:2px solid var(--link);outline-offset:3px}}
  mark{{background:linear-gradient(transparent 58%,var(--marker) 58%);color:inherit;padding:0 1px}}
  .page{{max-width:720px;margin:0 auto;padding:28px 20px 60px}}
  nav.top{{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 12px;font-size:14.5px;margin-bottom:40px}}
  nav.top a{{text-decoration:none}}
  nav.top .off{{color:var(--faint)}}
  h1{{font-size:clamp(28px,6.4vw,40px);line-height:1.25;font-weight:700;letter-spacing:-.025em;margin:0 0 8px}}
  .when{{color:var(--soft);font-size:15px;margin:0 0 30px}}
  .lede{{font-size:clamp(18px,3.6vw,20px);line-height:1.75;margin:0 0 48px}}
  h2{{font-size:15px;font-weight:700;color:var(--soft);margin:48px 0 6px;padding-bottom:10px;border-bottom:2px solid var(--ink)}}
  .item{{display:grid;grid-template-columns:1fr;gap:2px;padding:18px 0;border-bottom:1px solid var(--rule)}}
  .item .src{{font-size:13.5px;color:var(--faint)}}
  .item h3{{font-size:18px;line-height:1.5;font-weight:700;margin:0}}
  .item h3 a{{color:var(--ink);text-decoration:none}}
  .item h3 a:hover{{text-decoration:underline}}
  .item p{{margin:4px 0 0;color:var(--soft)}}
  .item p.disc{{font-size:13.5px}}
  .item p.disc a{{color:var(--faint)}}
  @media (min-width:700px){{
    .page{{padding-top:48px}}
    .item{{grid-template-columns:128px 1fr;gap:0 24px}}
    .item .src{{padding-top:3px}}
    .item .body{{grid-column:2}}
  }}
  .cal{{margin-top:64px}}
  .cal h2{{margin-top:0}}
  .months{{display:grid;grid-template-columns:1fr;gap:28px;margin-top:18px}}
  @media (min-width:560px){{ .months{{grid-template-columns:1fr 1fr}} }}
  .month b{{display:block;font-size:15px;margin-bottom:8px}}
  .grid{{display:grid;grid-template-columns:repeat(7,1fr);text-align:center;font-size:14px}}
  .grid span,.grid a{{padding:7px 0}}
  .grid .dow{{color:var(--faint);font-size:12.5px;opacity:1}}
  .grid span{{color:var(--faint);opacity:.55}}
  .grid a{{text-decoration:none;color:var(--ink);border-radius:4px}}
  .grid a:hover{{background:var(--rule)}}
  .grid a.today{{background:var(--ink);color:var(--paper);font-weight:700}}
  .cal p{{font-size:13.5px;color:var(--faint);margin:18px 0 0}}
  footer{{margin-top:56px;padding-top:18px;border-top:1px solid var(--rule);font-size:13.5px;color:var(--faint)}}
  footer p{{margin:0 0 4px}}
  footer a{{color:var(--soft)}}
</style>
</head>
<body>
<div class="page">

  <nav class="top" aria-label="날짜 이동">
    {prev}
    <a href="index.html">31일 목록</a>
    {next}
  </nav>

  <h1>{heading}</h1>
  <p class="when">{when}</p>

  <p class="lede">{lede}</p>

{body}

  <section class="cal" aria-label="지난 소식">
    <h2>지난 소식</h2>
    <div class="months">
{calendar}
    </div>
    <p>최근 31일치만 남겨둡니다. 그보다 오래된 날은 저장소 커밋 기록에서 볼 수 있어요.</p>
  </section>

  <footer>
    <p>GeekNews를 중심으로 AI 관련 글을 골라 매일 아침 정리합니다. 제목을 누르면 원문, 아래 링크는 GeekNews 토론으로 갑니다.</p>
    <p class="copy">© {year} kingsae (<a href="mailto:kingsae1004@gmail.com">kingsae1004@gmail.com</a>)</p>
  </footer>
</div>
</body>
</html>
"""

if __name__ == "__main__":
    main()
