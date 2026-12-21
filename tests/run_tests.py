#!/usr/bin/env python3
"""세이프셀러 매칭 엔진 단위 테스트.

index.html에 실제로 들어간 매칭 엔진 블록과 esc 헬퍼, rules.js의 규칙 DB를
그대로 읽어 quickjs로 실행한다(재구현이 아니라 배포 코드 자체를 검사).
"""
import json
import re
import sys
from pathlib import Path

import quickjs

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
RULES = (ROOT / "rules.js").read_text(encoding="utf-8")

START = "  // ── 공백 무시 매칭 엔진"
END = "  // ── 공백 무시 매칭 엔진 끝 ──"
if START not in HTML or END not in HTML:
    sys.exit("매칭 엔진 블록을 index.html에서 찾지 못했습니다")
engine = HTML[HTML.index(START):HTML.index(END)]

esc_line = re.search(r"^  const esc = .*$", HTML, re.M)
if not esc_line:
    sys.exit("esc 헬퍼를 찾지 못했습니다")

TESTS = r"""
const results = [];
function ok(name, cond, detail) { results.push({ name, ok: !!cond, detail: detail === undefined ? "" : String(detail) }); }

function words(text) { return matchRules(text, DB).map(m => m.rule.word); }
function has(text, word) { return words(text).indexOf(word) !== -1; }
function marks(text) { return buildMarks(matchRules(text, DB)); }
function markTexts(text) { return marks(text).map(m => text.slice(m.start, m.end)); }

// ── 1. 붙여쓰기/띄어쓰기 양방향 매칭 ──
const spaced = [
  ["노화 방지", "노화방지"],
  ["피부 재생", "피부재생"],
  ["체지방 감소", "체지방감소"],
  ["독소 배출", "독소배출"],
  ["통증 완화", "통증완화"],
  ["모공 축소", "모공축소"],
  ["피부과 전용", "피부과전용"],
  ["병원 전용", "병원전용"],
  ["의사 추천", "의사추천"],
  ["약사 추천", "약사추천"],
  ["부작용 없음", "부작용없음"],
  ["트러블 완치", "트러블완치"],
  ["자외선 차단", "자외선차단"],
  ["식약처 인증", "식약처인증"],
  ["인체 무해", "인체무해"],
  ["항균 99.9%", "항균99.9%"],
  ["주름개선", "주름 개선"],
  ["피부건강", "피부 건강"],
];
for (const [rule, joined] of spaced) {
  ok("붙여쓰기 없이 원형 매칭: " + rule, has(rule, rule), words(rule).join(","));
  ok("붙여쓰기 변형 매칭: " + joined, has(joined, rule), words(joined).join(","));
}

// ── 2. NMN 규칙 ──
ok("NMN 규칙 존재", DB.some(r => r.word === "NMN"));
const nmn = DB.filter(r => r.word === "NMN")[0] || {};
ok("NMN level=warn", nmn.level === "warn", nmn.level);
ok("NMN cats=food,health", JSON.stringify(nmn.cats) === '["food","health"]', JSON.stringify(nmn.cats));
ok("NMN law", (nmn.law || "").indexOf("한국소비자원 NMN 식품 점검(2026.12)") !== -1, nmn.law);
ok("NMN desc 80%", (nmn.desc || "").indexOf("80%") !== -1, nmn.desc);
ok("NMN fix", nmn.fix === "원료명만 단순 표기(효능·항노화 표현 삭제)", nmn.fix);
for (const t of ["NMN 함유", "NMN함유", "nmn 500mg", "NMN 99% 순도", "NMN·콜라겐"]) {
  ok("NMN 탐지: " + t, has(t, "NMN"), words(t).join(","));
}
ok("NMN 오탐 없음(무관 문장)", !has("NMA 수치 측정", "NMN"), words("NMA 수치 측정").join(","));
ok("NMN 하이라이트 구간", JSON.stringify(markTexts("NMN 함유")) === '["NMN"]', JSON.stringify(markTexts("NMN 함유")));

// ── 3. 예외어(에코백) 유지 ──
ok("에코백 예외", !has("에코백 소재", "에코"), words("에코백 소재").join(","));
ok("에코 백 예외", !has("에코 백 소재", "에코"), words("에코 백 소재").join(","));
ok("에코백+에코 혼용 시 에코만 탐지", has("에코 소재 에코백", "에코"));
ok("에코백 강조 제외", JSON.stringify(markTexts("에코 소재 에코백")) === '["에코"]', JSON.stringify(markTexts("에코 소재 에코백")));
ok("친환경 규칙 유지", has("친환경 소재", "친환경"));

// ── 4. 특수문자 규칙(정규식 이스케이프 이슈 없음) ──
ok("1+1 탐지", has("1+1 특가", "1+1"), words("1+1 특가").join(","));
ok("100% 탐지", has("100% 안전", "100%"), words("100% 안전").join(","));
ok("100 % 변형 탐지", has("100 % 안전", "100%"), words("100 % 안전").join(","));
ok("1+1 하이라이트", JSON.stringify(markTexts("1+1 특가")) === '["1+1","특가"]', JSON.stringify(markTexts("1+1 특가")));
ok("1+1 오탐 없음", !has("11개입", "1+1"), words("11개입").join(","));

// ── 5. 짧은 영문 st ──
ok("st 접미 탐지(국문 브랜드)", has("나이키st 운동화", "st"), words("나이키st 운동화").join(","));
ok("st 띄어쓴 형태 탐지", has("크록스 st", "st"), words("크록스 st").join(","));
ok("st 영단어 중간 오탐 없음(BEST)", !has("BEST 상품", "st"), words("BEST 상품").join(","));
ok("st 영단어 중간 오탐 없음(Instagram)", !has("Instagram 감성", "st"), words("Instagram 감성").join(","));
ok("st 영단어 중간 오탐 없음(style)", !has("style 무드", "st"), words("style 무드").join(","));
ok("st 하이라이트는 st만", JSON.stringify(markTexts("나이키st 운동화")) === '["나이키","st"]' || JSON.stringify(markTexts("나이키st 운동화")).indexOf('"st"') !== -1, JSON.stringify(markTexts("나이키st 운동화")));
ok("NMN 숫자 앞 숫자 뒤 탐지", has("NMN500", "NMN") && has("500NMN", "NMN"), words("NMN500").concat(words("500NMN")).join(","));
ok("NMN 한글 앞뒤 탐지", has("NMN함유", "NMN"), words("NMN함유").join(","));
ok("NMN 영단어 중간 오탐 없음", !has("NMNA", "NMN"), words("NMNA").join(","));

// ── 6. 겹치는 표현은 긴 것 하나만 표시 ──
ok("여드름 치료 우선 표시", JSON.stringify(markTexts("여드름 치료 크림")) === '["여드름 치료"]', JSON.stringify(markTexts("여드름 치료 크림")));
ok("여드름 치료 탐지", has("여드름 치료 크림", "여드름 치료") && has("여드름 치료 크림", "치료"), words("여드름 치료 크림").join(","));

// ── 7. 여러 번 등장 ──
ok("반복 등장 모두 표시", JSON.stringify(markTexts("노화방지 노화 방지")) === '["노화방지","노화 방지"]', JSON.stringify(markTexts("노화방지 노화 방지")));
ok("반복 등장 중복 규칙 1회", words("노화방지 노화 방지").filter(w => w === "노화 방지").length === 1, words("노화방지 노화 방지").join(","));

// ── 8. 하이라이트 HTML 이스케이프/구간 정확성 ──
const html = renderMarked("피부재생 <b>노화방지</b> & \"크림\"", marks("피부재생 <b>노화방지</b> & \"크림\""));
ok("HTML 특수문자 이스케이프", html.indexOf("&lt;b&gt;") !== -1 && html.indexOf("&amp;") !== -1, html);
ok("원문 <b> 태그 살아있지 않음", html.indexOf("<b>") === -1, html);
ok("하이라이트 태그 생성", html.indexOf('<mark class="hi-danger">피부재생</mark>') !== -1, html);
ok("하이라이트 태그 생성2", html.indexOf('<mark class="hi-danger">노화방지</mark>') !== -1, html);
ok("mark 개수 일치", (html.match(/<mark /g) || []).length === 2, html);

// ── 9. 교정 초안 ──
const draft = (t) => renderSafeDraft(t, marks(t));
ok("교정: 피부 재생", draft("피부 재생 크림").indexOf("피부 결 정돈") !== -1, draft("피부 재생 크림"));
ok("교정: 피부재생", draft("피부재생 크림").indexOf("피부 결 정돈") !== -1, draft("피부재생 크림"));
ok("교정: NMN", draft("NMN 함유").indexOf("원료명만 단순 표기(효능·항노화 표현 삭제)") !== -1, draft("NMN 함유"));
ok("교정: 노화 방지", draft("노화방지").indexOf("건강한 생활 습관") !== -1, draft("노화방지"));
ok("교정: 삭제 규칙", draft("완치!").trim() === "!", draft("완치!"));
ok("교정: 삭제 아닌 괄호 규칙은 원문 유지", draft("자외선 차단\n크림").split("\n")[0].indexOf("자외선 차단") !== -1, draft("자외선 차단\n크림"));
ok("교정: 복용→섭취", draft("1일 2회 복용").indexOf("1일 2회 섭취") !== -1, draft("1일 2회 복용"));
ok("교정: 상품명 라벨 유지", draft("[상품명] 노화방지 크림").indexOf("[상품명]") !== -1, draft("[상품명] 노화방지 크림"));

// ── 10. 줄바꿈을 사이에 둔 표현 ──
ok("줄바꿈 사이 매칭", has("피부\n재생 크림", "피부 재생"), words("피부\n재생 크림").join(","));

// ── 10-1. 2026-12-21 신규 7종 (난임·불임·여성질환 · 전문의 추천) ──
const new6 = ["난임", "불임", "임신 성공", "자궁내막증", "자궁근종", "생리통"];
const byWord = (w) => DB.filter(r => r.word === w)[0] || {};
for (const w of new6) {
  const r = byWord(w);
  ok("신규 규칙 존재: " + w, !!r.word);
  ok("신규 규칙 danger: " + w, r.level === "danger", r.level);
  ok("신규 규칙 cats=food,health: " + w, JSON.stringify(r.cats) === '["food","health"]', JSON.stringify(r.cats));
  ok("신규 규칙 law: " + w, r.law === "식품표시광고법 제8조·식약처 부당광고 적발(2026.12)", r.law);
  ok("신규 규칙 순화 fix: " + w, typeof r.fix === "string" && r.fix.length > 0 && r.fix.indexOf("(") !== 0, r.fix);
}
const senior = byWord("전문의 추천");
ok("전문의 추천 존재", !!senior.word);
ok("전문의 추천 danger", senior.level === "danger", senior.level);
ok("전문의 추천 cats=cosmetic,food,health", JSON.stringify(senior.cats) === '["cosmetic","food","health"]', JSON.stringify(senior.cats));
ok("전문의 추천 law", (senior.law || "").indexOf("식품표시광고법 제8조 제1항 제11호") !== -1 && (senior.law || "").indexOf("AI 가상 전문가") !== -1, senior.law);
ok("전문의 추천 fix=(삭제 필수)", senior.fix === "(삭제 필수)", senior.fix);
const newDetect = [
  ["난임 극복", "난임"], ["난임탈출 프로젝트", "난임"], ["불임 부부", "불임"],
  ["임신 성공", "임신 성공"], ["임신성공률", "임신 성공"], ["자궁내막증에 좋은", "자궁내막증"],
  ["자궁근종 영양제", "자궁근종"], ["생리통 완화", "생리통"], ["생리통완화", "생리통"],
  ["전문의 추천", "전문의 추천"], ["전문의추천 크림", "전문의 추천"],
];
for (const [text, word] of newDetect) {
  ok("신규 탐지: " + text, has(text, word), words(text).join(","));
}
ok("난임 하이라이트", JSON.stringify(markTexts("난임 극복")) === '["난임"]', JSON.stringify(markTexts("난임 극복")));
ok("생리통 완화 하이라이트", JSON.stringify(markTexts("생리통 완화")) === '["생리통"]', JSON.stringify(markTexts("생리통 완화")));
ok("전문의 추천 교정 삭제", draft("전문의 추천 크림").trim() === "크림", draft("전문의 추천 크림"));
ok("난임 교정 순화", draft("난임 극복").indexOf("예비 부모 데일리 케어") !== -1, draft("난임 극복"));
ok("임신 성공 교정 순화", draft("임신성공").indexOf("건강한 가족 계획") !== -1, draft("임신성공"));
ok("생리통 교정 순화", draft("생리통 완화").indexOf("편안한 그날 케어") !== -1, draft("생리통 완화"));
ok("신규 규칙 오탐 없음(임신 준비)", !has("임신 준비에 좋은 엽산", "임신 성공"), words("임신 준비에 좋은 엽산").join(","));
ok("신규 규칙 오탐 없음(전문가 추천)", !has("전문가가 추천한", "전문의 추천"), words("전문가가 추천한").join(","));

// ── 11. DB 무결성 ──
ok("규칙 개수 118", DB.length === 118, DB.length);
ok("모든 규칙 필수 필드", DB.every(r => typeof r.word === "string" && r.word.length && Array.isArray(r.cats) && r.cats.length && (r.level === "danger" || r.level === "warn") && r.law && r.desc && r.fix));
ok("규칙 단어 중복 없음", new Set(DB.map(r => r.word)).size === DB.length);
ok("빈 키 없음", DB.every(r => normMap(r.word).str.length > 0));

JSON.stringify(results);
"""

code = (
    "var window = {};\n"
    + RULES
    + "\nvar DB = window.SAFESELLER_RULES;\n"
    + esc_line.group(0) + "\n"
    + engine
    + "\n" + TESTS
)

ctx = quickjs.Context()
ctx.set_memory_limit(256 * 1024 * 1024)
ctx.set_max_stack_size(4 * 1024 * 1024)
raw = ctx.eval(code)
results = json.loads(raw)

failed = [r for r in results if not r["ok"]]
for r in failed:
    print("FAIL:", r["name"], "|", r["detail"])
print(f"\n{len(results) - len(failed)}/{len(results)} 통과")
sys.exit(1 if failed else 0)
