import random, datetime as dt, os, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
random.seed(20261214)
FONT = "맑은 고딕"

# ---------- 공통 재료 ----------
SURN = list("김이박최정강조윤장임한오서신권황안송류전홍고문양손배백허남심노하곽성차주우구민유나진지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모탁국어은편용")
SURN = ["김"]*20+["이"]*15+["박"]*9+["최"]*5+["정"]*5+list("강조윤장임한오서신권황안송류전홍고문양손배백허남심노하곽성차주우구")
GIV1 = list("민서지현수준도예하주시은윤채유연태성건우재진승동혜영정다소나경상")
GIV2 = list("준원우호현민서연윤아진희영빈은혁석훈수경미빈율람솔결찬규")
def name():
    return random.choice(SURN) + random.choice(GIV1) + random.choice(GIV2)

def unique_names(n):
    s = set()
    while len(s) < n: s.add(name())
    return list(s)

ROMA = {}
ROM = ["min", "seo", "ji", "hyun", "su", "jun", "do", "ye", "ha", "ju", "eun", "yoon", "chae", "yu", "yeon",
       "sung", "woo", "jae", "jin", "dong", "hye", "young", "da", "so", "na", "kyung", "sang", "ho", "won", "bin"]
LAST = ["kim", "lee", "park", "choi", "jung", "kang", "cho", "yoon", "jang", "lim", "han", "oh", "shin", "kwon"]
def email_id(nm):
    s = random.choice(ROM) + random.choice(ROM)
    return random.choice([f"{s}.{random.choice(LAST)}", f"{random.choice(LAST)}{s}{random.randint(1, 99)}", f"{s}{random.randint(80, 99)}"])

CITIES = [
    ("서울특별시", ["강남구 테헤란로", "서초구 서초대로", "마포구 월드컵북로", "영등포구 여의대로", "송파구 올림픽로", "중구 세종대로", "구로구 디지털로", "성동구 왕십리로"]),
    ("경기도", ["성남시 분당구 판교역로", "수원시 영통구 광교로", "고양시 일산동구 중앙로", "용인시 기흥구 흥덕중앙로", "안양시 동안구 시민대로"]),
    ("인천광역시", ["연수구 컨벤시아대로", "남동구 인주대로"]),
    ("부산광역시", ["해운대구 센텀중앙로", "부산진구 중앙대로"]),
    ("대구광역시", ["수성구 동대구로", "북구 엑스코로"]),
    ("대전광역시", ["유성구 대학로", "서구 둔산로"]),
    ("광주광역시", ["서구 상무중앙로", "북구 첨단과기로"]),
]
def address():
    c, roads = random.choice(CITIES)
    return f"{c} {random.choice(roads)} {random.randint(1, 350)}"

def phone_clean():
    return f"010-{random.randint(2000,9999)}-{random.randint(1000,9999)}"

def dirty_phone(p):
    r = random.random()
    d = p.replace("-", "")
    if r < 0.40: return d                      # 01012345678
    if r < 0.55: return p.replace("-", " ")    # 010 1234 5678
    if r < 0.62: return p.replace("-", ".")    # 010.1234.5678
    return p

# ---------- 거래처 (표기 흔들림 포함) ----------
BASE_CLIENTS = ["한빛상사", "대성물산", "미래테크", "서울오피스", "그린유통", "동방전자", "새한산업", "제일솔루션",
                "우리시스템", "청솔무역", "태평양물류", "하나디자인", "누리교육", "한강건설", "성원제약", "푸른식품",
                "에이스컴퍼니", "코리아메디", "온누리마트", "신세계로직스", "글로벌인터", "스마트팩토리", "다온컨설팅",
                "백두정밀", "케이넷", "라온소프트", "바른회계법인", "해든병원", "모아리테일", "더존상회"]
CLIENTS = []
for b in BASE_CLIENTS:
    CLIENTS.append({
        "base": b,
        "addr": address(),
        "contact": name(),
        "phone": phone_clean(),
        "mail": f"{email_id(b)}@{random.choice(['naver.com','gmail.com','daum.net','hanmail.net','example.co.kr'])}",
    })
