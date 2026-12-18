#!/usr/bin/env python3
"""전국 장기요양 재택의료센터 데이터 정제 + index.html 빌드.

raw/nhis_hbmc_20261214.json : 국민건강보험공단 건강모아 > 특성별 기관찾기 >
  '장기요양 재택의료센터 지정기관' 조회 결과(JSON, 505건).
  수집 방법은 fetch_nhis.py 참고.

실행:  python3 build_centers.py
결과:  centers.json, index.html
"""
import json
import re
import collections
import pathlib

BASE = pathlib.Path(__file__).resolve().parent
RAW = BASE / "raw" / "nhis_hbmc_20261214.json"
COLLECTED_AT = "2026-12-14"
SIDO_MAP = {"전라남도": "전남광주통합특별시"}  # 2026.7.1 전남·광주 통합
TYPE_GROUP = {
    "의원": "의원",
    "한의원": "한의원",
    "병원": "병원",
    "종합병원": "병원",
    "보건소": "보건소",
    "보건의료원": "보건소",
}
# 좌표가 서버에 없는 기관의 대체 좌표(읍면동 중심). 데이터에 approximate=true 로 남긴다.
FALLBACK_COORD = {
    "34328131": (36.8943101, 126.6360242),  # 방차옥신경과의원, 충남 당진시 북문길 1 (읍내동)
}
# 공단 원자료에 지역번호 없이 등록된 전화번호를 주소 지역의 지역번호로 보완
AREA_CODE = {
    "서울특별시": "02", "부산광역시": "051", "대구광역시": "053", "인천광역시": "032",
    "대전광역시": "042", "울산광역시": "052", "세종특별자치시": "044", "경기도": "031",
    "강원특별자치도": "033", "충청북도": "043", "충청남도": "041", "전북특별자치도": "063",
    "경상북도": "054", "경상남도": "055", "제주특별자치도": "064",
}
GWANGJU_GU = ("동구", "서구", "남구", "북구", "광산구")


def complete_tel(tel, sido, sgg):
    digits = re.sub(r"[^0-9]", "", tel)
    if not digits or digits.startswith("0") or digits.startswith("1"):
        return tel, False
    code = AREA_CODE.get(sido)
    if sido == "전남광주통합특별시":
        code = "062" if sgg in GWANGJU_GU else "061"
    if not code:
        return tel, False
    if len(digits) == 7:
        return f"{code}-{digits[:3]}-{digits[3:]}", True
    if len(digits) == 8:
        return f"{code}-{digits[:4]}-{digits[4:]}", True
    return tel, False


def parse_addr(addr: str):
    a = re.sub(r"\s+", " ", addr).strip()
    toks = a.split(" ")
    sido = SIDO_MAP.get(toks[0], toks[0])
    if sido == "세종특별자치시":
        sgg, rest = "세종특별자치시", toks[1:]
    else:
        if len(toks) > 2 and toks[1].endswith("시") and toks[2][-1] in "구군":
            sgg, rest = toks[1] + " " + toks[2], toks[3:]
        else:
            sgg, rest = (toks[1] if len(toks) > 1 else ""), toks[2:]
    emd = ""
    m = re.search(r"\(([^)]*)\)\s*$", a)
    if m:
        emd = m.group(1).split(",")[0].strip()
    elif len(rest) > 1 and rest[0][-1] in "읍면":  # 괄호 없는 읍·면 주소
        emd = rest[0]
    return sido, sgg, emd


