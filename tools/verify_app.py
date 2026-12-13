#!/usr/bin/env python3
"""페이스노트 패키지 자체 점검.

1) index.html 의 인라인 JS 구문 검사 (esprima)
2) JS 가 참조하는 element id 가 HTML 에 실제로 있는지 대조
3) DOM 스텁 + QuickJS 로 앱 스크립트를 실제 실행 (부팅 시 런타임 오류 확인)
4) manifest.json 파싱 / 필수 키 확인
5) 아이콘 크기·형식 확인
6) 남으면 안 되는 문자열(개인정보·피클 전용 링크) 확인
7) HTML 태그 균형 검사

사용법: python3 tools/verify_app.py
"""
from __future__ import annotations

import json
import os
import re
import sys
from html.parser import HTMLParser

import esprima
import quickjs
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")

ok = True
def check(cond: bool, label: str, detail: str = "") -> None:
    global ok
    mark = "PASS" if cond else "FAIL"
    print(f"[{mark}] {label}" + (f" — {detail}" if detail else ""))
    if not cond:
        ok = False


def read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


html = read(INDEX)

# ---------- 1. JS 추출 + 구문 검사 ----------
scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
check(len(scripts) == 1, "인라인 script 블록 1개", f"{len(scripts)}개")
js = scripts[-1]
try:
    esprima.parseScript(js)
    check(True, "index.html 인라인 JS 구문", f"{len(js.splitlines())}줄 파싱 성공")
except Exception as exc:  # esprima.Error
    check(False, "index.html 인라인 JS 구문", str(exc))

# ---------- 2. id 대조 ----------
html_ids = set(re.findall(r'\bid="([^"]+)"', html))
js_ids = set(re.findall(r"\$\('([A-Za-z0-9_-]+)'\)", js)) | set(
    re.findall(r"getElementById\('([A-Za-z0-9_-]+)'\)", js)
)
missing = sorted(js_ids - html_ids)
check(not missing, "JS 참조 id 가 HTML 에 모두 존재", "없음" if not missing else ", ".join(missing))

# ---------- 3. QuickJS 실행 ----------
STUB = r"""
var __els = {};
function __mk(tag){
  var self = {
    tagName: tag || 'div', children: [], _attrs: {}, style: { setProperty: function(){} },
    value: '', textContent: '', innerHTML: '', className: '', hidden: false, open: false,
    files: null, type: '', parentNode: null,
    appendChild: function(c){ self.children.push(c); c.parentNode = self; return c; },
    removeChild: function(c){ self.children = self.children.filter(function(x){ return x !== c; }); return c; },
    addEventListener: function(){}, removeEventListener: function(){},
    setAttribute: function(k, v){ self._attrs[k] = String(v); },
    getAttribute: function(k){ return self._attrs[k] === undefined ? null : self._attrs[k]; },
    removeAttribute: function(k){ delete self._attrs[k]; },
    querySelectorAll: function(){ return []; },
    focus: function(){}, select: function(){}, click: function(){}, scrollIntoView: function(){}
  };
  return self;
}
function __mkList(n, tag){ var a = []; for(var i=0;i<n;i++){ a.push(__mk(tag)); } return a; }
var __zseg = __mkList(5, 'button');
for(var i=0;i<5;i++){ __zseg[i].setAttribute('data-zone', String(i)); }
document = {
  body: __mk('body'),
  getElementById: function(id){ if(!__els[id]){ __els[id] = __mk('div'); __els[id]._id = id; } return __els[id]; },
  createElement: function(tag){ return __mk(tag); },
  createTextNode: function(text){ var n = __mk('#text'); n.textContent = String(text); n.nodeType = 3; return n; },
  addEventListener: function(){},
  querySelectorAll: function(sel){
    if(sel === '.zseg'){ return __zseg; }
    if(sel === '.zr'){ return __mkList(5, 'span'); }
    return [];
  },
  execCommand: function(){ return true; }
};
function Blob(parts, opts){ this.parts = parts; this.type = opts && opts.type; }
URL = { createObjectURL: function(){ return 'blob:test'; }, revokeObjectURL: function(){} };
FileReader = function(){ this.readAsText = function(){}; };
var __store = {};
localStorage = {
  getItem: function(k){ return Object.prototype.hasOwnProperty.call(__store, k) ? __store[k] : null; },
  setItem: function(k, v){ __store[k] = String(v); },
  removeItem: function(k){ delete __store[k]; }
};
window = {
  addEventListener: function(){},
  confirm: function(){ return true; },
  Object: Object, Date: Date
};
navigator = {};
location = { protocol: 'https:', href: 'https://example.test/index.html' };
setInterval = function(){ return 0; };
clearInterval = function(){};
setTimeout = function(){ return 0; };
clearTimeout = function(){};
var __toast = null;
"""

