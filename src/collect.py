"""카페인판다 주간 기사 수집.

실행: python3 src/collect.py            (이번 주 5편 선정 + 플랫폼 데이터 갱신)
      python3 src/collect.py --dry-run  (저장하지 않고 결과만 출력)

소스: 네이버 뉴스 검색 API(원문 링크 제공) → 키가 없으면 구글 뉴스 RSS로 대체.
네이버 키(NAVER API HUB의 Client ID / Client Secret)는 config/.env 에
NAVER_CLIENT_ID=..., NAVER_CLIENT_SECRET=... 로 저장. GitHub 자동 수집은 저장소 Secrets 에 같은 이름으로 저장.
"""
import argparse
import datetime as dt
import email.utils
import hashlib
import html
import json
import os
import pathlib
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from filters import excluded_reason, mice_reason, politician_reason, score, similar  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
UA = {"User-Agent": "Mozilla/5.0 (caffeine-panda news collector)"}
ARTICLES = ROOT / "data" / "processed" / "articles.json"
SITE_DATA = ROOT / "site" / "data.js"


def log(msg):
    line = f"[{dt.datetime.now(KST):%Y-%m-%d %H:%M:%S}] {msg}"
    print(line)
    (ROOT / "logs").mkdir(exist_ok=True)
    with open(ROOT / "logs" / "collect.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_env():
    env = dict(os.environ)
    p = ROOT / "config" / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    return env


def clean(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


def press_from_url(url):
    host = urllib.parse.urlparse(url).netloc.lower()
    return re.sub(r"^(www|m|news|n)\.", "", host)


# ---------- 소스 ----------
def fetch_naver(query, cid, secret):
    # NAVER API HUB (네이버 클라우드 플랫폼). 옛 개발자센터(openapi.naver.com) 키는 쓸 수 없음
    url = "https://naverapihub.apigw.ntruss.com/search/v1/news?" + urllib.parse.urlencode(
        {"query": query, "display": 50, "sort": "date", "format": "json"})
    req = urllib.request.Request(url, headers={**UA, "X-NCP-APIGW-API-KEY-ID": cid, "X-NCP-APIGW-API-KEY": secret})
    data = json.load(urllib.request.urlopen(req, timeout=20))
    out = []
    for it in data.get("items", []):
        link = it.get("originallink") or it.get("link")
        out.append({
            "title": clean(it["title"]),
            "url": link,
            "naver_url": it.get("link") if "news.naver.com" in it.get("link", "") else "",
            "press": press_from_url(link),
            "description": clean(it.get("description")),
            "published": email.utils.parsedate_to_datetime(it["pubDate"]).astimezone(KST).isoformat(),
            "source": "naver",
        })
    return out


def fetch_google(query, days):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": f"{query} when:{days}d", "hl": "ko", "gl": "KR", "ceid": "KR:ko"})
    root = ET.fromstring(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20).read())
    out = []
    for it in root.iter("item"):
        title = clean(it.findtext("title"))
        press = clean(it.findtext("source")) or ""
        if press and title.endswith(" - " + press):
            title = title[: -len(press) - 3]
        title = title.rstrip(": ")
        out.append({
            "title": title,
            "url": it.findtext("link"),
            "naver_url": "",
            "press": press,
            "description": "",
            "published": email.utils.parsedate_to_datetime(it.findtext("pubDate")).astimezone(KST).isoformat(),
            "source": "google",  # 구글 중계 링크: 브라우저에서 열면 원문으로 이동
        })
    return out


# ---------- 선정 ----------
def collect(cfg, env):
    days = cfg["lookback_days"]
    since = dt.datetime.now(KST) - dt.timedelta(days=days)
    cid, secret = env.get("NAVER_CLIENT_ID"), env.get("NAVER_CLIENT_SECRET")
    use_naver = bool(cid and secret)
    log(f"소스: {'네이버 뉴스 API' if use_naver else '구글 뉴스 RSS (네이버 키 없음)'}")

    cats = cfg["categories"]
    cats["A"]["queries"] = cats["A"].get("queries") or cfg["monthly_topic"]["keywords"]
    raw, dropped = [], []
    for cat, c in cats.items():
        for q in c["queries"]:
            try:
                items = fetch_naver(q, cid, secret) if use_naver else fetch_google(q, days)
            except Exception as e:  # 한 검색어 실패는 건너뜀
                log(f"검색 실패 [{q}]: {e}")
                continue
            for a in items:
                a["category"], a["query"] = cat, q
                raw.append(a)
    log(f"검색 결과 {len(raw)}건")

    kept = []
    for a in raw:
        if dt.datetime.fromisoformat(a["published"]) < since:
            continue
        text = f"{a['title']} {a['description']}"
        reason = (politician_reason(text, cfg["politician_filter"]) or excluded_reason(text, cfg["exclude_keywords"])
                  or mice_reason(text, cfg.get("mice_required_keywords", {}).get("words", [])))
        if reason:
            dropped.append({**a, "drop_reason": reason})
            continue
        a["score"] = score(text, cfg["score_keywords"]) + (3 if a["category"] == "A" else 0)
        kept.append(a)

    # 같은 보도자료 기사 묶기: 점수 높은 것 1개만 남김
    kept.sort(key=lambda a: (-a["score"], a["published"]))
    uniq = []
    for a in kept:
        if not any(similar(a["title"], u["title"]) for u in uniq):
            uniq.append(a)
    return uniq, dropped


def pick(cands, cfg, history):
    cands = [a for a in cands
             if a["url"] not in {h["url"] for h in history}
             and not any(similar(a["title"], h["title"]) for h in history)]
    # separate 카테고리(D. 전시·행사 소식)는 주간 5편과 따로 keep 개까지 모음
    sep = {k: c for k, c in cfg["categories"].items() if c.get("separate")}
    events = []
    for cat, c in sep.items():
        events += [a for a in cands if a["category"] == cat][: c.get("keep", 15)]
    cands = [a for a in cands if a["category"] not in sep]
    n = cfg["weekly_pick_count"]
    picks = []
    for cat, c in cfg["categories"].items():
        picks += [a for a in cands if a["category"] == cat and a not in picks][: c.get("min_pick", 0)]
    picks += [a for a in cands if a not in picks][: max(0, n - len(picks))]
    picks = picks[:n]
    rest = [a for a in cands if a not in picks][: cfg["candidates_to_keep"]]
    return picks + events, rest


def week_label(now):
    y, w, _ = now.isocalendar()
    return f"{y}-W{w:02d}"


def write_site_data(articles, cfg):
    SITE_DATA.parent.mkdir(exist_ok=True)
    payload = {"updated": dt.datetime.now(KST).isoformat(timespec="minutes"),
               "categories": {k: v["label"] for k, v in cfg["categories"].items()},
               "monthly_topic": cfg["monthly_topic"]["name"],
               "fonts": cfg["newsletter"], "articles": articles}
    SITE_DATA.write_text("window.PANDA_DATA = " + json.dumps(payload, ensure_ascii=False, indent=1) + ";\n",
                         encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--rebuild-site", action="store_true", help="수집 없이 플랫폼 데이터만 다시 만들기")
    args = ap.parse_args()

    cfg = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))
    history = json.loads(ARTICLES.read_text(encoding="utf-8")) if ARTICLES.exists() else []
    if args.rebuild_site:
        write_site_data(history, cfg)
        log("플랫폼 데이터 갱신 완료")
        return

    now = dt.datetime.now(KST)
    week = week_label(now)
    cands, dropped = collect(cfg, load_env())
    picks, rest = pick(cands, cfg, [h for h in history if h.get("week") != week])

    for status, group in (("pick", picks), ("candidate", rest)):
        for a in group:
            a.update(id=hashlib.sha1(a["url"].encode()).hexdigest()[:12], week=week,
                     collected_at=now.isoformat(timespec="minutes"), status=status)

    nev = sum(1 for a in picks if cfg["categories"][a["category"]].get("separate"))
    log(f"{week} 선정 {len(picks) - nev}편 / 전시·행사 소식 {nev}편 / 후보 {len(rest)}편 / 제외 {len(dropped)}편")
    for a in picks:
        log(f"  [{a['category']}] {a['title']} ({a['press']}) {a['url']}")
    if args.dry_run:
        for a in dropped[:15]:
            print(f"  제외 - {a['drop_reason']}: {a['title']}")
        return

    raw_dir = ROOT / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / f"{now:%Y-%m-%d}.json").write_text(
        json.dumps({"week": week, "kept": cands, "dropped": dropped}, ensure_ascii=False, indent=1), encoding="utf-8")

    # 같은 주에 다시 실행하면 그 주 결과를 교체
    history = [h for h in history if h.get("week") != week] + picks + rest
    ARTICLES.parent.mkdir(parents=True, exist_ok=True)
    ARTICLES.write_text(json.dumps(history, ensure_ascii=False, indent=1), encoding="utf-8")
    write_site_data(history, cfg)
    log("저장 완료: data/processed/articles.json, site/data.js")


if __name__ == "__main__":
    main()
