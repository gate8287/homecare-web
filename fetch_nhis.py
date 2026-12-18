#!/usr/bin/env python3
"""국민건강보험공단 '장기요양 재택의료센터 지정기관' 목록을 다시 받아 raw/ 에 저장한다.

공단 건강모아의 특성별 기관찾기 화면이 내부적으로 호출하는 조회 주소
(/nhis/healthin/retrieveMdcAdminInq.do)에 searchSpcClinicType=18(재택의료센터)로
요청하고, 페이지를 10건씩 끝까지 넘겨 받는다.

실행: python3 fetch_nhis.py [출력파일]
"""
import json
import sys
import time
import urllib.request
import urllib.parse

URL = "https://www.nhis.or.kr/nhis/healthin/retrieveMdcAdminInq.do"
HEADERS = {
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": "https://www.nhis.or.kr/nhis/healthin/retrieveHbmcSearch.do",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
}
BASE_FORM = {
    "searchType": "hbmc",
    "searchSpcClinicType": "18",   # 18 = 장기요양 재택의료센터 지정기관
    "search_sido": "", "search_sido_nm": "",
    "search_sigungu": "", "search_sigungu_nm": "",
    "search_emd": "", "search_emd_nm": "", "search_road_nm": "",
    "search_emd_gubun": "-", "pageSize": "10",
    "fromUrl": "retrieveSsmkMdtrMdcAdminSearch",
    "gpsYn": "N", "isMobile": "N", "radius": "1000", "pageFirst": "N",
}


def fetch_page(page: int):
    form = dict(BASE_FORM, pageNum=str(page))
    data = urllib.parse.urlencode(form).encode()
    req = urllib.request.Request(URL, data=data, headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def main(out="raw/nhis_hbmc_20261214.json"):
    rows, page = [], 1
    while True:
        d = fetch_page(page)
        chunk = d.get("list") or []
        rows.extend(chunk)
        total = int(d.get("totalCount") or 0)
        print(f"page {page}: +{len(chunk)} / {total}")
        if not chunk or len(rows) >= total:
            break
        page += 1
        time.sleep(0.4)
    json.dump(rows, open(out, "w"), ensure_ascii=False)
    print(f"saved {len(rows)} rows -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
