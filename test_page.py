#!/usr/bin/env python3
"""index.html 안의 스크립트를 최소 DOM 스텁으로 실행해 화면 로직을 검증한다.
(서버 없이 오프라인 단일 파일로 동작하는지 + 거리/정렬/검색 계산 확인용)
"""
import json
import re
import pathlib
import quickjs

BASE = pathlib.Path(__file__).resolve().parent
html = (BASE / "index.html").read_text()
scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
assert scripts, "script not found"
js = scripts[-1]

STUB = r"""
var __els = {};
function __mk(id){
  var e = {
    id: id, _html: '', _text: '', value: '', checked: false,
    classList: {
      _s: {}, add: function(){for(var i=0;i<arguments.length;i++)this._s[arguments[i]]=1;},
      remove: function(){for(var i=0;i<arguments.length;i++)delete this._s[arguments[i]];},
      toggle: function(c,f){ var on = (f===undefined)? !this._s[c] : !!f; if(on) this._s[c]=1; else delete this._s[c]; return on; },
      contains: function(c){ return !!this._s[c]; }
    },
    addEventListener: function(ev,fn){ (this._ev=this._ev||{})[ev]=fn; },
    dispatchEvent: function(ev){ var n=ev&&ev.type; if(this._ev&&this._ev[n]) this._ev[n](ev); return true; },
    getAttribute: function(k){ return this['_attr_'+k]||null; },
    setAttribute: function(k,v){ this['_attr_'+k]=v; },
    querySelectorAll: function(){ return []; }
  };
  Object.defineProperty(e, 'innerHTML', {
    get: function(){ return this._html; },
    set: function(v){ this._html = String(v); }
  });
  Object.defineProperty(e, 'textContent', {
    get: function(){ return this._text; },
    set: function(v){ this._text = String(v); }
  });
  return e;
}
var document = {
  getElementById: function(id){ if(!__els[id]) __els[id]=__mk(id); return __els[id]; },
  querySelectorAll: function(){ return []; },
  querySelector: function(){ return null; },
  addEventListener: function(){}
};
var window = { scrollTo: function(){}, addEventListener: function(){} };
function Event(t){ this.type = t; }
var navigator = {};
"""

ctx = quickjs.Context()
ctx.eval(STUB)
ctx.eval(js)

print("== 데이터 확인")
print(ctx.eval("C.length"), "centers;", "sidos:", ctx.eval("sidos().length"))

print("\n== 1) 당진시 선택 (시·군·구 기준)")
ctx.eval("setOriginFromDistrict('충청남도','당진시')")
print("origin:", ctx.eval("origin.label"))
print(ctx.eval("el('results').innerHTML").count("<article"), "cards")

def cards(ctx):
    h = ctx.eval("el('results').innerHTML")
    out = []
    for m in re.finditer(r'<h3>(.*?)</h3>.*?<div class="c-meta">(.*?)</div>.*?<div class="c-dist">(.*?)</div>', h, re.S):
        out.append((m.group(1), m.group(3).replace('<small>', '').replace('</small>', '').strip()[:40]))
    return out

for c in cards(ctx):
    print("  ", c)

print("\n== 2) GPS: 당진시청 인근(36.8907, 126.6459) 기준 TOP5")
ctx.eval("origin={lat:36.8907,lng:126.6459,label:'테스트 위치',kind:'gps'}; render();")
for i, c in enumerate(cards(ctx)):
    print("  ", i + 1, c)

print("\n== 3) 서울시청(37.5665,126.9780) 기준 TOP5")
ctx.eval("origin={lat:37.5665,lng:126.9780,label:'서울시청',kind:'gps'}; render();")
for i, c in enumerate(cards(ctx)):
    print("  ", i + 1, c)

print("\n== 4) 부산시청(35.1796,129.0756) 기준 TOP5, 한의원 필터")
ctx.eval("origin={lat:35.1796,lng:129.0756,label:'부산시청',kind:'gps'}; filterType='한의원'; render();")
for i, c in enumerate(cards(ctx)):
    print("  ", i + 1, c)

print("\n== 5) 검색 '대추밭'")
ctx.eval("filterType='전체'; doSearch('대추밭')")
print("origin:", ctx.eval("origin.label"), "| hit:", ctx.eval("hitName"))
for c in cards(ctx):
    print("  ", c)
print("tel 링크 포함:", 'tel:0413558300' in ctx.eval("el('results').innerHTML"))
print("길찾기 링크 포함:", 'map.kakao.com/link' in ctx.eval("el('results').innerHTML"))

