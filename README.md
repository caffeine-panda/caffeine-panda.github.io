# 카페인판다 뉴스 자동화

매주 MICE·전시 기사 5편을 자동으로 모으고, 작업실 화면에서 골라 뉴스레터 양식으로 만든 뒤 복사해서 네이버 카페·스티비에 붙여넣습니다.

## 사용 순서

1. **기사 수집 (매주 자동, 수동 실행도 가능)**
   `python3 src/collect.py` → 이번 주 5편 선정(+후보 20편), `site/data.js` 갱신
   - 수집 전에 결과만 확인: `python3 src/collect.py --dry-run`
2. **작업실 열기**: `site/index.html` 을 브라우저로 열기
   - 1. 기사함: 주별로 정리된 기사에서 `+ 더 살펴보기` / `+ 큐레이션` 선택, 기사 직접 추가 가능
   - 2. 뉴스레터 작성: 호수·부제·인트로, 큐레이션 꼭지(직접 읽고 요약), 더 살펴보기(15~25개 개수 확인), 행사(지역 분포 표시), 판다 후기
   - 3. 미리보기 · 복사: 글자 크기 고르고 `서식 포함 복사` → 카페·스티비에 붙여넣기
   - 작성 내용은 브라우저에 자동 저장됨. `작성본 파일로 저장`으로 백업 가능

## 설정 (`config/settings.json`)

- `monthly_topic`: 이번 호 주제(A 카테고리) 키워드. **매달 바꿔 주세요.**
- `categories`: A 주제 관련 / B MICE 동향 / C 주요 이슈 검색어와 주당 최소 편수
- `politician_filter.names`: 걸러야 할 정치인 이름을 넣으면 확실히 제외
- `newsletter`: 기본 글자 크기(본문 18px, 소제목 22px)

## 네이버 뉴스 API (권장)

키가 없으면 구글 뉴스 RSS를 쓰는데, 링크가 구글 중계 주소라서 원문 주소로 바꿔야 합니다.
https://developers.naver.com → 애플리케이션 등록 → '검색' API 선택 → 받은 키를
`config/.env.example` 을 복사한 `config/.env` 에 입력하면 원문 링크로 수집됩니다.

## 매주 자동 실행

`./scripts/install_weekly.sh` → 매주 월요일 09:30 수집 (2026-12-15 등록·시험 실행 성공).
프로젝트 위치: `~/caffeine_panda`. 맥 보안 설정상 바탕화면·문서·다운로드 폴더 안에 두면 예약 실행이 실패하니 옮기지 마세요.
폴더를 옮겼다면 설치 스크립트를 다시 실행하세요.

해제: `launchctl bootout gui/$(id -u)/com.caffeinepanda.collect && rm ~/Library/LaunchAgents/com.caffeinepanda.collect.plist`

## 폴더

```text
config/   설정, .env(API 키, 공유 금지)
data/     raw: 주별 원본(제외 사유 포함) / processed/articles.json: 누적 기사
site/     작업실 화면(index.html) + 수집 데이터(data.js)
src/      collect.py(수집), filters.py(정치인·중복 필터)
scripts/  매주 자동 실행
tests/    python3 -m unittest discover -s tests
```