def client_label(b, dirty=True):
    if not dirty or random.random() < 0.55:
        return f"(주){b}"
    return random.choice([f"주식회사 {b}", f"{b}(주)", f"㈜{b}", f"(주) {b}", f"{b} 주식회사", f"(주){b} "])

# ---------- 상품 ----------
PRODUCTS = [
    ("OF-1001", "A4 복사용지 (2500매)", "사무용품", 24000),
    ("OF-1002", "중성펜 0.5mm (12입)", "사무용품", 6500),
    ("OF-1003", "프레젠터 레이저포인터", "사무용품", 32000),
    ("OF-1004", "고급 파일 바인더 (10입)", "사무용품", 15000),
    ("IT-2001", "27인치 QHD 모니터", "IT기기", 289000),
    ("IT-2002", "무선 키보드 마우스 세트", "IT기기", 45000),
    ("IT-2003", "업무용 노트북 15인치", "IT기기", 1190000),
    ("IT-2004", "USB-C 멀티 허브", "IT기기", 38000),
    ("IT-2005", "레이저 복합기", "IT기기", 520000),
    ("IT-2006", "웹캠 FHD", "IT기기", 69000),
    ("FN-3001", "인체공학 사무용 의자", "가구", 340000),
    ("FN-3002", "높이조절 스탠딩 책상", "가구", 480000),
    ("FN-3003", "3단 서랍 캐비닛", "가구", 135000),
    ("FN-3004", "회의 테이블 (6인용)", "가구", 620000),
    ("SW-4001", "오피스 소프트웨어 1년 구독", "소프트웨어", 149000),
    ("SW-4002", "백신 프로그램 1년 라이선스", "소프트웨어", 39000),
    ("SW-4003", "디자인 툴 1년 구독", "소프트웨어", 297000),
    ("CS-5001", "커피 원두 1kg", "탕비용품", 28000),
    ("CS-5002", "종이컵 (1000개)", "탕비용품", 19000),
    ("CS-5003", "생수 500ml (40병)", "탕비용품", 12000),
]
QTY_RANGE = {"사무용품": (5, 80), "IT기기": (1, 25), "가구": (1, 15), "소프트웨어": (3, 60), "탕비용품": (5, 50)}

DEPTS = {
    "영업1팀": unique_names(4),
    "영업2팀": unique_names(4),
    "온라인팀": unique_names(3),
    "기업영업팀": unique_names(3),
    "공공영업팀": unique_names(2),
}
# 거래처-부서 고정 배정 (실무처럼 담당 부서가 정해져 있음)
for c in CLIENTS:
    c["dept"] = random.choice(list(DEPTS))
    c["rep"] = random.choice(DEPTS[c["dept"]])

def dept_label(d):
    if random.random() < 0.08:
        return d.replace("1팀", " 1팀").replace("2팀", " 2팀") if "팀" in d and d[-2].isdigit() else d + " "
    return d

# ---------- 스타일 헬퍼 ----------
HDR_FILL = PatternFill("solid", fgColor="D9E1F2")
thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)