def build():
    rows = json.loads(RAW.read_text())
    centers, seen = [], set()
    dropped = []
    for r in rows:
        addr = re.sub(r"\s+", " ", r["HP_ADDR"]).strip()
        key = (r["HP_NAME"].strip(), addr)
        if key in seen:  # 같은 기관이 요양기관번호만 다르게 중복 등록된 경우
            dropped.append(r["HP_NAME"].strip())
            continue
        seen.add(key)
        sido, sgg, emd = parse_addr(addr)
        tel, tel_fixed = complete_tel(r["HP_TELNO"].strip(), sido, sgg)
        lat, lng = float(r["lat"]), float(r["lng"])
        approx = False
        if lat == 0 or lng == 0:
            if r.get("ykiho") in FALLBACK_COORD:
                lat, lng = FALLBACK_COORD[r["ykiho"]]
                approx = True
        if r.get("ykiho") == "34944427" and "010-6725-8300" not in tel:
            tel = f"{tel} / 010-6725-8300"
        c = {
            "name": r["HP_NAME"].strip(),
            "type": TYPE_GROUP.get(r["CLSFC_CD_DESC"], r["CLSFC_CD_DESC"]),
            "type_raw": r["CLSFC_CD_DESC"],
            "sido": sido,
            "sgg": sgg,
            "emd": emd,
            "addr": addr,
            "tel": tel,
            "lat": round(lat, 6),
            "lng": round(lng, 6),
            "days": r.get("HUIL_DESC", ""),
            "ykiho": r.get("ykiho", ""),
        }
        if approx:
            c["approx"] = True
        if tel_fixed:
            c["tel_completed"] = True
        centers.append(c)

    centers.sort(key=lambda c: (c["sido"], c["sgg"], c["name"]))
    for i, c in enumerate(centers, 1):
        c["id"] = i

    def basic(sgg):
        t = sgg.split()
        return t[0] if len(t) > 1 and t[0].endswith("시") else sgg

    districts = {(c["sido"], basic(c["sgg"])) for c in centers}
    meta = {
        "title": "장기요양 재택의료센터 시범사업 전국 참여기관",
        "collected_at": COLLECTED_AT,
        "source": "국민건강보험공단 건강모아 > 검진기관/병(의)원 찾기 > 특성별 기관찾기 > 장기요양 재택의료센터 지정기관",
        "source_url": "https://www.nhis.or.kr/nhis/healthin/retrieveHbmcSearch.do",
        "raw_count": len(rows),
        "duplicates_removed": dropped,
        "count": len(centers),
        "district_count": len(districts),
        "by_type": dict(collections.Counter(c["type_raw"] for c in centers)),
        "by_sido": dict(collections.Counter(c["sido"] for c in centers)),
        "approx_coords": [c["name"] for c in centers if c.get("approx")],
        "tel_completed": [c["name"] for c in centers if c.get("tel_completed")],
        "policy_refs": [
            "보건복지부 보도자료 2026.6.16. 「의료·돌봄 연계 장기요양 재택의료센터 50개소 추가 선정」 - 전국 463개소(2026.8 기준)",
            "보건복지부 2026.10.13. 지역사회 통합돌봄 실태조사 - 2026.9월 말 463개소, 2030년 650개소 목표",
            "보건복지부 2026.10.30. 제5차 장기요양위원회 - 2026.8월 463개소 → 2027년 500개소 확대",
        ],
        "note": "공단 지정기관 조회는 2026.4.20.부터 상시모집(매월 신청·익월 10일 통보)으로 바뀐 이후 "
                "추가 지정분까지 반영되어 보도자료 발표 수치(463개소)보다 많다. 방문 전 기관에 확인 필요.",
    }
    out = {"meta": meta, "centers": centers}
    (BASE / "centers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))

    # index.html 안에 넣을 압축 배열: [이름, 종별, 시도, 시군구, 주소, 전화, 위도, 경도, 진료일, 요양기관번호, 근사좌표]
    compact = [
        [c["name"], c["type"], c["sido"], c["sgg"], c["addr"], c["tel"],
         c["lat"], c["lng"], c["days"], c["ykiho"], 1 if c.get("approx") else 0]
        for c in centers
    ]
    tpl = (BASE / "index.template.html").read_text()
    html = tpl.replace("__CENTERS_JSON__", json.dumps(compact, ensure_ascii=False, separators=(",", ":")))
    html = html.replace("__META_JSON__", json.dumps(meta, ensure_ascii=False, separators=(",", ":")))
    (BASE / "index.html").write_text(html)
    print(f"centers: {len(centers)} (raw {len(rows)}, dropped {len(dropped)})")
    print(f"districts: {len(districts)}")
    print(f"by_type: {meta['by_type']}")
    print(f"index.html: {(BASE / 'index.html').stat().st_size:,} bytes")


if __name__ == "__main__":
    build()
