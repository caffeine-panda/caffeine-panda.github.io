# 카페인판다 뉴스 자동화

매주 MICE·전시 기사 5편을 자동으로 모으고, 작업실 화면에서 골라 뉴스레터 양식으로 만든 뒤 복사해서 네이버 카페·스티비에 붙여넣습니다.

## 사용 순서

1. **기사 수집 (매주 자동, 수동 실행도 가능)**
   `python3 src/collect.py` → 이번 주 5편 선정(+후보 20편), `site/data.js` 갱신
   - 수집 전에 결과만 확인: `python3 src/collect.py --dry-run`
2. **작업실 열기**: `site/index.html` 을 브라우저로 열기
   - 1. 기사함: `새 기사`에서 `+ 더 살펴보기` / `+ 큐레이션` / 🗑(휴지함) 선택. 담은 기사는 `이번 호에 담은 기사`로, 발행한 호의 기사는 `지난 호에 쓴 기사`로 빠짐. 휴지함에서 복원 가능
   - 2. 뉴스레터 작성: 호수·부제·인트로, 큐레이션 꼭지, 더 살펴보기(15~25개 개수 확인)
     - 큐레이션 본문: 굵게·🔗 링크 버튼으로 문장 안에 링크 여러 개 가능 (글자 선택 후 주소를 붙여넣어도 링크). 끝에 붙는 링크 문구는 비우면 안 붙음
     - 큐레이션: `✨ AI 요약`을 누르면 기사 링크를 읽고 공백 포함 300자 내외 초안 작성 (글자 수 표시). 링크를 못 읽으면 `기사 본문 붙여넣기`에 본문을 넣고 다시 누름
     - AI 요약을 쓰려면 `AI 요약 설정`에 Claude API 키 입력 (그 브라우저에만 저장, 요약 1번 약 $0.02~0.05, 모델 Claude Opus 5.5)
     - 행사: `행사명(25.09.03-09.05)@장소` 양식으로 자동 정렬. 지난 호 목록을 여러 줄 그대로 붙여넣기 가능, `강조`로 이름 굵게
     - 판다가 다녀온 행사: 기간·장소·주최·주관 칸 + 후기 편집 버튼(굵게 `**글자**`, 링크 `[문구](주소)`, `➡️ 소제목`, `[사진: 설명]` 사진 자리)
     - 다 쓰면 `발행 완료 → 새 호 시작`: 쓴 기사를 지난 호로 옮기고 작성본을 비움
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

GitHub Actions(`.github/workflows/weekly.yml`)가 매주 월요일 09:30에 수집 → 저장 → 작업실 배포까지 합니다. GitHub 저장소의 Actions 탭에서 `Run workflow`로 바로 돌릴 수도 있습니다.

이 컴퓨터의 예약 실행(`com.caffeinepanda.collect`)은 GitHub 수집과 겹쳐 2026-12-15에 꺼 두었습니다. 다시 켜려면:
`launchctl enable gui/$(id -u)/com.caffeinepanda.collect && launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.caffeinepanda.collect.plist`

## 폴더

```text
config/   설정, .env(API 키, 공유 금지)
data/     raw: 주별 원본(제외 사유 포함) / processed/articles.json: 누적 기사
site/     작업실 화면(index.html) + 수집 데이터(data.js)
src/      collect.py(수집), filters.py(정치인·중복 필터)
scripts/  매주 자동 실행
tests/    python3 -m unittest discover -s tests
```