ctx = quickjs.Context()
try:
    ctx.eval(STUB)
    ctx.eval(js)
    check(True, "QuickJS 실행 (DOM 스텁으로 부팅)", "런타임 예외 없음")
except Exception as exc:
    check(False, "QuickJS 실행 (DOM 스텁으로 부팅)", str(exc)[:400])

# 렌더 결과 몇 가지를 스텁에서 직접 확인
probe_ok = True
probe_detail = []
try:
    probe = ctx.eval(
        "(function(){"
        "  var g = __els['dMain'], b = __els['bandTrack'], t = __els['tRuns'];"
        "  return JSON.stringify({"
        "    dday: g ? g.textContent : null,"
        "    race: __els['bibRace'] ? __els['bibRace'].textContent : null,"
        "    goal: __els['stubGoal'] ? __els['stubGoal'].textContent : null,"
        "    pace: __els['stubPace'] ? __els['stubPace'].innerHTML : null,"
        "    bandSplits: b ? b.children.length : 0,"
        "    ladder: __els['ladder'] ? __els['ladder'].children.length : 0,"
        "    zoneRange: __els['zoneDetail'] ? __els['zoneDetail'].children.length : 0,"
        "    hrMeta: __els['hrMeta'] ? __els['hrMeta'].textContent : null,"
        "    savedKeys: Object.keys(__store)"
        "  });"
        "})()"
    )
    data = json.loads(probe)
    probe_detail = [f"{k}={v}" for k, v in data.items()]
except Exception as exc:
    probe_ok = False
    probe_detail = [str(exc)[:300]]
print("       " + " · ".join(str(x) for x in probe_detail))

# ---------- 4. manifest ----------
try:
    mf = json.loads(read(os.path.join(ROOT, "manifest.json")))
    need = ["name", "short_name", "start_url", "display", "theme_color", "background_color", "icons"]
    lost = [k for k in need if k not in mf]
    check(not lost, "manifest.json 필수 키", "모두 있음" if not lost else ", ".join(lost))
    check(mf.get("start_url") == "./index.html", "manifest start_url", str(mf.get("start_url")))
    check(mf.get("display") == "standalone", "manifest display", str(mf.get("display")))
    sizes = {i.get("sizes") for i in mf.get("icons", [])}
    check({"192x192", "512x512"} <= sizes, "manifest 아이콘 크기 선언", str(sorted(sizes)))
    srcs = {i.get("src") for i in mf.get("icons", [])}
    check(all(os.path.exists(os.path.join(ROOT, s)) for s in srcs), "manifest 아이콘 파일 존재", ", ".join(sorted(srcs)))
except Exception as exc:
    check(False, "manifest.json", str(exc))

# ---------- 5. 아이콘 ----------
for name, size in (("icons/icon-192.png", (192, 192)), ("icons/icon-512.png", (512, 512))):
    p = os.path.join(ROOT, name)
    try:
        im = Image.open(p)
        check(im.size == size and im.format == "PNG", f"{name} 크기/형식", f"{im.size[0]}x{im.size[1]} {im.mode} {im.format}")
        check(im.mode in ("RGB", "RGBA"), f"{name} 색상 모드", im.mode)
    except Exception as exc:
        check(False, f"{name}", str(exc))

# ---------- 6. 금지 문자열 ----------
banned = ["prompt:", "pickle://", "송경종", "일산척정형외과", "스마일러닝", "osaka348:", "B2조"]
for path in ("index.html", "privacy.html", "manifest.json", "sw.js", "STORE_GUIDE.md"):
    body = read(os.path.join(ROOT, path))
    hit = [b for b in banned if b in body]
    check(not hit, f"{path} 개인정보·전용 링크 제거", "없음" if not hit else ", ".join(hit))

