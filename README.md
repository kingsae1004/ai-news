# ai-news

매일 아침 AI 관련 소식을 골라 한 페이지로 정리하는 정적 웹사이트입니다.
GeekNews를 중심으로 그날 올라온 AI 글을 모으고, 한 문단짜리 요약과 함께 분류해서 보여줍니다.
휴대폰과 PC 어디서 열어도 읽기 편하게 만들었고, 서버 없이 HTML 파일만으로 동작합니다.

- 사이트: https://kingsae1004.github.io/ai-news/ (첫 화면에서 31일치 요약을 날짜별로 볼 수 있습니다)
- 오늘 소식: [`d-day-0.html`](d-day-0.html)

## 어떻게 보이나요

- 맨 위에 그날 소식을 한 문단으로 요약하고, 꼭 볼 만한 내용에 형광펜을 칠해 둡니다.
- 글은 모델과 연구 / 제품과 도구 / 업계와 정책 / 생각해 볼 글 / 영상과 SNS / 국내 개발자가 만든 것으로 나눕니다.
- 제목을 누르면 원문으로, 아래 링크를 누르면 GeekNews 토론으로 갑니다.
- 페이지 아래 달력에서 지난 날짜로 바로 이동할 수 있습니다.
- 시스템 설정에 따라 다크 모드로 바뀝니다.

## 31일치만 남기는 방식

페이지는 항상 `d-day-0.html` ~ `d-day-30.html` 31개입니다.

| 파일 | 내용 |
| --- | --- |
| `d-day-0.html` | 오늘 소식 |
| `d-day-1.html` | 어제 소식 |
| … | … |
| `d-day-30.html` | 30일 전 소식 |

새 날짜가 추가되면 번호가 하루씩 밀리고, 31일이 지난 날짜는 사이트에서 사라집니다.
사라진 날짜도 커밋 기록에는 남아 있으니 예전 소식은 Git 히스토리에서 찾아볼 수 있습니다.

`d-day-N.html`은 매일 내용이 바뀌므로, 특정 날짜를 북마크하기보다 `index.html`(31일 목록)이나 달력을 이용하세요.

## 폴더 구조

```
.
├── build.py          # data/ → index.html, d-day-*.html 생성기 (공통 컴포넌트 포함)
├── assets/           # site.css(공통 스타일), logo.svg와 아이콘 PNG
├── favicon.ico       # 브라우저 탭 아이콘
├── data/             # 날짜별 소식 데이터 (YYYY-MM-DD.json)
├── fonts/            # 카카오 작은글씨 웹폰트 (woff2)
├── tools/            # 처음 31일치 데이터를 만든 스크립트
├── index.html        # 첫 화면: 31일치 날짜별 요약과 달력
├── .nojekyll         # GitHub Pages가 파일을 그대로 내보내도록
└── d-day-0~30.html   # 생성된 페이지 (직접 고치지 말 것)
```

## GitHub Pages로 배포하기

1. 저장소 Settings → Pages로 갑니다.
2. Source를 "Deploy from a branch", Branch를 `main` / `/ (root)`로 정하고 저장합니다.
3. 1~2분 뒤 https://kingsae1004.github.io/ai-news/ 에서 열립니다. 이후에는 main에 푸시할 때마다 자동으로 갱신됩니다.

## 하루치 추가하기

1. `data/YYYY-MM-DD.json` 파일을 만듭니다.

   ```json
   {
     "date": "2026-12-11",
     "lede": "그날 요약 한 문단. **강조할 부분**은 형광펜으로 표시됩니다.",
     "items": [
       {
         "cat": "model",
         "title": "글 제목",
         "url": "https://원문-주소",
         "topic": "https://news.hada.io/topic?id=00000",
         "points": 12,
         "source": "GeekNews",
         "desc": "원문을 열지 않아도 무슨 내용인지 알 수 있는 한두 문장"
       }
     ]
   }
   ```

   제목이 모호하면(예: 'Bob의 회사', '정리 경제를 넘어서') 무슨 내용인지 드러나게 바꿔 쓰고, 설명에는 누가 무엇을 했는지와 핵심 수치를 넣습니다.

   `cat` 값: `model` 모델과 연구 · `product` 제품과 도구 · `industry` 업계와 정책 · `essay` 생각해 볼 글 · `video` 영상과 SNS(YouTube·Instagram) · `showgn` 국내 개발자가 만든 것

2. 페이지를 다시 만듭니다.

   ```bash
   python3 build.py                     # 가장 최근 데이터 날짜를 오늘(D-0)로
   python3 build.py --today 2026-12-11  # 기준 날짜를 직접 지정
   ```

   31일보다 오래된 `data/` 파일과 페이지는 이때 지워집니다. Python 3.9 이상, 외부 패키지는 필요 없습니다.

3. 커밋하고 푸시합니다.

매일 아침 이 과정을 예약 작업으로 자동 실행할 예정입니다.

## 스타일과 공통 컴포넌트

- 모든 페이지는 `assets/site.css` 하나를 같이 씁니다. 색, 글꼴, 목록, 달력, 바닥글 스타일이 여기 다 있습니다.
- 반복되는 화면 조각은 `build.py` 안의 함수 하나씩으로 만듭니다.

| 함수 | 만드는 것 |
| --- | --- |
| `head()` | `<head>`, 파비콘, 폰트 미리 읽기, CSS 연결, 상단 로고 |
| `top_nav()` | 맨 위 이동 링크 |
| `masthead()` | 큰 제목, 날짜 줄, 요약 문단 |
| `row()` | 목록 한 줄(왼쪽 메타 + 오른쪽 본문). 기사(`item_row`)와 날짜 목록(`day_row`)이 같이 씀 |
| `calendar_section()` | 31일 달력 |
| `footer()` | 바닥글과 저작권 표기 |

디자인을 바꿀 때는 `assets/site.css`나 위 함수만 고친 뒤 `python3 build.py`를 다시 실행하면 32개 페이지에 한 번에 반영됩니다.

## 폰트

본문은 카카오 작은글씨(Kakao Small Sans)를 씁니다. `fonts/`의 woff2 파일을 CSS에서 상대 경로(`../fonts/`)로 읽으므로,
저장소를 비공개로 바꿔도 GitHub Pages가 함께 내보내는 한 그대로 동작합니다.
폰트를 못 불러오면 Apple SD Gothic Neo나 맑은 고딕으로 표시됩니다.

## 출처

소식은 주로 [GeekNews](https://news.hada.io/)에서 고르며, 각 글의 저작권은 원문 작성자에게 있습니다.
이 사이트는 제목과 링크, 짧은 요약만 싣습니다.

---

© 2026 kingsae ([kingsae1004@gmail.com](mailto:kingsae1004@gmail.com))
