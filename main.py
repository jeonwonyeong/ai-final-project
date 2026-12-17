# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python main.py
    python main.py --find 식비
    python main.py --monthly
    python main.py --find 식비 --monthly
"""
import argparse
import csv
import re
from datetime import date

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        if 설정["이름"] == "가계부" and re.fullmatch(r"[0-9]{1,3}(?:,[0-9]{3})+", 원값.strip()):
            원값 = 원값.replace(",", "")

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값]을 한 번에 구한다."""
    결과 = {}
    for _, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값]
        통계 = 결과[분류]
        통계[0] += 값
        통계[1] += 1
        통계[2] = max(통계[2], 값)
    return 결과


def 표_찍기(제목, 표, 단위):
    """분류별 수치를 큰 값부터 출력한다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=표.get, reverse=True):
        print("  %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    묶음 = 묶기(남김)
    합계 = {분류: 통계[0] for 분류, 통계 in 묶음.items()}
    표_찍기("분류별 합계", 합계, 단위)
    표_찍기("분류별 건수", {분류: 통계[1] for 분류, 통계 in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {분류: 통계[2] for 분류, 통계 in 묶음.items()}, 단위)

    print()
    if 남김:
        전체합 = sum(합계.values())
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


def 월별_비교(남김, 단위):
    """유효한 날짜의 거래를 연월 순서로 비교한다."""
    월별 = []
    for 날짜, 분류, 값 in 남김:
        try:
            연월 = date.fromisoformat(날짜 or "").strftime("%Y-%m")
        except ValueError:
            continue
        월별.append((날짜, 연월, 값))

    print("\n[월별 비교]  단위: %s" % 단위)
    if len(월별) < len(남김):
        print("날짜 오류로 월별 비교에서 제외: %d건" % (len(남김) - len(월별)))
    if not 월별:
        print("비교할 거래가 없습니다.")
        return
    print("연월        건수          합계       건당 평균")
    for 연월, (합계, 건수, 최대) in sorted(묶기(월별).items()):
        print(f"{연월}   {건수:4}   {합계:12,}   {합계 / 건수:12,.1f}")


def main():
    파서 = argparse.ArgumentParser(description="CSV 기록을 분류별로 분석합니다.")
    파서.add_argument("--find", metavar="분류", type=str.strip, help="분류 이름으로 검색 (예: 식비)")
    파서.add_argument("--monthly", action="store_true", help="월별 건수, 합계, 건당 평균 비교")
    옵션 = 파서.parse_args()
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    if 옵션.find is not None:
        분류들 = sorted(묶기(남김))
        if 옵션.find not in 분류들:
            print("일치하는 분류가 없습니다. 검색 가능:", ", ".join(분류들) or "없음")
            return
        남김 = [행 for 행 in 남김 if 행[1] == 옵션.find]
        print("검색 결과: %s (%d건)" % (옵션.find, len(남김)))

    if 옵션.monthly:
        월별_비교(남김, 설정["단위"])
    else:
        분석하고_출력하기(남김, 설정)


if __name__ == "__main__":
    main()