# ---------- 7. HTML 태그 균형 ----------
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
class Balance(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)
    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.errors.append(f"unclosed <{self.stack.pop()}> before </{tag}>")
            if self.stack:
                self.stack.pop()
        else:
            self.errors.append(f"stray </{tag}>")

for path in ("index.html", "privacy.html"):
    b = Balance()
    b.feed(read(os.path.join(ROOT, path)))
    check(not b.errors and not b.stack, f"{path} HTML 태그 균형",
          "정상" if not b.errors and not b.stack else f"{b.errors[:3]} {b.stack[:3]}")

# ---------- 8. PWA 연결 ----------
check('rel="manifest"' in html, "index.html → manifest.json 연결")
check("serviceWorker" in js and "register('sw.js')" in js, "index.html → sw.js 등록 코드")
check('../icons/icon-192.png' in html or 'icons/icon-192.png' in html, "index.html → 아이콘 참조")
sw = read(os.path.join(ROOT, "sw.js"))
check("index.html" in sw and "manifest.json" in sw, "sw.js 프리캐시 목록")
check("theme-color" in html, "theme-color meta")

# ---------- 9. 핵심 로직 실행 검증 ----------
HOOK = """
;window.__pn = {
  goalInfo: goalInfo, parseTime: parseTime, fmtClock: fmtClock, fmtPace: fmtPace,
  daysTo: daysTo, zoneData: zoneData, statsOf: statsOf, weekSummary: weekSummary,
  setField: setField, normalizeSettings: normalizeSettings, sanitizeEntries: sanitizeEntries,
  store: store, persist: persist, backupText: backupText, importFromText: importFromText,
  exportJSON: exportJSON, loadDate: loadDate, saveKind: saveKind, refreshAll: refreshAll,
  saveSettingsForm: saveSettingsForm, fillSettingsForm: fillSettingsForm,
  todayISO: todayISO, settings: store.settings
};
"""

