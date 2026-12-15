"""기사 필터: 정치인 이름 제외, 제외 키워드, 점수, 중복 판별."""
import re

# 한국 성씨(자주 쓰이는 것 위주). "이름+직함" 패턴에서 이름 첫 글자로만 사용.
SURNAMES = set(
    "김이박최정강조윤장임한오서신권황안송류유전홍고문양손배백허남심노하곽성차주우구민진나지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모탁국어은편용예봉경사부"
)
# 이름 끝 글자가 조사이면 이름이 아님 (예: "제품의 시장", "기여로 장관")
PARTICLES = set("의을를은는이가에와과로도만")
# 한자 약칭 + 직함 (예: 李대통령)
HANJA_ABBR = "李尹文朴金崔鄭姜趙吳韓申權黃宋柳洪高梁孫裵許南沈盧河郭成車朱禹具閔陳羅池"


def _name_title_pattern(titles):
    t = "|".join(sorted(map(re.escape, titles), key=len, reverse=True))
    # (한글 아닌 글자 또는 문장 시작) + 3글자 이름 + (공백) + 직함 + (한글 직함이 더 이어지지 않음)
    return re.compile(rf"(?:^|(?<=[^가-힣]))([가-힣]{{3}})\s?({t})(?![가-힣]{{2,}})")


def politician_reason(text, cfg):
    """정치인 관련이면 사유 문자열, 아니면 None."""
    for name in cfg.get("names", []):
        if name and name in text:
            return f"정치인 이름: {name}"
    for kw in cfg.get("keywords", []):
        if kw in text:
            return f"정치 키워드: {kw}"
    titles = cfg.get("titles_after_name", [])
    if titles:
        for m in _name_title_pattern(titles).finditer(text):
            name, title = m.group(1), m.group(2)
            if name[0] not in SURNAMES or name[-1] in PARTICLES:
                continue
            # '국제전시장', '도시장' 같은 단어 오탐 방지
            if title == "시장" and name.endswith("전"):
                continue
            return f"이름+직함: {name} {title}"
        # 이름 + 지역명이 붙은 직함 (예: 홍길동 순창군수, 홍길동 부산시장)
        local = [t for t in titles if t in ("시장", "군수", "구청장", "도지사", "지사", "교육감", "시의원", "도의원", "군의원", "구의원")]
        if local:
            lt = "|".join(sorted(map(re.escape, local), key=len, reverse=True))
            for m in re.finditer(rf"(?:^|(?<=[^가-힣]))([가-힣]{{3}})\s([가-힣]{{1,4}}?)({lt})(?![가-힣]{{2,}})", text):
                name, region, title = m.groups()
                if name[0] in SURNAMES and name[-1] not in PARTICLES and not (title == "시장" and region.endswith("전")):
                    return f"이름+직함: {name} {region}{title}"
        hanja = re.search(rf"[{HANJA_ABBR}]\s?({'|'.join(map(re.escape, titles))})", text)
        if hanja:
            return f"이름+직함: {hanja.group(0)}"
    return None


def excluded_reason(text, keywords):
    for kw in keywords:
        if kw in text:
            return f"제외 키워드: {kw}"
    return None


def mice_reason(text, words):
    """MICE·행사 관련 단어가 하나도 없으면 제외 사유, 있으면 None. words 가 비면 검사하지 않음."""
    if not words:
        return None
    low = text.lower()
    return None if any(w.lower() in low for w in words) else "MICE·행사 관련 단어 없음"


def score(text, weights):
    return sum(w for k, w in weights.items() if not k.startswith("_") and k in text)


def norm_title(title):
    title = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", title)
    return re.sub(r"[^0-9A-Za-z가-힣]", "", title).lower()


def _bigrams(s):
    return {s[i : i + 2] for i in range(len(s) - 1)} or {s}


def similar(a, b, threshold=0.6):
    """제목 유사도(글자 2-gram Jaccard). 같은 보도자료 기사를 하나로 묶는 데 사용."""
    na, nb = norm_title(a), norm_title(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    A, B = _bigrams(na), _bigrams(nb)
    return len(A & B) / len(A | B) >= threshold
