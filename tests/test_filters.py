"""실행: python3 -m unittest discover -s tests  (프로젝트 폴더에서)"""
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from filters import mice_reason, politician_reason, similar  # noqa: E402

CFG = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))["politician_filter"]


class PoliticianFilter(unittest.TestCase):
    def blocked(self, t):
        return politician_reason(t, CFG) is not None

    def test_blocks_name_with_title(self):
        self.assertTrue(self.blocked("최영일 순창군수, 박람회 현장 방문해 식품기업 격려"))
        self.assertTrue(self.blocked("김철수 시장 \"MICE 도시로 도약\""))
        self.assertTrue(self.blocked("박영희 의원, 전시산업법 개정안 발의"))
        self.assertTrue(self.blocked("李대통령, 국제박람회 개막식 참석"))
        self.assertTrue(self.blocked("국민의힘, 엑스포 유치 촉구"))
        self.assertTrue(self.blocked("신인선 고양시의원, 전수교육관 건립 촉구"))
        self.assertTrue(self.blocked("신용한 충북도지사 \"국제행사 유치에 역량 집중\""))

    def test_keeps_normal_articles(self):
        self.assertFalse(self.blocked("순창 식품기업 6개사, 박람회서 4억8000만원 매출"))
        self.assertFalse(self.blocked("킨텍스 제3전시장 착공… 2028년 완공 목표"))
        self.assertFalse(self.blocked("글로벌 시장 공략 나선 K-푸드, 바이어 상담 1천건"))
        self.assertFalse(self.blocked("부산 벡스코 전시장 가동률 역대 최고"))
        self.assertFalse(self.blocked("대한민국 국제전시장 관람객 30만명 돌파"))
        self.assertFalse(self.blocked("산업부 장관상 수상 기업 한자리에"))
        self.assertFalse(self.blocked("슬라바코리아 김하성 대표, 현지 바이어 신뢰 얻는 법"))
        self.assertFalse(self.blocked("하이퐁은 동계 농산물 및 OCOP 제품의 시장을 확대"))
        self.assertFalse(self.blocked("해양수산 인공지능 전환 기여로 장관 표창 수상"))


class MiceFilter(unittest.TestCase):
    WORDS = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8"))["mice_required_keywords"]["words"]

    def test_keeps_mice(self):
        for t in ["대구 식품기업 13곳, 방콕 K-푸드 박람회서 60만 달러 수출협약",
                  "경남중기청, 말레이시아 방산 바이어 초청 수출상담회 개최",
                  "포항국제전시컨벤션센터, 개관 앞두고 지역 MICE 산업 역량 강화"]:
            self.assertIsNone(mice_reason(t, self.WORDS), t)

    def test_drops_unrelated(self):
        for t in ["고속도로 휴게소서 청년 식품기업 판로 확대…'푸드폴리스마켓' 2호점 개점",
                  "함양 농식품, 캐나다 수출 판로 확대"]:
            self.assertIsNotNone(mice_reason(t, self.WORDS), t)


class Similarity(unittest.TestCase):
    def test_same_press_release(self):
        self.assertTrue(similar("순창 식품기업 6개사, 박람회서 4억8000만원 매출",
                                "[순창] 식품기업 6개사 박람회서 4억8000만원 매출 올려"))

    def test_different(self):
        self.assertFalse(similar("킨텍스 제3전시장 착공", "서울 커피엑스포 개막"))


if __name__ == "__main__":
    unittest.main()