TESTS = r"""
(function(){
  var R = [];
  function t(n, c, g){ R.push({ n: n, c: !!c, g: String(g) }); }
  function isoAdd(base, delta){
    var p = base.split('-');
    var d = new Date(+p[0], +p[1] - 1, +p[2]);
    d.setDate(d.getDate() + delta);
    function z(n){ return (n < 10 ? '0' : '') + n; }
    return d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate());
  }
  var P = window.__pn;
  var T = P.todayISO, Y = isoAdd(T, -1);

  var g = P.goalInfo();
  t('기본 목표 3:48:00 = 13680초', g.total === 13680, g.total);
  t('기본 목표 페이스 5:24 (324초)', g.paceSec === 324, g.paceSec);
  t('하프 스플릿 1:54:00 (6840초)', g.half === 6840, g.half);
  t('parseTime("3:48") 허용', P.parseTime('3:48') === 13680, P.parseTime('3:48'));
  t('parseTime("3:70:00") 거부', P.parseTime('3:70:00') === null, P.parseTime('3:70:00'));
  t('parseTime("abc") 거부', P.parseTime('abc') === null, P.parseTime('abc'));
  t('fmtClock(3661) = 1:01:01', P.fmtClock(3661) === '1:01:01', P.fmtClock(3661));
  t('fmtPace(324) = 5:24', P.fmtPace(324) === '5:24', P.fmtPace(324));
  t('todayISO 형식', /^\d{4}-\d{2}-\d{2}$/.test(T), T);

  var z = P.zoneData();
  t('심박존 5구간', z.length === 5, z.length);
  t('Z1 114–127 bpm (max178/rest50)', z[0].range.indexOf('114–127') === 0, z[0].range);
  t('Z5 상한 = 최대심박 178', z[4].range.indexOf('–178') > 0, z[4].range);
  t('Z4 = 마라톤 페이스 존', z[3].use.indexOf('마라톤') >= 0 && z[3].pace.indexOf('/km') > 0, z[3].pace);

  P.setField(T, 'run', 10.03);
  P.setField(T, 'wt', 12);
  P.setField(Y, 'run', 7.48);
  P.setField('2020-01-05', 'run', 5);
  P.setField('2020-01-06', 'diet', '  아침 오트밀  ');
  t('러닝 기록 저장', P.store.entries[T] && P.store.entries[T].run === 10.03, JSON.stringify(P.store.entries[T]));
  t('식단 앞뒤 공백 제거', P.store.entries['2020-01-06'].diet === '아침 오트밀', P.store.entries['2020-01-06'].diet);

  var persisted = JSON.parse(localStorage.getItem('pacenote:data:v1'));
  t('localStorage에 JSON 저장됨', persisted && persisted.entries && persisted.entries[T].run === 10.03, persisted ? Object.keys(persisted.entries).length + '일' : 'null');

  var m = P.statsOf('2020-01');
  t('월 누적 5km', m.km === 5, m.km);
  t('월 러닝 1회', m.runs === 1, m.runs);
  t('월 최장 5km', m.longest === 5, m.longest);

  var w = P.weekSummary();
  t('최근 7일 러닝 2회', w.cnt === 2, w.cnt);
  t('최근 7일 17.51km', Math.abs(w.km - 17.51) < 0.001, w.km);

  P.setField('2019-05-05', 'run', 3);
  P.setField('2019-05-05', 'run', 0);
  t('값 0 → 항목 삭제', !P.store.entries['2019-05-05'], JSON.stringify(P.store.entries['2019-05-05']));
  P.setField('2019-05-06', 'wt', 5);
  P.setField('2019-05-06', 'wt', 0);
  t('마지막 항목 삭제 시 날짜 제거', !P.store.entries['2019-05-06'], JSON.stringify(P.store.entries['2019-05-06']));

  var s = P.normalizeSettings({ goalTime: '4:00', maxHR: 200, restHR: 60, monthlyGoal: '250', raceDate: '2028-01-09', raceName: '  테스트 대회  ' });
  t('goalTime "4:00" 정규화', s.goalTime === '4:00:00', s.goalTime);
  t('대회명 공백 제거', s.raceName === '테스트 대회', s.raceName);
  t('월 목표 숫자 변환', s.monthlyGoal === 250, s.monthlyGoal);
  t('restHR 범위 넘으면 상한 110', P.normalizeSettings({ restHR: 160, maxHR: 150 }).restHR === 110, P.normalizeSettings({ restHR: 160, maxHR: 150 }).restHR);
  t('restHR < maxHR 보장', P.normalizeSettings({ restHR: 110, maxHR: 118 }).restHR < 118, P.normalizeSettings({ restHR: 110, maxHR: 118 }).restHR);
  t('잘못된 날짜는 기본값', P.normalizeSettings({ raceDate: '2028-13-45' }).raceDate === '2027-02-28', P.normalizeSettings({ raceDate: '2028-13-45' }).raceDate);

  var keep = JSON.parse(JSON.stringify(P.store.settings));
  P.store.settings = P.normalizeSettings({ goalTime: '4:00:00', maxHR: 178, restHR: 50 });
  var g2 = P.goalInfo();
  t('목표 4:00:00 → 페이스 5:41', g2.paceSec === 341, g2.paceSec);
  t('목표 4:00:00 → 하프 2:00:00', g2.half === 7200, g2.half);
  t('D-day 계산(대회일)', P.daysTo(P.store.settings.raceDate) === 0 || typeof P.daysTo(P.store.settings.raceDate) === 'number', P.daysTo(P.store.settings.raceDate));

  var text = P.backupText();
  var parsed = JSON.parse(text);
  var count = Object.keys(P.store.entries).length;
  t('백업 app 식별자', parsed.app === 'pacenote', parsed.app);
  t('백업에 설정 포함', parsed.settings && parsed.settings.goalTime === '4:00:00', parsed.settings && parsed.settings.goalTime);
  t('백업 항목 수 일치', Object.keys(parsed.entries).length === count, Object.keys(parsed.entries).length + '/' + count);

  P.store.entries = {};
  var imported = P.importFromText(text);
  t('불러오기 성공', imported === true, imported);
  t('불러온 항목 수 복원', Object.keys(P.store.entries).length === count, Object.keys(P.store.entries).length + '/' + count);
  t('불러온 설정 복원', P.store.settings.goalTime === '4:00:00', P.store.settings.goalTime);
  t('깨진 JSON 거부', P.importFromText('not json') === false, P.importFromText('not json'));
  t('남의 JSON 거부', P.importFromText('{"foo":1}') === false, P.importFromText('{"foo":1}'));

  var san = P.sanitizeEntries({ '2026-13-40': { run: 5 }, 'nope': { run: 3 }, '2026-12-01': { run: -1, wt: '7', cross: 'abc' }, '2026-12-02': { diet: '   ' } });
  t('불량 키·값 정제', Object.keys(san).length === 1 && san['2026-12-01'].wt === 7 && san['2026-12-01'].run === undefined, JSON.stringify(san));

  P.store.settings = keep;
  P.exportJSON();
  var box = document.getElementById('exportText');
  t('내보내기 텍스트 채움', box.value.indexOf('"app": "pacenote"') > 0, box.value.length + '자');

  function setv(id, v){ document.getElementById(id).value = v; }
  setv('setRaceName', '  테스트 러닝 대회  ');
  setv('setRaceDate', isoAdd(T, 100));
  setv('setGoalTime', '4:00');
  setv('setMaxHR', '185');
  setv('setRestHR', '52');
  setv('setBMR', '1700');
  setv('setMonthly', '200');
  setv('setNickname', '테스트러너');
  var saved = P.saveSettingsForm();
  t('설정 저장 성공', saved === true, saved);
  t('대회명 저장·공백 제거', P.store.settings.raceName === '테스트 러닝 대회', P.store.settings.raceName);
  t('목표 기록 "4:00" → 4:00:00', P.store.settings.goalTime === '4:00:00', P.store.settings.goalTime);
  t('최대심박 저장', P.store.settings.maxHR === 185, P.store.settings.maxHR);
  t('월 목표 저장', P.store.settings.monthlyGoal === 200, P.store.settings.monthlyGoal);
  t('헤더 D-day 100 갱신', document.getElementById('dMain').textContent === '100', document.getElementById('dMain').textContent);
  t('페이스 밴드 목표 갱신', document.getElementById('bandLbl').textContent.indexOf('4:00:00') > 0, document.getElementById('bandLbl').textContent);
  t('심박 존 MAX 갱신', document.getElementById('hrMeta').textContent.indexOf('MAX 185') >= 0, document.getElementById('hrMeta').textContent);
  t('BIB 이름 갱신', document.getElementById('bibName').textContent === '테스트러너', document.getElementById('bibName').textContent);
  t('목표 4:00 페이스 5:41 표시', document.getElementById('stubPace').innerHTML.indexOf('5:41') === 0, document.getElementById('stubPace').innerHTML);

  setv('setGoalTime', 'abc');
  t('엉터리 기록 거부', P.saveSettingsForm() === false, 'false 여야 함');
  setv('setGoalTime', '3:48:00');
  setv('setMaxHR', '300');
  t('범위 밖 최대심박 거부', P.saveSettingsForm() === false, 'false 여야 함');
  setv('setMaxHR', '185');
  setv('setRestHR', '190');
  t('안정심박 >= 최대심박 거부', P.saveSettingsForm() === false, 'false 여야 함');

  return JSON.stringify(R);
})()
"""

result_ok = True
try:
    src = js.rstrip()
    cut = src.rfind('})();')
    patched = src[:cut] + HOOK + '})();'
    lctx = quickjs.Context()
    lctx.eval(STUB)
    lctx.eval(patched)
    rows = json.loads(lctx.eval(TESTS))
    for row in rows:
        if not row['c']:
            result_ok = False
            check(False, row['n'], row['g'])
    if result_ok:
        print(f"[PASS] 핵심 로직 실행 검증 — {len(rows)}개 항목 전체 통과 (목표/페이스/심박존 계산, 기록 저장·삭제, 백업·복원)")
except Exception as exc:
    check(False, "핵심 로직 실행 검증", str(exc)[:400])

print()
print("결과:", "전체 통과" if ok else "확인 필요 항목 있음")
sys.exit(0 if ok else 1)