print("\n== 6) 검색 '당진'")
ctx.eval("doSearch('당진')")
print("origin:", ctx.eval("origin.label"))
for c in cards(ctx):
    print("  ", c)

print("\n== 7) 검색 '없는지역명'")
ctx.eval("doSearch('없는지역명')")
print("hint:", ctx.eval("el('locHint').textContent"), "| warn:", ctx.eval("el('locHint').classList.contains('warn')"))

print("\n== 8) 거리 계산 정확도 (하버사인, 알려진 값 대조)")
print("서울시청~부산시청:", round(ctx.eval("hav(37.5665,126.9780,35.1796,129.0756)"), 1), "km (실제 직선 약 325km)")
print("당진 대추밭~당진시청:", round(ctx.eval("hav(36.898905,126.629991,36.8907,126.6459)"), 2), "km")
print("fmtDist:", ctx.eval("[fmtDist(0.42),fmtDist(3.75),fmtDist(123.4)].join(' / ')"))

print("\n== 9) 데이터 무결성")
print("좌표 없음:", ctx.eval("C.filter(function(c){return !c.lat||!c.lng;}).length"))
print("전화 없음:", ctx.eval("C.filter(function(c){return !c.tel;}).length"))
print("주소 없음:", ctx.eval("C.filter(function(c){return !c.addr;}).length"))
print("종별:", ctx.eval("JSON.stringify(C.reduce(function(a,c){a[c.type]=(a[c.type]||0)+1;return a;},{}))"))
print("시군구(기초) 수:", ctx.eval("(function(){var s={};C.forEach(function(c){var t=c.sgg.split(' ');var b=(t.length>1&&t[0].indexOf('시')>0)?t[0]:c.sgg;s[c.sido+'|'+b]=1;});return Object.keys(s).length;})()"))
print("시도 목록:", ctx.eval("sidos().join(', ')"))
print("\n== 10) 동이름 검색 '읍내동' (전국에 여러 곳)")
ctx.eval("mode='near'; searchHits=[]; hitName=''; el('sidoSel').value=''; el('sggSel').value=''; doSearch('읍내동')")
print("mode:", ctx.eval("mode"), "| hits:", ctx.eval("searchHits.length"))
print("head:", re.sub(r'<[^>]+>', ' ', ctx.eval("el('resultsHead').innerHTML")).strip()[:80])
print("results:", ctx.eval("el('results').innerHTML").count("<article"), "cards")
print("hint:", ctx.eval("el('locHint').textContent")[:90])

print("\n== 11) 시·도를 먼저 고른 뒤 '읍내동' 검색 (범위 좁힘)")
ctx.eval("el('sidoSel').value='충청남도'; fillSgg('충청남도'); el('sggSel').value='당진시'; doSearch('읍내동')")
print("mode:", ctx.eval("mode"), "| origin:", ctx.eval("origin.label"))
print("hits:", ctx.eval("searchHits.length"))
for c in cards(ctx)[:4]:
    print("  ", c)

print("\n== 12) 기관명 정확 검색 '문곡16형대추밭한의원' (공백 무시)")
ctx.eval("el('sidoSel').value=''; fillSgg(''); doSearch('문곡16형대추밭한의원')")
print("mode:", ctx.eval("mode"), "| hit:", ctx.eval("hitName"), "| origin:", ctx.eval("origin.label"))
print("강조 카드:", 'class="center hit"' in ctx.eval("el('results').innerHTML"))
print("카드 수:", ctx.eval("el('results').innerHTML").count("<article"))

print("\n== 13) 링크 형식")
print(ctx.eval("linkKakao(C[0])"))
print(ctx.eval("linkNaver(C[0])")[:90])
print("tel 정규화:", ctx.eval("C.map(function(c){return c.tel.replace(/[^0-9+]/g,'');}).filter(function(t){return !/^0[0-9]{8,10}$/.test(t);}).length"), "건이 예상 밖 형식")

print("\n== 14) TOP5 정렬 단조성 (임의 5개 지점)")
print(ctx.eval("""(function(){
  var pts=[[37.5,127.0],[36.35,127.38],[35.1,129.0],[37.75,128.87],[35.87,128.6]];
  return pts.map(function(p){
    var d=C.map(function(c){return hav(p[0],p[1],c.lat,c.lng);}).sort(function(a,b){return a-b;}).slice(0,5);
    return d.map(function(x){return Math.round(x*10)/10;}).join(' < ');
  }).join(' | ');
})()"""))