def write_table(ws, headers, rows, start_row=1, widths=None, numfmt=None):
    for j, h in enumerate(headers, 1):
        c = ws.cell(row=start_row, column=j, value=h)
        c.font = Font(name=FONT, bold=True); c.fill = HDR_FILL
        c.alignment = Alignment(horizontal="center", vertical="center"); c.border = BORDER
    for i, r in enumerate(rows, start_row + 1):
        for j, v in enumerate(r, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.font = Font(name=FONT); c.border = BORDER
            if numfmt and headers[j-1] in numfmt:
                c.number_format = numfmt[headers[j-1]]
    for j, h in enumerate(headers, 1):
        w = (widths or {}).get(h)
        if w is None:
            longest = max([len(str(h))] + [len(str(r[j-1])) for r in rows[:200] if r[j-1] is not None])
            w = min(max(10, longest * 1.6), 48)
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = ws.cell(row=start_row + 1, column=1)

# ---------- 1. 월별 매출 ----------
SALES_HDR = ["주문번호", "주문일자", "거래처명", "거래처주소", "거래처담당자", "담당자연락처", "담당자이메일",
             "담당부서", "영업사원", "상품코드", "상품명", "카테고리", "수량", "단가", "공급가액", "부가세", "합계금액", "결제상태", "비고"]
MEMO = ["", "", "", "", "", "", "긴급 배송 요청", "세금계산서 별도 발행", "분할 납품", "견적 재요청 후 확정", "설치 포함", "월말 일괄 결제"]
HOLIDAYS = {dt.date(2026, 1, 1), dt.date(2026, 2, 16), dt.date(2026, 2, 17), dt.date(2026, 2, 18), dt.date(2026, 3, 2)}
order_seq = {"01": 0, "02": 0, "03": 0, "04": 0}

def gen_month(year, month, n, dirty=True):
    rows = []
    days = (dt.date(year, month % 12 + 1, 1) - dt.timedelta(days=1)).day if month < 12 else 31
    for _ in range(n):
        d = dt.date(year, month, random.randint(1, days))
        while d.weekday() >= 5 or d in HOLIDAYS:
            d = dt.date(year, month, random.randint(1, days))
        c = random.choice(CLIENTS)
        p = random.choice(PRODUCTS)
        q = random.randint(*QTY_RANGE[p[2]])
        price = p[3]
        supply = q * price
        vat = supply // 10
        mm = f"{month:02d}"
        order_seq[mm] += 1
        oid = f"SO-{year}{mm}-{order_seq[mm]:04d}"
        status = random.choices(["결제완료", "미수", "부분결제"], [0.78, 0.15, 0.07])[0]
        if d >= dt.date(year, month, max(1, days - 6)) and random.random() < 0.3:
            status = "미수"
        date_val = d
        if dirty:
            r = random.random()
            if r < 0.12: date_val = d.strftime("%Y.%m.%d")      # 텍스트 날짜
            elif r < 0.18: date_val = d.strftime("%Y-%m-%d")
        rows.append([
            oid, date_val,
            client_label(c["base"], dirty),
            c["addr"],
            c["contact"],
            dirty_phone(c["phone"]) if dirty else c["phone"],
            c["mail"],
            dept_label(c["dept"]) if dirty else c["dept"],
            c["rep"], p[0], p[1], p[2], q, price, supply, vat, supply + vat,
            status, random.choice(MEMO),
        ])
    rows.sort(key=lambda r: (r[1] if isinstance(r[1], dt.date) else dt.datetime.strptime(r[1].replace(".", "-"), "%Y-%m-%d").date(), r[0]))
    # 주문번호를 날짜순으로 다시 매김
    for i, r in enumerate(rows, 1):
        r[0] = f"SO-{year}{month:02d}-{i:04d}"
    return rows

def add_dups(rows, k):
    for _ in range(k):
        src = random.choice(rows)
        idx = rows.index(src)
        rows.insert(idx + 1, list(src))
    return rows

NUMFMT_SALES = {"주문일자": "yyyy-mm-dd", "수량": "#,##0", "단가": "#,##0", "공급가액": "#,##0", "부가세": "#,##0", "합계금액": "#,##0", "합계": "#,##0"}

# 1월: 기본 형태
jan = add_dups(gen_month(2026, 1, 142), 6)
wb = Workbook(); ws = wb.active; ws.title = "1월"
write_table(ws, SALES_HDR, jan, numfmt=NUMFMT_SALES)
wb.save(os.path.join(OUT, "매출_2026_01월.xlsx"))

# 2월: 위에 제목 줄 + 빈 줄 (실제 보고 양식처럼)
feb = add_dups(gen_month(2026, 2, 128), 5)
wb = Workbook(); ws = wb.active; ws.title = "2월"
ws["A1"] = "2026년 2월 매출 현황"; ws["A1"].font = Font(name=FONT, bold=True, size=14)
ws["A2"] = "작성: 영업지원팀 / 단위: 원(VAT 포함)"; ws["A2"].font = Font(name=FONT, size=9, color="808080")
write_table(ws, SALES_HDR, feb, start_row=4, numfmt=NUMFMT_SALES)
wb.save(os.path.join(OUT, "매출_2026_02월.xlsx"))

# 3월: 머리글 이름 일부 다름 + 열 순서 바뀜 (다른 담당자가 작성)
mar = add_dups(gen_month(2026, 3, 156), 7)
MAR_HDR = ["주문번호", "주문일", "거래처", "거래처주소", "거래처담당자", "연락처", "이메일",
           "담당부서", "영업사원", "상품코드", "상품명", "카테고리", "수량", "단가", "공급가액", "부가세", "합계", "결제상태", "비고"]
order = [0, 1, 7, 8, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18]
mar_rows = [[r[i] for i in order] for r in mar]
wb = Workbook(); ws = wb.active; ws.title = "Sheet1"
write_table(ws, [MAR_HDR[i] for i in order], mar_rows,
            numfmt={"주문일": "yyyy-mm-dd", **NUMFMT_SALES})
wb.save(os.path.join(OUT, "매출_2026_03월.xlsx"))

# 4월: 2교시 '새 파일 넣고 새로 고침' 시연용 (깔끔한 1월 양식)
apr = gen_month(2026, 4, 135, dirty=False)
wb = Workbook(); ws = wb.active; ws.title = "4월"
write_table(ws, SALES_HDR, apr, numfmt=NUMFMT_SALES)
wb.save(os.path.join(OUT, "매출_2026_04월.xlsx"))

# ---------- 2. 수강생 명단 ----------
COURSES = [("엑셀 업무 자동화 실무", 21), ("AI 활용 보고서 작성", 14), ("데이터 시각화 기초", 14), ("생성형 AI 업무 혁신", 7)]
COMPANIES = BASE_CLIENTS + ["한국전력공사", "국민건강보험공단", "서울시청", "현대모비스협력사", "중소기업진흥원"]
POS = ["사원", "주임", "대리", "과장", "차장", "부장"]
TEAMS = ["경영지원팀", "인사팀", "재무팀", "영업팀", "마케팅팀", "총무팀", "기획팀", "구매팀", "품질관리팀", "고객지원팀"]
students = []
names = unique_names(126)
for i, nm in enumerate(names, 1):
    course, hours = random.choices(COURSES, [0.45, 0.25, 0.18, 0.12])[0]
    start = {"엑셀 업무 자동화 실무": dt.date(2026, 11, 16), "AI 활용 보고서 작성": dt.date(2026, 11, 23),
             "데이터 시각화 기초": dt.date(2026, 11, 30), "생성형 AI 업무 혁신": dt.date(2026, 12, 7)}[course]
    end = start + dt.timedelta(days=4 if hours >= 14 else 0)
    attend = random.choices([100, 95, 90, 86, 80, 71, 64], [0.45, 0.15, 0.12, 0.1, 0.08, 0.06, 0.04])[0]
    score = random.randint(55, 100)
    done = "수료" if attend >= 80 and score >= 60 else "미수료"
    students.append([f"2026-{i:04d}", nm, random.choice(COMPANIES), random.choice(TEAMS), random.choice(POS),
                     course, start, end, hours, attend / 100, score, done,
                     f"{email_id(nm)}@{random.choice(['naver.com','gmail.com','daum.net','company.co.kr'])}",
                     phone_clean(), f"{random.randint(1000, 63999):05d}", address()])
students.sort(key=lambda r: (r[6], r[1]))
for i, r in enumerate(students, 1):
    r[0] = f"2026-{i:04d}"
wb = Workbook(); ws = wb.active; ws.title = "수강생명단"
ST_HDR = ["수강번호", "이름", "소속회사", "부서", "직급", "과정명", "교육시작일", "교육종료일", "이수시간",
          "출석률", "평가점수", "수료여부", "이메일", "휴대전화", "우편번호", "주소"]
write_table(ws, ST_HDR, students, numfmt={"교육시작일": "yyyy-mm-dd", "교육종료일": "yyyy-mm-dd", "출석률": "0%"})
wb.save(os.path.join(OUT, "수강생명단.xlsx"))

# ---------- 3. 직원 명단 (회의비용 미터기·온보딩용) ----------
ORG = {"경영지원팀": 10, "인사팀": 8, "재무팀": 9, "영업1팀": 16, "영업2팀": 14, "온라인팀": 12, "기업영업팀": 12,
       "공공영업팀": 8, "마케팅팀": 11, "개발팀": 15, "고객지원팀": 10}
SAL = {"사원": (3600, 4300), "주임": (4200, 4900), "대리": (4800, 5800), "과장": (5800, 7000),
       "차장": (6900, 8200), "부장": (8000, 9800), "팀장": (8500, 10500)}
emps = []
seq = 0
pool = unique_names(sum(ORG.values()))
for team, cnt in ORG.items():
    for k in range(cnt):
        seq += 1
        nm = pool.pop()
        pos = "팀장" if k == 0 else random.choices(["사원", "주임", "대리", "과장", "차장", "부장"], [0.3, 0.18, 0.22, 0.17, 0.09, 0.04])[0]
        yrs = {"사원": (0, 3), "주임": (2, 5), "대리": (3, 8), "과장": (6, 12), "차장": (10, 16), "부장": (14, 22), "팀장": (12, 22)}[pos]
        hire = dt.date(2026, 12, 1) - dt.timedelta(days=random.randint(yrs[0] * 365 + 30, yrs[1] * 365 + 300))
        if random.random() < 0.06:
            hire = dt.date(2026, 12, random.randint(1, 14)); pos = "사원"   # 이번 달 신규 입사자 (온보딩 대상)
        salary = random.randint(*SAL[pos]) * 10000 // 100000 * 100000
        emps.append([f"E{2000 + seq}", nm, team, pos, hire, salary,
                     f"{email_id(nm)}@ourcompany.co.kr", f"{random.randint(100, 899)}",
                     "재직" if random.random() > 0.03 else "휴직"])
wb = Workbook(); ws = wb.active; ws.title = "직원명단"
write_table(ws, ["사번", "이름", "부서", "직급", "입사일", "연봉(원)", "이메일", "내선번호", "재직상태"], emps,
            numfmt={"입사일": "yyyy-mm-dd", "연봉(원)": "#,##0"})
wb.save(os.path.join(OUT, "직원명단.xlsx"))

# ---------- 4. 계약 관리 ----------
CTYPES = [("유지보수 계약", (3000000, 36000000)), ("소프트웨어 라이선스", (2000000, 25000000)),
          ("사무기기 임대", (1200000, 9600000)), ("물류 위탁", (12000000, 80000000)),
          ("청소·시설관리 용역", (6000000, 30000000)), ("광고 대행", (10000000, 120000000)),
          ("컨설팅 용역", (15000000, 90000000)), ("보안 관제", (8000000, 40000000))]
contracts = []
TODAY = dt.date(2026, 12, 14)
for i in range(1, 116):
    ctype, (lo, hi) = random.choice(CTYPES)
    c = random.choice(CLIENTS)
    months = random.choice([6, 12, 12, 12, 24, 36])
    # 종료일 분포: 지난 계약 일부, 7일 이내, 30일 이내, 그 이후
    bucket = random.choices(["past", "d7", "d30", "d90", "later"], [0.1, 0.07, 0.13, 0.2, 0.5])[0]
    off = {"past": (-60, -1), "d7": (0, 7), "d30": (8, 30), "d90": (31, 90), "later": (91, 600)}[bucket]
    end = TODAY + dt.timedelta(days=random.randint(*off))
    start = end - dt.timedelta(days=int(months * 30.4)) + dt.timedelta(days=1)
    amt = random.randint(lo // 100000, hi // 100000) * 100000
    contracts.append([None, f"(주){c['base']}", ctype, f"{c['base']} {ctype}", random.choice(list(ORG)), name(),
                      start, end, months, amt, random.choice(["자동갱신", "재계약 협의", "만료 예정", "자동갱신"]),
                      c["contact"], c["phone"]])
contracts.sort(key=lambda r: r[6])
for i, r in enumerate(contracts, 1):
    r[0] = f"CT-{r[6].year}-{i:03d}"
wb = Workbook(); ws = wb.active; ws.title = "계약목록"
write_table(ws, ["계약번호", "거래처", "계약유형", "계약명", "관리부서", "관리담당자", "계약시작일", "계약종료일",
                 "계약기간(개월)", "계약금액(원)", "갱신조건", "거래처담당자", "거래처연락처"], contracts,
            numfmt={"계약시작일": "yyyy-mm-dd", "계약종료일": "yyyy-mm-dd", "계약금액(원)": "#,##0"})
wb.save(os.path.join(OUT, "계약관리대장.xlsx"))

# ---------- 5. 수료증 템플릿 (docx) ----------
doc = Document()
sec = doc.sections[0]
sec.orientation = WD_ORIENT.LANDSCAPE
sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
for m in ("left_margin", "right_margin"): setattr(sec, m, Cm(3))
sec.top_margin = sec.bottom_margin = Cm(2.2)
st = doc.styles["Normal"]; st.font.name = FONT; st.element.rPr.rFonts.set(
    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia", FONT)

def para(text, size, bold=False, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6, color=None):
    p = doc.add_paragraph(); p.alignment = align
    r = p.add_run(text); r.font.size = Pt(size); r.bold = bold; r.font.name = FONT
    r._element.rPr.rFonts.set("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia", FONT)
    if color: r.font.color.rgb = RGBColor.from_string(color)
    p.paragraph_format.space_after = Pt(space_after)
    return p

para("제 {{수강번호}} 호", 11, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=24)
para("수 료 증", 40, bold=True, space_after=30, color="1F3864")
para("성    명 : {{이름}}", 15, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
para("소    속 : {{소속회사}} {{부서}}", 15, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
para("과 정 명 : {{과정명}}", 15, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
para("교육기간 : {{교육시작일}} ~ {{교육종료일}} ({{이수시간}}시간)", 15, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=28)
para("위 사람은 본 기관에서 실시한 「{{과정명}}」 과정을\n성실히 이수하였기에 이 증서를 수여합니다.", 16, space_after=36)
para("{{발급일}}", 14, space_after=20)
para("○○ 교육센터 원장   (직인)", 18, bold=True)
doc.save(os.path.join(OUT, "수료증_템플릿.docx"))

# ---------- 6. 교육 안내문 템플릿 (docx) ----------
doc = Document()
st = doc.styles["Normal"]; st.font.name = FONT; st.element.rPr.rFonts.set(
    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia", FONT)
para("[교육 안내] {{과정명}}", 18, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=16)
for line in ["{{소속회사}} {{부서}} {{이름}} {{직급}}님, 안녕하세요.",
             "신청하신 「{{과정명}}」 교육 일정을 아래와 같이 안내드립니다.",
             "",
             "  • 교육기간 : {{교육시작일}} ~ {{교육종료일}}",
             "  • 교육시간 : 총 {{이수시간}}시간 (09:30 ~ 17:30)",
             "  • 장    소 : ○○ 교육센터 3층 실습실",
             "  • 준 비 물 : 개인 노트북(엑셀 설치), 충전기",
             "",
             "문의 사항은 회신 주시기 바랍니다. 감사합니다.",
             "○○ 교육센터 운영팀 드림"]:
    para(line, 11, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4)
doc.save(os.path.join(OUT, "교육안내문_템플릿.docx"))

print("jan", len(jan), "feb", len(feb), "mar", len(mar), "apr", len(apr),
      "students", len(students), "emps", len(emps), "contracts", len(contracts))
