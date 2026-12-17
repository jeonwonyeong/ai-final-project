import pytest

import config
from main import 읽기, 정제


def 가계부_정제(금액):
    행 = {"날짜": "2026-03-02", "항목": "식비", "금액": 금액}
    return 정제([행], config.DOMAINS["가계부"])


def test_정상_금액은_정수로_남는다():
    남김, 버림 = 가계부_정제("8500")
    assert 남김 == [("2026-03-02", "식비", 8500)]
    assert sum(버림.values()) == 0


def test_빈_금액은_제외한다():
    남김, 버림 = 가계부_정제("")
    assert 남김 == []
    assert 버림["수치가 비어 있음"] == 1


@pytest.mark.parametrize("금액", [-1, 0, 1, 99999, 100000, 100001])
def test_0원부터_10만원까지_양쪽_경계를_포함한다(금액):
    남김, 버림 = 가계부_정제(str(금액))
    if 0 <= 금액 <= 100000:
        assert 남김 == [("2026-03-02", "식비", 금액)]
        assert 버림["범위 밖"] == 0
    else:
        assert 남김 == []
        assert 버림["범위 밖"] == 1


def test_천_단위_쉼표가_있는_금액을_포함한다():
    남김, 버림 = 가계부_정제("35,366")
    assert 남김 == [("2026-03-02", "식비", 35366)]
    assert 버림["숫자가 아님"] == 0


def test_쉼표_위치가_잘못된_금액은_제외한다():
    남김, 버림 = 가계부_정제("12,34")
    assert 남김 == []
    assert 버림["숫자가 아님"] == 1


def test_없는_파일을_읽으면_오류가_발생한다(tmp_path):
    with pytest.raises(FileNotFoundError):
        읽기(tmp_path / "없는파일.csv")
