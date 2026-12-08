import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import threading
import time
import random
import statistics
import calendar
import re
import requests
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
import os
import sys
from PIL import Image, ImageDraw

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_FILE = os.path.join(BASE_DIR, "flight_tracker.db")

# (도시명, 공항코드, 공항설명, 검색키워드/국가)
ALL_AIRPORTS = [
    # 국내
    ("서울", "SEL", "모든 공항", "국내 한국 서울 전체"),
    ("인천", "ICN", "인천국제공항", "국내 한국 서울 인천"),
    ("김포", "GMP", "김포국제공항", "국내 한국 서울 김포"),
    ("부산", "PUS", "김해국제공항", "국내 한국 부산 김해"),
    ("제주", "CJU", "제주국제공항", "국내 한국 제주도"),
    ("청주", "CJJ", "청주국제공항", "국내 한국 청주"),
    ("대구", "TAE", "대구국제공항", "국내 한국 대구"),
    ("광주", "KWJ", "광주공항", "국내 한국 광주"),
    ("여수", "RSU", "여수공항", "국내 한국 여수"),
    # 일본
    ("도쿄", "TYO", "모든 공항", "일본 도쿄 전체"),
    ("도쿄/나리타", "NRT", "나리타국제공항", "일본 도쿄 나리타"),
    ("도쿄/하네다", "HND", "하네다공항", "일본 도쿄 하네다"),
    ("오사카", "KIX", "간사이국제공항", "일본 오사카 간사이 교토"),
    ("후쿠오카", "FUK", "후쿠오카공항", "일본 후쿠오카 규슈"),
    ("삿포로", "CTS", "신치토세공항", "일본 삿포로 홋카이도 북해도"),
    ("오키나와", "OKA", "나하공항", "일본 오키나와 나하"),
    ("나고야", "NGO", "주부국제공항", "일본 나고야"),
    ("다카마쓰", "TAK", "다카마쓰공항", "일본 다카마쓰 우동"),
    ("구마모토", "KMJ", "구마모토공항", "일본 구마모토"),
    ("가고시마", "KOJ", "가고시마공항", "일본 가고시마 규슈"),
    ("마쓰야마", "MYJ", "마쓰야마공항", "일본 마쓰야마 시코쿠"),
    # 동남아 / 중화권
    ("다낭", "DAD", "다낭국제공항", "베트남 다낭 호이안"),
    ("나트랑", "CXR", "깜라인국제공항", "베트남 나트랑 냐짱 깜라인"),
    ("푸꾸옥", "PQC", "푸꾸옥국제공항", "베트남 푸꾸옥"),
    ("하노이", "HAN", "노이바이국제공항", "베트남 하노이"),
    ("호치민", "SGN", "탄손누트국제공항", "베트남 호치민 사이공"),
    ("방콕", "BKK", "수완나품공항", "태국 방콕"),
    ("치앙마이", "CNX", "치앙마이국제공항", "태국 치앙마이"),
    ("푸켓", "HKT", "푸켓국제공항", "태국 푸켓"),
    ("세부", "CEB", "막탄세부공항", "필리핀 세부"),
    ("보홀", "TAG", "팡라오국제공항", "필리핀 보홀 팡라오"),
    ("마닐라", "MNL", "니노이아키노공항", "필리핀 마닐라"),
    ("코타키나발루", "BKI", "코타키나발루공항", "말레이시아 코타키나발루"),
    ("쿠알라룸푸르", "KUL", "쿠알라룸푸르공항", "말레이시아 쿠알라룸푸르"),
    ("발리", "DPS", "응우라라이공항", "인도네시아 발리 덴파사르"),
    ("싱가포르", "SIN", "창이국제공항", "싱가포르 창이"),
    ("타이베이", "TPE", "타오위안공항", "대만 타이베이 타이완"),
    ("가오슝", "KHH", "가오슝국제공항", "대만 가오슝"),
    ("홍콩", "HKG", "홍콩국제공항", "홍콩"),
    ("마카오", "MFM", "마카오국제공항", "마카오"),
    # 스페인 & 남유럽
    ("바르셀로나", "BCN", "엘프라트공항", "스페인 바르셀로나 까딸루냐"),
    ("마드리드", "MAD", "바라하스국제공항", "스페인 마드리드"),
    ("세비야", "SVQ", "세비야공항", "스페인 세비야 안달루시아"),
    ("말라가", "AGP", "말라가공항", "스페인 말라가 코스타델솔"),
    ("발렌시아", "VLC", "발렌시아공항", "스페인 발렌시아"),
    ("마요르카", "PMI", "팔마데마요르카공항", "스페인 마요르카 팔마"),
    ("리스본", "LIS", "움베르투델가두공항", "포르투갈 리스본"),
    ("포르투", "OPO", "프란시스쿠사카르네이루공항", "포르투갈 포르투"),
    ("로마", "FCO", "피우미치노공항", "이탈리아 로마"),
    ("밀라노", "MXP", "말펜사공항", "이탈리아 밀라노"),
    ("베네치아", "VCE", "마르코폴로공항", "이탈리아 베네치아 베니스"),
    ("아테네", "ATH", "엘레프테리오스베니젤로스공항", "그리스 아테네"),
    ("자그레브", "ZAG", "자그레브공항", "크로아티아 자그레브"),
    ("두브로브니크", "DBV", "두브로브니크공항", "크로아티아 두브로브니크"),
    # 서유럽 & 중부유럽
    ("파리", "PAR", "모든 공항", "프랑스 파리 전체"),
    ("파리/샤를드골", "CDG", "샤를드골공항", "프랑스 파리 샤를드골"),
    ("니스", "NCE", "코트다쥐르공항", "프랑스 니스 남프랑스"),
    ("런던", "LON", "모든 공항", "영국 런던 전체"),
    ("런던/히드로", "LHR", "히드로공항", "영국 런던 히드로"),
    ("암스테르담", "AMS", "스키폴공항", "네덜란드 암스테르담"),
    ("브뤼셀", "BRU", "브뤼셀공항", "벨기에 브뤼셀"),
    ("더블린", "DUB", "더블린공항", "아일랜드 더블린"),
    ("프랑크푸르트", "FRA", "프랑크푸르트공항", "독일 프랑크푸르트"),
    ("뮌헨", "MUC", "뮌헨공항", "독일 뮌헨"),
    ("베를린", "BER", "브란덴부르크공항", "독일 베를린"),
    ("취리히", "ZRH", "취리히공항", "스위스 취리히 체르마트 인터라켄"),
    ("제네바", "GVA", "제네바공항", "스위스 제네바"),
    ("빈", "VIE", "빈국제공항", "오스트리아 빈 비엔나"),
    ("프라하", "PRG", "바츨라프하벨공항", "체코 프라하"),
    ("부다페스트", "BUD", "리스트페렌츠공항", "헝가리 부다페스트"),
    ("바르샤바", "WAW", "쇼팽공항", "폴란드 바르샤바"),
    # 북유럽 & 튀르키예
    ("헬싱키", "HEL", "반타국제공항", "핀란드 헬싱키"),
    ("코펜하겐", "CPH", "카스트럽공항", "덴마크 코펜하겐"),
    ("오슬로", "OSL", "가르데르모엔공항", "노르웨이 오슬로"),
    ("스톡홀름", "ARN", "알란다국제공항", "스웨덴 스톡홀름"),
    ("이스탄불", "IST", "이스탄불국제공항", "튀르키예 터키 이스탄불"),
    # 대양주 / 미주
    ("괌", "GUM", "앤토니오 B. 원 팻", "미국 대양주 괌"),
    ("사이판", "SPN", "사이판국제공항", "미국 대양주 사이판"),
    ("하와이", "HNL", "호놀룰루공항", "미국 하와이 호놀룰루 오아후"),
    ("시드니", "SYD", "킹스포드스미스공항", "호주 시드니"),
    ("멜버른", "MEL", "툴라마린공항", "호주 멜버른"),
    ("오클랜드", "AKL", "오클랜드국제공항", "뉴질랜드 오클랜드"),
    ("로스앤젤레스", "LAX", "LA국제공항", "미국 로스앤젤레스 엘에이"),
    ("뉴욕", "NYC", "모든 공항", "미국 뉴욕 전체"),
    ("샌프란시스코", "SFO", "샌프란시스코공항", "미국 샌프란시스코"),
    ("시애틀", "SEA", "터코마국제공항", "미국 시애틀"),
    ("밴쿠버", "YVR", "밴쿠버국제공항", "캐나다 밴쿠버"),
    ("토론토", "YYZ", "피어슨국제공항", "캐나다 토론토"),
]

FARE_TYPES = {
    "일반석": "Y",
    "프리미엄 일반석": "P",
    "비즈니스석": "C",
    "일등석": "F"
}

AIRLINE_OPTIONS = [
    "전체 항공사",
    "국적 대형사만 (대한항공/아시아나)",
    "대한항공",
    "아시아나항공",
    "진에어",
    "제주항공",
    "티웨이항공",
    "에어부산",
    "에어서울",
    "이스타항공"
]

KNOWN_AIRLINES = [
    "대한항공", "아시아나항공", "진에어", "제주항공", "티웨이항공",
    "에어부산", "에어서울", "이스타항공", "에어프레미아", "피치항공",
    "집에어", "일본항공", "전일본공수", "ANA", "JAL", "캐세이퍼시픽",
    "싱가포르항공", "타이항공", "베트남항공", "비엣젯항공", "필리핀항공",
    "세부퍼시픽", "중화항공", "에바항공", "스쿠트항공", "델타항공",
    "유나이티드항공", "아메리칸항공", "루프트한자", "스위스국제항공", "에어프랑스"
]

BG_PAGE = "#F4F6F9"
BG_CARD = "#FFFFFF"
NAVER_BLUE = "#1E6FF5"
NAVER_BLUE_DARK = "#1557C7"
NAVER_LIGHT_BLUE = "#EBF3FE"
RANGE_BG = "#DCEAFF"
BORDER_COLOR = "#E2E6EC"
TEXT_PRIMARY = "#111111"
TEXT_SECONDARY = "#666666"


class FlightTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("✈️ 스마트 항공권 특가 시세 분석기 v5.3")
        self.apply_custom_icon()
        self.root.geometry("1060x920")
        self.root.configure(bg=BG_PAGE)
        self.root.resizable(True, True)

        self.is_running = False
        self.worker_thread = None
        self.selected_campaign_id = None

        self.origin_info = {"name": "인천", "code": "ICN", "sub": "인천국제공항"}
        self.dest_info = {"name": "오키나와", "code": "OKA", "sub": "나하공항"}

        self.start_date_str = "20270803"
        self.end_date_str = "20270810"

        self.init_db()
        self.setup_styles()
        self.create_widgets()
        self.refresh_campaign_list(select_first=True)
        self.update_city_cards()
        self.update_date_card()
        self.on_trip_type_change()
        self.refresh_summary_table()

    # ==========================================
    # 1. 스타일 및 DB 초기화
    # ==========================================
        self.on_trip_type_change()
        self.refresh_summary_table()

    # ▼▼▼ 여기(`def setup_styles` 바로 위)에 ③번 코드를 통째로 붙여넣으세요 ▼▼▼
    def apply_custom_icon(self):
        """세련된 항공권 특가 감시 전용 멀티 해상도 .ico 생성 및 창/작업표시줄 적용"""
        icon_path = os.path.join(BASE_DIR, "flight_tracker.ico")
        try:
            if not os.path.exists(icon_path):
                size = 256
                img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
                draw = ImageDraw.Draw(img)

                # 1. 세련된 둥근 사각형(Squircle) 배경 (딥 코발트 블루)
                draw.rounded_rectangle(
                    [(12, 12), (size - 12, size - 12)],
                    radius=56,
                    fill="#165DFF"
                )

                # 2. 상단 은은한 하이라이트 레이어
                draw.rounded_rectangle(
                    [(16, 16), (size - 16, size // 2 + 20)],
                    radius=52,
                    fill="#266EFF"
                )

                # 3. 특가 레이더 스캔 링 (반투명 화이트 원형 궤도)
                draw.ellipse(
                    [(44, 44), (size - 44, size - 44)],
                    outline=(255, 255, 255, 75),
                    width=5
                )

                # 4. 우상단으로 상승하는 모던 항공기/비행 궤적 심볼 (화이트)
                plane_poly = [
                    (192, 64),   # 기수(코)
                    (62, 118),   # 좌측 날개 끝
                    (112, 138),  # 동체 좌측 허리
                    (104, 184),  # 꼬리 날개 하단
                    (134, 152),  # 동체 하단
                    (168, 178),  # 우측 날개 끝
                ]
                draw.polygon(plane_poly, fill="#FFFFFF")

                # 동체 명암 디테일
                wing_shadow = [
                    (192, 64),
                    (112, 138),
                    (104, 184),
                    (134, 152),
                ]
                draw.polygon(wing_shadow, fill="#DCE8FF")

                # 5. 우측 상단 특가 알림 포인트 뱃지 (에메랄드 민트)
                draw.ellipse(
                    [(182, 42), (214, 74)],
                    fill="#00D66B",
                    outline="#FFFFFF",
                    width=4
                )

                # Windows용 멀티 해상도 .ico 저장
                img.save(
                    icon_path,
                    format="ICO",
                    sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
                )

            self.root.iconbitmap(icon_path)
        except Exception:
            pass
    # ▲▲▲ 여기까지 붙여넣기 ▲▲▲

    # ==========================================
    # 1. 스타일 및 DB 초기화
    # ==========================================
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=BG_PAGE)
        style.configure("TLabel", background=BG_CARD, foreground=TEXT_PRIMARY, font=("맑은 고딕", 9))

        style.configure(
            "Custom.Treeview",
            background=BG_CARD,
            foreground=TEXT_PRIMARY,
            fieldbackground=BG_CARD,
            rowheight=30,
            borderwidth=0,
            font=("맑은 고딕", 9)
        )
        style.configure(
            "Custom.Treeview.Heading",
            background="#F8FAFC",
            foreground="#333333",
            relief="flat",
            font=("맑은 고딕", 9, "bold")
        )
        style.map("Custom.Treeview", background=[("selected", NAVER_LIGHT_BLUE)], foreground=[("selected", NAVER_BLUE)])
    
    def center_modal(self, modal, width, height):
        """팝업 창을 메인 프로그램 창 정중앙에 배치"""
        self.root.update_idletasks()
        parent_x = self.root.winfo_x()
        parent_y = self.root.winfo_y()
        parent_w = self.root.winfo_width()
        parent_h = self.root.winfo_height()

        x = max(0, parent_x + (parent_w - width) // 2)
        y = max(0, parent_y + (parent_h - height) // 2)
        modal.geometry(f"{width}x{height}+{x}+{y}")

    def init_db(self):
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS campaigns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_type TEXT,
                origin TEXT,
                destination TEXT,
                start_date TEXT,
                end_date TEXT,
                nights_list TEXT,
                weekdays_list TEXT,
                adults INTEGER,
                children INTEGER,
                fare_type TEXT,
                direct_only INTEGER,
                all_payment_only INTEGER,
                airline_filter TEXT,
                target_price INTEGER,
                drop_rate REAL,
                is_active INTEGER DEFAULT 1
            )
        """)
        cur.execute("PRAGMA table_info(campaigns)")
        cols = [info[1] for info in cur.fetchall()]
        if "is_active" not in cols:
            cur.execute("ALTER TABLE campaigns ADD COLUMN is_active INTEGER DEFAULT 1")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                campaign_id INTEGER,
                nights INTEGER,
                dep_date TEXT,
                ret_date TEXT,
                airline TEXT,
                pay_cond TEXT,
                price INTEGER,
                checked_at TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS alert_logs (
                campaign_id INTEGER,
                nights INTEGER,
                dep_date TEXT,
                last_alert_price INTEGER,
                last_alert_time TEXT,
                PRIMARY KEY (campaign_id, nights, dep_date)
            )
        """)
        conn.commit()
        conn.close()

    def save_setting(self, key, value):
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
        conn.commit()
        conn.close()

    def get_setting(self, key, default=""):
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cur.fetchone()
        conn.close()
        return row[0] if row else default

    # ==========================================
    # 2. 메인 GUI 화면 구성
    # ==========================================
    def create_widgets(self):
        header = tk.Frame(self.root, bg=NAVER_BLUE, height=58)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        title_box = tk.Frame(header, bg=NAVER_BLUE)
        title_box.pack(side=tk.LEFT, padx=24, pady=10)
        tk.Label(
            title_box, text="✈️ 스마트 항공권 특가 시세 분석기",
            bg=NAVER_BLUE, fg="white", font=("맑은 고딕", 14, "bold")
        ).pack(side=tk.LEFT)
        tk.Label(
            title_box, text="  다중 여행지 동시 감시 · 도시명 검색 · 카드할인 포함 최저가 포착",
            bg=NAVER_BLUE, fg="#D6E6FF", font=("맑은 고딕", 9)
        ).pack(side=tk.LEFT, pady=(3, 0))

        tk.Button(
            header, text="🔔 디스코드 알림 설정", command=self.open_webhook_modal,
            bg="#1557C7", fg="white", activebackground="#0F44A3", activeforeground="white",
            relief="flat", font=("맑은 고딕", 9, "bold"), padx=14, pady=6, cursor="hand2"
        ).pack(side=tk.RIGHT, padx=24)

        container = tk.Frame(self.root, bg=BG_PAGE)
        container.pack(fill=tk.BOTH, expand=True, padx=24, pady=12)

        # ==========================================
        # [카드 1] 항공권 검색 조건 입력 카드
        # ==========================================
        search_card = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        search_card.pack(fill=tk.X, pady=(0, 10))

        tab_bar = tk.Frame(search_card, bg=BG_CARD)
        tab_bar.pack(fill=tk.X, padx=20, pady=(10, 6))

        self.trip_type_var = tk.StringVar(value="RT")
        self.rt_tab_btn = tk.Button(
            tab_bar, text="왕복", command=lambda: self.select_trip_type("RT"),
            bg=BG_CARD, fg=NAVER_BLUE, relief="flat", font=("맑은 고딕", 11, "bold"), cursor="hand2", padx=12
        )
        self.rt_tab_btn.pack(side=tk.LEFT)

        self.ow_tab_btn = tk.Button(
            tab_bar, text="편도", command=lambda: self.select_trip_type("OW"),
            bg=BG_CARD, fg=TEXT_SECONDARY, relief="flat", font=("맑은 고딕", 11), cursor="hand2", padx=12
        )
        self.ow_tab_btn.pack(side=tk.LEFT, padx=(4, 0))

        right_opts = tk.Frame(tab_bar, bg=BG_CARD)
        right_opts.pack(side=tk.RIGHT)

        self.cycle_rest_var = tk.IntVar(value=5)
        self.rest_spinbox = ttk.Spinbox(right_opts, from_=1, to=60, textvariable=self.cycle_rest_var, width=3)
        self.rest_spinbox.pack(side=tk.RIGHT)
        tk.Label(right_opts, text="분", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8)).pack(side=tk.RIGHT, padx=(1, 0))

        self.use_rest_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            right_opts, text="사이클 휴식:", variable=self.use_rest_var, command=self.on_rest_toggle,
            bg=BG_CARD, fg=TEXT_SECONDARY, selectcolor=BG_CARD, activebackground=BG_CARD,
            font=("맑은 고딕", 8, "bold"), cursor="hand2"
        ).pack(side=tk.RIGHT, padx=(10, 0))

        self.direct_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            right_opts, text="직항만", variable=self.direct_var,
            bg=BG_CARD, fg=TEXT_PRIMARY, selectcolor=BG_CARD, activebackground=BG_CARD,
            font=("맑은 고딕", 9, "bold"), cursor="hand2"
        ).pack(side=tk.RIGHT, padx=(10, 0))

        self.fare_label_var = tk.StringVar(value="일반석")
        ttk.Combobox(
            right_opts, textvariable=self.fare_label_var,
            values=list(FARE_TYPES.keys()), state="readonly", width=12, font=("맑은 고딕", 9)
        ).pack(side=tk.RIGHT, padx=4)

        hero_row = tk.Frame(search_card, bg=BG_CARD)
        hero_row.pack(fill=tk.X, padx=20, pady=(2, 10))

        self.orig_box = tk.Frame(hero_row, bg="#F8FAFC", highlightbackground=BORDER_COLOR, highlightthickness=1, width=170, height=64, cursor="hand2")
        self.orig_box.pack(side=tk.LEFT)
        self.orig_box.pack_propagate(False)
        self.orig_name_lbl = tk.Label(self.orig_box, text="인천 ⌄", bg="#F8FAFC", fg=TEXT_PRIMARY, font=("맑은 고딕", 12, "bold"), cursor="hand2")
        self.orig_name_lbl.pack(anchor="w", padx=14, pady=(8, 0))
        self.orig_code_lbl = tk.Label(self.orig_box, text="ICN 인천국제공항", bg="#F8FAFC", fg=NAVER_BLUE, font=("맑은 고딕", 8, "bold"), cursor="hand2")
        self.orig_code_lbl.pack(anchor="w", padx=14, pady=(2, 0))
        for w in (self.orig_box, self.orig_name_lbl, self.orig_code_lbl):
            w.bind("<Button-1>", lambda e: self.open_city_picker("origin"))

        tk.Button(
            hero_row, text="⇄", command=self.swap_cities, bg=BG_CARD, fg=NAVER_BLUE,
            relief="solid", bd=1, font=("맑은 고딕", 11, "bold"), width=3, cursor="hand2"
        ).pack(side=tk.LEFT, padx=6)

        self.dest_box = tk.Frame(hero_row, bg="#F8FAFC", highlightbackground=BORDER_COLOR, highlightthickness=1, width=170, height=64, cursor="hand2")
        self.dest_box.pack(side=tk.LEFT)
        self.dest_box.pack_propagate(False)
        self.dest_name_lbl = tk.Label(self.dest_box, text="오키나와 ⌄", bg="#F8FAFC", fg=TEXT_PRIMARY, font=("맑은 고딕", 12, "bold"), cursor="hand2")
        self.dest_name_lbl.pack(anchor="w", padx=14, pady=(8, 0))
        self.dest_code_lbl = tk.Label(self.dest_box, text="OKA 나하공항", bg="#F8FAFC", fg=NAVER_BLUE, font=("맑은 고딕", 8, "bold"), cursor="hand2")
        self.dest_code_lbl.pack(anchor="w", padx=14, pady=(2, 0))
        for w in (self.dest_box, self.dest_name_lbl, self.dest_code_lbl):
            w.bind("<Button-1>", lambda e: self.open_city_picker("dest"))

        self.date_box = tk.Frame(hero_row, bg="#F8FAFC", highlightbackground=BORDER_COLOR, highlightthickness=1, width=245, height=64, cursor="hand2")
        self.date_box.pack(side=tk.LEFT, padx=(10, 0))
        self.date_box.pack_propagate(False)

        self.date_top_lbl = tk.Label(self.date_box, text="📅 출발 탐색 기간 (클릭하여 달력 열기)", bg="#F8FAFC", fg=TEXT_SECONDARY, font=("맑은 고딕", 8), cursor="hand2")
        self.date_top_lbl.pack(anchor="w", padx=12, pady=(8, 2))
        self.date_val_lbl = tk.Label(self.date_box, text="2027.08.03(화) ~ 08.10(화)", bg="#F8FAFC", fg=TEXT_PRIMARY, font=("맑은 고딕", 11, "bold"), cursor="hand2")
        self.date_val_lbl.pack(anchor="w", padx=12, pady=(1, 0))
        for w in (self.date_box, self.date_top_lbl, self.date_val_lbl):
            w.bind("<Button-1>", lambda e: self.open_calendar_picker())

        pax_box = tk.Frame(hero_row, bg="#F8FAFC", highlightbackground=BORDER_COLOR, highlightthickness=1, height=64)
        pax_box.pack(side=tk.LEFT, padx=(10, 0), fill=tk.Y)
        tk.Label(pax_box, text="👤 탑승 인원", bg="#F8FAFC", fg=TEXT_SECONDARY, font=("맑은 고딕", 8)).pack(anchor="w", padx=10, pady=(8, 2))
        p_inner = tk.Frame(pax_box, bg="#F8FAFC")
        p_inner.pack(padx=10)
        tk.Label(p_inner, text="성인", bg="#F8FAFC", font=("맑은 고딕", 9)).pack(side=tk.LEFT)
        self.adults_var = tk.IntVar(value=2)
        ttk.Spinbox(p_inner, from_=1, to=9, textvariable=self.adults_var, width=2).pack(side=tk.LEFT, padx=(2, 6))
        tk.Label(p_inner, text="소아", bg="#F8FAFC", font=("맑은 고딕", 9)).pack(side=tk.LEFT)
        self.children_var = tk.IntVar(value=0)
        ttk.Spinbox(p_inner, from_=0, to=9, textvariable=self.children_var, width=2).pack(side=tk.LEFT)

        tk.Button(
            hero_row, text="+ 새 조건 추가", command=self.on_add_campaign,
            bg=NAVER_BLUE, fg="white", activebackground=NAVER_BLUE_DARK, activeforeground="white",
            relief="flat", font=("맑은 고딕", 10, "bold"), width=11, cursor="hand2"
        ).pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))

        # 세부 필터
        tk.Frame(search_card, bg=BORDER_COLOR, height=1).pack(fill=tk.X, padx=20)
        sub_filter = tk.Frame(search_card, bg=BG_CARD)
        sub_filter.pack(fill=tk.X, padx=20, pady=10)

        f_row1 = tk.Frame(sub_filter, bg=BG_CARD)
        f_row1.pack(fill=tk.X, pady=(0, 6))

        tk.Label(f_row1, text="시즌 프리셋:", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 9, "bold")).pack(side=tk.LEFT)
        tk.Button(
            f_row1, text="☀️ 여름방학", command=self.set_summer_preset,
            bg=NAVER_LIGHT_BLUE, fg=NAVER_BLUE, relief="flat", font=("맑은 고딕", 8, "bold"), padx=8, pady=2, cursor="hand2"
        ).pack(side=tk.LEFT, padx=(6, 3))
        tk.Button(
            f_row1, text="❄️ 겨울방학", command=self.set_winter_preset,
            bg=NAVER_LIGHT_BLUE, fg=NAVER_BLUE, relief="flat", font=("맑은 고딕", 8, "bold"), padx=8, pady=2, cursor="hand2"
        ).pack(side=tk.LEFT, padx=(0, 3))
        tk.Button(
            f_row1, text="⚙️ 설정", command=self.open_preset_modal,
            bg="#F1F5F9", fg="#475569", relief="flat", font=("맑은 고딕", 8, "bold"), padx=6, pady=2, cursor="hand2"
        ).pack(side=tk.LEFT, padx=(0, 14))

        tk.Label(f_row1, text="체류 일정:", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 9, "bold")).pack(side=tk.LEFT)
        self.night_vars = {}
        self.night_widgets = []
        for n, label in [(2, "2박3일"), (3, "3박4일"), (4, "4박5일"), (5, "5박6일")]:
            var = tk.BooleanVar(value=True)
            self.night_vars[n] = var
            cb = tk.Checkbutton(
                f_row1, text=label, variable=var, bg=BG_CARD, fg=TEXT_PRIMARY,
                selectcolor=BG_CARD, activebackground=BG_CARD, font=("맑은 고딕", 9)
            )
            cb.pack(side=tk.LEFT, padx=3)
            self.night_widgets.append(cb)

        tk.Label(f_row1, text="직접입력(박):", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8)).pack(side=tk.LEFT, padx=(8, 2))
        self.custom_nights_var = tk.StringVar(value="")
        self.custom_nights_entry = tk.Entry(f_row1, textvariable=self.custom_nights_var, width=6, bg="#F8FAFC", relief="solid", bd=1, font=("맑은 고딕", 9))
        self.custom_nights_entry.pack(side=tk.LEFT)
        self.night_widgets.append(self.custom_nights_entry)

        f_row2 = tk.Frame(sub_filter, bg=BG_CARD)
        f_row2.pack(fill=tk.X)

        tk.Label(f_row2, text="항공사:", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 9, "bold")).pack(side=tk.LEFT)
        self.airline_var = tk.StringVar(value="전체 항공사")
        ttk.Combobox(
            f_row2, textvariable=self.airline_var, values=AIRLINE_OPTIONS,
            state="readonly", width=22, font=("맑은 고딕", 9)
        ).pack(side=tk.LEFT, padx=(4, 14))

        tk.Label(f_row2, text="요일:", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 9, "bold")).pack(side=tk.LEFT, padx=(0, 2))
        self.weekday_vars = {}
        for idx, d in enumerate(["월", "화", "수", "목", "금", "토", "일"]):
            var = tk.BooleanVar(value=True)
            self.weekday_vars[idx] = var
            tk.Checkbutton(
                f_row2, text=d, variable=var, bg=BG_CARD, fg=TEXT_PRIMARY,
                selectcolor=BG_CARD, activebackground=BG_CARD, font=("맑은 고딕", 8)
            ).pack(side=tk.LEFT, padx=0)

        tk.Label(f_row2, text=" | 목표가(원):", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 9, "bold")).pack(side=tk.LEFT, padx=(6, 0))
        self.target_price_var = tk.IntVar(value=350000)
        tk.Entry(
            f_row2, textvariable=self.target_price_var, width=8,
            bg="#F8FAFC", relief="solid", bd=1, font=("맑은 고딕", 9, "bold"), justify="right"
        ).pack(side=tk.LEFT, padx=(4, 8))

        tk.Label(f_row2, text="급락감지(%):", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 9, "bold")).pack(side=tk.LEFT)
        self.drop_rate_var = tk.IntVar(value=12)
        ttk.Spinbox(f_row2, from_=3, to=50, textvariable=self.drop_rate_var, width=3).pack(side=tk.LEFT, padx=3)

        # ==========================================
        # [카드 2] 등록된 감시 조건 목록 (다중 캠페인 관리)
        # ==========================================
        camp_card = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        camp_card.pack(fill=tk.X, pady=(0, 10))

        camp_hdr = tk.Frame(camp_card, bg=BG_CARD)
        camp_hdr.pack(fill=tk.X, padx=20, pady=(10, 6))
        tk.Label(camp_hdr, text="📋 등록된 감시 조건 목록", bg=BG_CARD, fg=TEXT_PRIMARY, font=("맑은 고딕", 10, "bold")).pack(side=tk.LEFT)
        tk.Label(camp_hdr, text="행 클릭 시 하단 시세표가 해당 노선 데이터로 전환됩니다", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8)).pack(side=tk.LEFT, padx=(10, 0))

        tk.Button(
            camp_hdr, text="🗑️ 선택 삭제", command=self.on_delete_campaign,
            bg="#FFF1F0", fg="#CF1322", relief="flat", font=("맑은 고딕", 8, "bold"), padx=10, pady=3, cursor="hand2"
        ).pack(side=tk.RIGHT, padx=(4, 0))

        tk.Button(
            camp_hdr, text="⏯ 감시 ON/OFF", command=self.on_toggle_campaign,
            bg="#F0F5FF", fg=NAVER_BLUE, relief="flat", font=("맑은 고딕", 8, "bold"), padx=10, pady=3, cursor="hand2"
        ).pack(side=tk.RIGHT, padx=(4, 0))

        tk.Button(
            camp_hdr, text="💾 선택 조건 수정 저장", command=self.on_update_campaign,
            bg="#F8FAFC", fg=TEXT_PRIMARY, relief="solid", bd=1, font=("맑은 고딕", 8, "bold"), padx=10, pady=2, cursor="hand2"
        ).pack(side=tk.RIGHT, padx=(4, 0))

        camp_cols = ("id", "status", "route", "dates", "nights", "airline", "target")
        self.camp_tree = ttk.Treeview(camp_card, columns=camp_cols, show="headings", height=3, style="Custom.Treeview")
        self.camp_tree.heading("id", text="ID")
        self.camp_tree.heading("status", text="상태")
        self.camp_tree.heading("route", text="구간 (인원)")
        self.camp_tree.heading("dates", text="출발 탐색 기간")
        self.camp_tree.heading("nights", text="체류 일정")
        self.camp_tree.heading("airline", text="항공사 필터")
        self.camp_tree.heading("target", text="목표가")

        self.camp_tree.column("id", width=40, anchor=tk.CENTER)
        self.camp_tree.column("status", width=85, anchor=tk.CENTER)
        self.camp_tree.column("route", width=185, anchor=tk.CENTER)
        self.camp_tree.column("dates", width=180, anchor=tk.CENTER)
        self.camp_tree.column("nights", width=130, anchor=tk.CENTER)
        self.camp_tree.column("airline", width=155, anchor=tk.CENTER)
        self.camp_tree.column("target", width=110, anchor=tk.E)
        self.camp_tree.pack(fill=tk.X, padx=20, pady=(0, 10))
        self.camp_tree.bind("<<TreeviewSelect>>", self.on_campaign_select)

        # ==========================================
        # [카드 3] 선택된 조건의 일정별 실시간 시세 비교 대시보드
        # ==========================================
        dash_card = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        dash_card.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        dash_header = tk.Frame(dash_card, bg=BG_CARD)
        dash_header.pack(fill=tk.X, padx=20, pady=(10, 6))
        self.dash_title_lbl = tk.Label(dash_header, text="📊 체류 일정별 실시간 시세 비교", bg=BG_CARD, fg=TEXT_PRIMARY, font=("맑은 고딕", 10, "bold"))
        self.dash_title_lbl.pack(side=tk.LEFT)
        tk.Label(dash_header, text="카드/실적 조건 포함 실제 최저가와 항공사 정보를 비교합니다", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8)).pack(side=tk.RIGHT)

        columns = ("nights", "samples", "median_price", "min_price", "airline", "best_dates")
        self.tree = ttk.Treeview(dash_card, columns=columns, show="headings", height=4, style="Custom.Treeview")
        self.tree.heading("nights", text="일정 구분")
        self.tree.heading("samples", text="누적 조회수")
        self.tree.heading("median_price", text="평소 시세(중앙값)")
        self.tree.heading("min_price", text="발견된 최저가")
        self.tree.heading("airline", text="최저가 항공사 (결제조건)")
        self.tree.heading("best_dates", text="최저가 날짜")

        self.tree.column("nights", width=95, anchor=tk.CENTER)
        self.tree.column("samples", width=80, anchor=tk.CENTER)
        self.tree.column("median_price", width=130, anchor=tk.E)
        self.tree.column("min_price", width=130, anchor=tk.E)
        self.tree.column("airline", width=215, anchor=tk.CENTER)
        self.tree.column("best_dates", width=185, anchor=tk.CENTER)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        # ==========================================
        # [카드 4] 하단 실행 제어 바 & 로그 카드
        # ==========================================
        bottom_card = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        bottom_card.pack(fill=tk.BOTH, expand=True)

        ctrl_bar = tk.Frame(bottom_card, bg=BG_CARD)
        ctrl_bar.pack(fill=tk.X, padx=20, pady=(10, 6))

        self.start_btn = tk.Button(
            ctrl_bar, text="▶ 전 일정 빠른 스캔 시작", command=self.start_monitoring,
            bg="#00C73C", fg="white", activebackground="#00A832", activeforeground="white",
            relief="flat", font=("맑은 고딕", 10, "bold"), padx=16, pady=5, cursor="hand2"
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.stop_btn = tk.Button(
            ctrl_bar, text="⏹ 중지", command=self.stop_monitoring,
            bg="#E2E6EC", fg="#555555", relief="flat", font=("맑은 고딕", 10, "bold"),
            padx=14, pady=5, state=tk.DISABLED, cursor="hand2"
        )
        self.stop_btn.pack(side=tk.LEFT, padx=(0, 16))

        self.status_label = tk.Label(ctrl_bar, text="● 대기 중", bg=BG_CARD, fg=NAVER_BLUE, font=("맑은 고딕", 9, "bold"))
        self.status_label.pack(side=tk.LEFT)

        tk.Button(
            ctrl_bar, text="🗑️ 로그 지우기", command=self.clear_logs,
            bg="#F1F5F9", fg="#475569", relief="flat", font=("맑은 고딕", 8, "bold"),
            padx=10, pady=4, cursor="hand2"
        ).pack(side=tk.RIGHT)

        self.log_text = tk.Text(
            bottom_card, height=6, state=tk.DISABLED,
            bg="#F8FAFC", fg="#333333", relief="flat", font=("Consolas", 9), padx=10, pady=6
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

    # ==========================================
    # 3. 도시명 검색 기반 공항 선택 팝업 (City Search Picker)
    # ==========================================
    def open_city_picker(self, target):
        modal = tk.Toplevel(self.root)
        modal.title("출발 도시/공항 선택" if target == "origin" else "도착 도시/공항 선택")
        self.center_modal(modal, 480, 540)
        modal.configure(bg=BG_CARD)
        modal.transient(self.root)
        modal.grab_set()

        top_box = tk.Frame(modal, bg=BG_CARD)
        top_box.pack(fill=tk.X, padx=20, pady=(18, 10))

        tk.Label(
            top_box, text="🔍 도시명, 국가명 또는 3자리 공항코드를 입력하세요 (예: 마드리드, 프라하, GRX)",
            bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8, "bold")
        ).pack(anchor="w", pady=(0, 6))

        search_var = tk.StringVar()
        entry = tk.Entry(top_box, textvariable=search_var, font=("맑은 고딕", 11), bg="#F8FAFC", relief="solid", bd=1)
        entry.pack(fill=tk.X, ipady=6)
        entry.focus_set()

        quick_frame = tk.Frame(modal, bg=BG_CARD)
        quick_frame.pack(fill=tk.X, padx=20, pady=(4, 8))
        tk.Label(quick_frame, text="인기:", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8, "bold")).pack(side=tk.LEFT, padx=(0, 4))

        quick_cities = [
            ("인천", "ICN", "인천국제공항"),
            ("오키나와", "OKA", "나하공항"),
            ("도쿄", "TYO", "모든 공항"),
            ("다낭", "DAD", "다낭국제공항"),
            ("푸꾸옥", "PQC", "푸꾸옥국제공항"),
            ("바르셀로나", "BCN", "엘프라트공항"),
            ("마드리드", "MAD", "바라하스국제공항"),
        ]
        for q_name, q_code, q_sub in quick_cities:
            tk.Button(
                quick_frame, text=q_name,
                command=lambda n=q_name, c=q_code, s=q_sub: (self.set_city(target, n, c, s), modal.destroy()),
                bg=NAVER_LIGHT_BLUE, fg=NAVER_BLUE, relief="flat", font=("맑은 고딕", 8, "bold"), padx=6, pady=2, cursor="hand2"
            ).pack(side=tk.LEFT, padx=2)

        list_frame = tk.Frame(modal, bg=BG_CARD)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(4, 10))

        cols = ("city", "airport", "code")
        city_tree = ttk.Treeview(list_frame, columns=cols, show="headings", height=12, style="Custom.Treeview")
        city_tree.heading("city", text="도시명")
        city_tree.heading("airport", text="공항 / 지역 정보")
        city_tree.heading("code", text="코드")

        city_tree.column("city", width=120, anchor=tk.W)
        city_tree.column("airport", width=220, anchor=tk.W)
        city_tree.column("code", width=70, anchor=tk.CENTER)
        city_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        sb = ttk.Scrollbar(list_frame, orient="vertical", command=city_tree.yview)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        city_tree.configure(yscrollcommand=sb.set)

        filtered_items = []

        def update_list(*args):
            kw = search_var.get().strip().lower()
            for item in city_tree.get_children():
                city_tree.delete(item)
            filtered_items.clear()

            for name, code, sub, tags in ALL_AIRPORTS:
                searchable = f"{name} {code} {sub} {tags}".lower()
                if not kw or kw in searchable:
                    filtered_items.append((name, code, sub))
                    city_tree.insert("", tk.END, values=(name, sub, code))

            children = city_tree.get_children()
            if children:
                city_tree.selection_set(children[0])

        def confirm_selection(event=None):
            sel = city_tree.selection()
            if sel and filtered_items:
                idx = city_tree.index(sel[0])
                name, code, sub = filtered_items[idx]
                self.set_city(target, name, code, sub)
                modal.destroy()
            else:
                raw = search_var.get().strip().upper()
                if len(raw) == 3 and raw.isalpha():
                    self.set_city(target, raw, raw, "직접 입력 공항코드")
                    modal.destroy()

        search_var.trace_add("write", update_list)
        entry.bind("<Return>", confirm_selection)
        city_tree.bind("<Double-1>", confirm_selection)
        city_tree.bind("<Return>", confirm_selection)

        tk.Button(
            modal, text="선택 완료", command=confirm_selection,
            bg=NAVER_BLUE, fg="white", relief="flat", font=("맑은 고딕", 10, "bold"), pady=8, cursor="hand2"
        ).pack(fill=tk.X, padx=20, pady=(0, 16))

        update_list()

    def set_city(self, target, name, code, sub):
        if target == "origin":
            self.origin_info = {"name": name, "code": code, "sub": sub}
        else:
            self.dest_info = {"name": name, "code": code, "sub": sub}
        self.update_city_cards()

    def update_city_cards(self):
        self.orig_name_lbl.config(text=f"{self.origin_info['name']} ⌄")
        self.orig_code_lbl.config(text=f"{self.origin_info['code']} {self.origin_info['sub']}")
        self.dest_name_lbl.config(text=f"{self.dest_info['name']} ⌄")
        self.dest_code_lbl.config(text=f"{self.dest_info['code']} {self.dest_info['sub']}")

    def swap_cities(self):
        self.origin_info, self.dest_info = self.dest_info, self.origin_info
        self.update_city_cards()

    # ==========================================
    # 4. 달력 팝업 & 방학 프리셋 커스텀 설정 모달 & 웹훅 모달
    # ==========================================
    def open_calendar_picker(self, target_callback=None, init_start=None, init_end=None):
        modal = tk.Toplevel(self.root)
        modal.title("기간 선택")
        self.center_modal(modal, 430, 480)
        modal.configure(bg=BG_CARD)
        modal.transient(self.root)
        modal.grab_set()

        s_init = init_start if init_start else self.start_date_str
        e_init = init_end if init_end else self.end_date_str

        sel_start = [datetime.strptime(s_init, "%Y%m%d")]
        sel_end = [datetime.strptime(e_init, "%Y%m%d")]
        step = [0]
        view_year = [sel_start[0].year]
        view_month = [sel_start[0].month]

        top_bar = tk.Frame(modal, bg=BG_CARD)
        top_bar.pack(fill=tk.X, padx=20, pady=(16, 12))

        start_tab = tk.Label(top_bar, text="", bg=NAVER_BLUE, fg="white", font=("맑은 고딕", 10, "bold"), pady=10)
        start_tab.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        end_tab = tk.Label(top_bar, text="", bg="#F8FAFC", fg=TEXT_PRIMARY, font=("맑은 고딕", 10, "bold"), pady=10, highlightbackground=BORDER_COLOR, highlightthickness=1)
        end_tab.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0))

        def update_tabs():
            wd_names = ["월", "화", "수", "목", "금", "토", "일"]
            s_txt = f"📅 {sel_start[0].strftime('%Y.%m.%d')}.{wd_names[sel_start[0].weekday()]} 시작"
            e_txt = f"📅 {sel_end[0].strftime('%Y.%m.%d')}.{wd_names[sel_end[0].weekday()]} 종료" if sel_end[0] else "종료일 선택"
            start_tab.config(text=s_txt)
            end_tab.config(text=e_txt)
            if step[0] == 0:
                start_tab.config(bg=NAVER_BLUE, fg="white")
                end_tab.config(bg="#F8FAFC", fg=TEXT_PRIMARY)
            else:
                start_tab.config(bg="#F8FAFC", fg=TEXT_PRIMARY)
                end_tab.config(bg=NAVER_BLUE, fg="white")

        nav_bar = tk.Frame(modal, bg=BG_CARD)
        nav_bar.pack(fill=tk.X, padx=20, pady=(4, 8))
        month_lbl = tk.Label(nav_bar, text="", bg=BG_CARD, fg=TEXT_PRIMARY, font=("맑은 고딕", 13, "bold"))

        cal_grid = tk.Frame(modal, bg=BG_CARD)
        cal_grid.pack(fill=tk.BOTH, expand=True, padx=20)

        def on_day_click(dt):
            if step[0] == 0:
                sel_start[0] = dt
                sel_end[0] = None
                step[0] = 1
            else:
                if dt < sel_start[0]:
                    sel_end[0] = sel_start[0]
                    sel_start[0] = dt
                else:
                    sel_end[0] = dt
                step[0] = 0
            update_tabs()
            render_calendar()

        def render_calendar():
            for w in cal_grid.winfo_children():
                w.destroy()

            y, m = view_year[0], view_month[0]
            month_lbl.config(text=f"{y}.{m:02d}.")

            days_hdr = ["일", "월", "화", "수", "목", "금", "토"]
            for c, d_name in enumerate(days_hdr):
                fg_c = "#E53935" if c == 0 else ("#1E6FF5" if c == 6 else TEXT_SECONDARY)
                tk.Label(cal_grid, text=d_name, bg=BG_CARD, fg=fg_c, font=("맑은 고딕", 9, "bold"), width=5).grid(row=0, column=c, pady=4)

            cal = calendar.Calendar(firstweekday=6)
            month_days = cal.monthdayscalendar(y, m)

            for r, week in enumerate(month_days, start=1):
                for c, day in enumerate(week):
                    if day == 0:
                        tk.Label(cal_grid, text="", bg=BG_CARD, width=5, height=2).grid(row=r, column=c)
                        continue

                    curr_dt = datetime(y, m, day)
                    bg_c = BG_CARD
                    fg_c = "#E53935" if c == 0 else ("#1E6FF5" if c == 6 else TEXT_PRIMARY)

                    if sel_start[0] and curr_dt == sel_start[0]:
                        bg_c = NAVER_BLUE
                        fg_c = "white"
                    elif sel_end[0] and curr_dt == sel_end[0]:
                        bg_c = NAVER_BLUE
                        fg_c = "white"
                    elif sel_start[0] and sel_end[0] and sel_start[0] < curr_dt < sel_end[0]:
                        bg_c = RANGE_BG
                        fg_c = NAVER_BLUE

                    btn = tk.Button(
                        cal_grid, text=str(day), command=lambda d=curr_dt: on_day_click(d),
                        bg=bg_c, fg=fg_c, relief="flat", font=("맑은 고딕", 10, "bold"),
                        width=5, height=2, cursor="hand2"
                    )
                    btn.grid(row=r, column=c, padx=1, pady=1)

        def prev_month():
            if view_month[0] == 1:
                view_month[0] = 12
                view_year[0] -= 1
            else:
                view_month[0] -= 1
            render_calendar()

        def next_month():
            if view_month[0] == 12:
                view_month[0] = 1
                view_year[0] += 1
            else:
                view_month[0] += 1
            render_calendar()

        tk.Button(nav_bar, text="◀ 이전달", command=prev_month, bg="#F8FAFC", relief="flat", font=("맑은 고딕", 9), cursor="hand2").pack(side=tk.LEFT)
        month_lbl.pack(side=tk.LEFT, expand=True)
        tk.Button(nav_bar, text="다음달 ▶", command=next_month, bg="#F8FAFC", relief="flat", font=("맑은 고딕", 9), cursor="hand2").pack(side=tk.RIGHT)

        def confirm_dates():
            if not sel_end[0]:
                sel_end[0] = sel_start[0]
            s_out = sel_start[0].strftime("%Y%m%d")
            e_out = sel_end[0].strftime("%Y%m%d")
            if target_callback:
                target_callback(s_out, e_out)
            else:
                self.start_date_str = s_out
                self.end_date_str = e_out
                self.update_date_card()
            modal.destroy()

        tk.Button(
            modal, text="선택 기간 적용 완료", command=confirm_dates,
            bg=NAVER_BLUE, fg="white", relief="flat", font=("맑은 고딕", 10, "bold"), pady=8, cursor="hand2"
        ).pack(fill=tk.X, padx=20, pady=(8, 16))

        update_tabs()
        render_calendar()

    def get_default_summer_dates(self):
        year = datetime.now().year
        if datetime.now().month > 8:
            year += 1
        s_def = f"{year}0720"
        e_def = f"{year}0820"
        return self.get_setting("preset_summer_start", s_def), self.get_setting("preset_summer_end", e_def)

    def get_default_winter_dates(self):
        year = datetime.now().year + 1
        s_def = f"{year}0102"
        e_def = f"{year}0225"
        return self.get_setting("preset_winter_start", s_def), self.get_setting("preset_winter_end", e_def)

    def set_summer_preset(self):
        s_dt, e_dt = self.get_default_summer_dates()
        self.start_date_str = s_dt
        self.end_date_str = e_dt
        self.update_date_card()
        self.log(f"☀️ 여름방학 프리셋 적용 ({s_dt} ~ {e_dt})")

    def set_winter_preset(self):
        s_dt, e_dt = self.get_default_winter_dates()
        self.start_date_str = s_dt
        self.end_date_str = e_dt
        self.update_date_card()
        self.log(f"❄️ 겨울방학 프리셋 적용 ({s_dt} ~ {e_dt})")

    def open_preset_modal(self):
        modal = tk.Toplevel(self.root)
        modal.title("시즌 프리셋 날짜 설정")
        self.center_modal(modal, 460, 280)
        modal.configure(bg=BG_CARD)
        modal.transient(self.root)
        modal.grab_set()

        box = tk.Frame(modal, bg=BG_CARD)
        box.pack(fill=tk.BOTH, expand=True, padx=24, pady=18)

        tk.Label(box, text="📅 방학 시즌 프리셋 기간 설정", bg=BG_CARD, fg=TEXT_PRIMARY, font=("맑은 고딕", 11, "bold")).pack(anchor="w")
        tk.Label(box, text="학사일정에 맞게 시작일과 종료일을 달력으로 선택해 저장하세요.", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8)).pack(anchor="w", pady=(2, 14))

        sum_s, sum_e = self.get_default_summer_dates()
        win_s, win_e = self.get_default_winter_dates()

        sum_s_var = tk.StringVar(value=sum_s)
        sum_e_var = tk.StringVar(value=sum_e)
        win_s_var = tk.StringVar(value=win_s)
        win_e_var = tk.StringVar(value=win_e)

        r1 = tk.Frame(box, bg="#F8FAFC", highlightbackground=BORDER_COLOR, highlightthickness=1)
        r1.pack(fill=tk.X, pady=(0, 10), ipady=6)
        tk.Label(r1, text="☀️ 여름방학", bg="#F8FAFC", fg=NAVER_BLUE, font=("맑은 고딕", 9, "bold"), width=10).pack(side=tk.LEFT, padx=8)
        tk.Entry(r1, textvariable=sum_s_var, width=10, justify="center", font=("맑은 고딕", 9)).pack(side=tk.LEFT)
        tk.Label(r1, text=" ~ ", bg="#F8FAFC").pack(side=tk.LEFT)
        tk.Entry(r1, textvariable=sum_e_var, width=10, justify="center", font=("맑은 고딕", 9)).pack(side=tk.LEFT)

        def pick_summer():
            self.open_calendar_picker(
                target_callback=lambda s, e: (sum_s_var.set(s), sum_e_var.set(e)),
                init_start=sum_s_var.get(),
                init_end=sum_e_var.get()
            )

        tk.Button(r1, text="📅 달력선택", command=pick_summer, bg=NAVER_LIGHT_BLUE, fg=NAVER_BLUE, relief="flat", font=("맑은 고딕", 8, "bold"), padx=8, pady=3, cursor="hand2").pack(side=tk.RIGHT, padx=10)

        r2 = tk.Frame(box, bg="#F8FAFC", highlightbackground=BORDER_COLOR, highlightthickness=1)
        r2.pack(fill=tk.X, pady=(0, 16), ipady=6)
        tk.Label(r2, text="❄️ 겨울방학", bg="#F8FAFC", fg=NAVER_BLUE, font=("맑은 고딕", 9, "bold"), width=10).pack(side=tk.LEFT, padx=8)
        tk.Entry(r2, textvariable=win_s_var, width=10, justify="center", font=("맑은 고딕", 9)).pack(side=tk.LEFT)
        tk.Label(r2, text=" ~ ", bg="#F8FAFC").pack(side=tk.LEFT)
        tk.Entry(r2, textvariable=win_e_var, width=10, justify="center", font=("맑은 고딕", 9)).pack(side=tk.LEFT)

        def pick_winter():
            self.open_calendar_picker(
                target_callback=lambda s, e: (win_s_var.set(s), win_e_var.set(e)),
                init_start=win_s_var.get(),
                init_end=win_e_var.get()
            )

        tk.Button(r2, text="📅 달력선택", command=pick_winter, bg=NAVER_LIGHT_BLUE, fg=NAVER_BLUE, relief="flat", font=("맑은 고딕", 8, "bold"), padx=8, pady=3, cursor="hand2").pack(side=tk.RIGHT, padx=10)

        def save_presets():
            try:
                for d_str in [sum_s_var.get(), sum_e_var.get(), win_s_var.get(), win_e_var.get()]:
                    datetime.strptime(d_str.strip(), "%Y%m%d")
            except ValueError:
                messagebox.showerror("형식 오류", "날짜는 YYYYMMDD 형식(예: 20270720)이어야 합니다.", parent=modal)
                return

            self.save_setting("preset_summer_start", sum_s_var.get().strip())
            self.save_setting("preset_summer_end", sum_e_var.get().strip())
            self.save_setting("preset_winter_start", win_s_var.get().strip())
            self.save_setting("preset_winter_end", win_e_var.get().strip())
            self.log(f"⚙️ 방학 프리셋 저장 완료 (여름: {sum_s_var.get()}~{sum_e_var.get()} / 겨울: {win_s_var.get()}~{win_e_var.get()})")
            modal.destroy()

        tk.Button(box, text="프리셋 설정 저장", command=save_presets, bg=NAVER_BLUE, fg="white", relief="flat", font=("맑은 고딕", 10, "bold"), pady=8, cursor="hand2").pack(fill=tk.X)

    def update_date_card(self):
        wd_names = ["월", "화", "수", "목", "금", "토", "일"]
        s_dt = datetime.strptime(self.start_date_str, "%Y%m%d")
        e_dt = datetime.strptime(self.end_date_str, "%Y%m%d")
        s_str = f"{s_dt.strftime('%Y.%m.%d')}({wd_names[s_dt.weekday()]})"
        e_str = f"{e_dt.strftime('%m.%d')}({wd_names[e_dt.weekday()]})"
        self.date_val_lbl.config(text=f"{s_str} ~ {e_str}")

    def open_webhook_modal(self):
        modal = tk.Toplevel(self.root)
        modal.title("디스코드 웹훅 알림 연동")
        self.center_modal(modal, 500, 200)
        modal.configure(bg=BG_CARD)
        modal.transient(self.root)
        modal.grab_set()

        box = tk.Frame(modal, bg=BG_CARD)
        box.pack(fill=tk.BOTH, expand=True, padx=24, pady=20)

        tk.Label(box, text="디스코드 채널 웹훅(Webhook) URL", bg=BG_CARD, fg=TEXT_PRIMARY, font=("맑은 고딕", 10, "bold")).pack(anchor="w")
        tk.Label(box, text="특가 포착 시 아래 주소로 실시간 알림 카드가 발송됩니다.", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8)).pack(anchor="w", pady=(2, 10))

        url_var = tk.StringVar(value=self.get_setting("discord_webhook", ""))
        tk.Entry(box, textvariable=url_var, bg="#F8FAFC", relief="solid", bd=1, font=("맑은 고딕", 9)).pack(fill=tk.X, ipady=6, pady=(0, 14))

        btn_row = tk.Frame(box, bg=BG_CARD)
        btn_row.pack(fill=tk.X)

        def save_only():
            self.save_setting("discord_webhook", url_var.get().strip())
            self.log("🔔 디스코드 웹훅 주소가 저장되었습니다.")
            modal.destroy()

        def test_send():
            u = url_var.get().strip()
            if not u:
                messagebox.showwarning("경고", "웹훅 URL을 입력해 주세요.", parent=modal)
                return
            self.save_setting("discord_webhook", u)
            if self.send_discord_alert("✅ 항공권 시세 분석기 연동 테스트", "디스코드 알림 연동이 정상적으로 완료되었습니다!", color=3066993):
                messagebox.showinfo("성공", "디스코드로 테스트 메시지를 발송했습니다!", parent=modal)
            else:
                messagebox.showerror("실패", "발송에 실패했습니다. 웹훅 URL을 확인해 주세요.", parent=modal)

        tk.Button(btn_row, text="테스트 발송", command=test_send, bg=NAVER_LIGHT_BLUE, fg=NAVER_BLUE, relief="flat", font=("맑은 고딕", 9, "bold"), padx=12, pady=6, cursor="hand2").pack(side=tk.LEFT)
        tk.Button(btn_row, text="저장 후 닫기", command=save_only, bg=NAVER_BLUE, fg="white", relief="flat", font=("맑은 고딕", 9, "bold"), padx=14, pady=6, cursor="hand2").pack(side=tk.RIGHT)

    # ==========================================
    # 5. 다중 캠페인 관리 & 로그 제어
    # ==========================================
    def on_rest_toggle(self):
        state = tk.NORMAL if self.use_rest_var.get() else tk.DISABLED
        self.rest_spinbox.config(state=state)

    def clear_logs(self):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state=tk.DISABLED)

    def select_trip_type(self, t_type):
        self.trip_type_var.set(t_type)
        if t_type == "RT":
            self.rt_tab_btn.config(fg=NAVER_BLUE, font=("맑은 고딕", 11, "bold"))
            self.ow_tab_btn.config(fg=TEXT_SECONDARY, font=("맑은 고딕", 11))
        else:
            self.ow_tab_btn.config(fg=NAVER_BLUE, font=("맑은 고딕", 11, "bold"))
            self.rt_tab_btn.config(fg=TEXT_SECONDARY, font=("맑은 고딕", 11))
        self.on_trip_type_change()

    def on_trip_type_change(self):
        is_rt = (self.trip_type_var.get() == "RT")
        state = tk.NORMAL if is_rt else tk.DISABLED
        for w in self.night_widgets:
            w.config(state=state)

    def log(self, msg):
        now_str = datetime.now().strftime("%H:%M:%S")
        full_msg = f"[{now_str}] {msg}\n"

        def _append():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, full_msg)
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)

        self.root.after(0, _append)

    def get_selected_nights(self):
        if self.trip_type_var.get() == "OW":
            return [0]
        nights = [n for n, var in self.night_vars.items() if var.get()]
        custom = self.custom_nights_var.get().strip()
        if custom:
            for part in custom.split(","):
                p = part.strip()
                if p.isdigit() and int(p) >= 1:
                    nights.append(int(p))
        return sorted(list(set(nights)))

    def get_selected_weekdays(self):
        return [idx for idx, var in self.weekday_vars.items() if var.get()]

    def validate_form_inputs(self):
        trip_type = self.trip_type_var.get()
        nights = self.get_selected_nights()
        weekdays = self.get_selected_weekdays()

        if trip_type == "RT" and not nights:
            messagebox.showwarning("경고", "왕복 선택 시 최소 1개 이상의 체류 기간(박 수)을 선택해 주세요.")
            return None
        if not weekdays:
            messagebox.showwarning("경고", "최소 1개 이상의 출발 요일을 선택해 주세요.")
            return None

        orig_str = f"{self.origin_info['name']}|{self.origin_info['code']}|{self.origin_info['sub']}"
        dest_str = f"{self.dest_info['name']}|{self.dest_info['code']}|{self.dest_info['sub']}"
        fare_code = FARE_TYPES.get(self.fare_label_var.get(), "Y")

        return {
            "trip_type": trip_type,
            "orig_str": orig_str,
            "dest_str": dest_str,
            "start_date": self.start_date_str,
            "end_date": self.end_date_str,
            "nights_list": ",".join(map(str, nights)),
            "weekdays_list": ",".join(map(str, weekdays)),
            "adults": self.adults_var.get(),
            "children": self.children_var.get(),
            "fare_code": fare_code,
            "direct_only": 1 if self.direct_var.get() else 0,
            "airline_filter": self.airline_var.get(),
            "target_price": self.target_price_var.get(),
            "drop_rate": self.drop_rate_var.get() / 100.0
        }

    def on_add_campaign(self):
        data = self.validate_form_inputs()
        if not data:
            return

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO campaigns (
                trip_type, origin, destination, start_date, end_date, nights_list, weekdays_list,
                adults, children, fare_type, direct_only, all_payment_only, airline_filter,
                target_price, drop_rate, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, (
            data["trip_type"], data["orig_str"], data["dest_str"],
            data["start_date"], data["end_date"],
            data["nights_list"], data["weekdays_list"],
            data["adults"], data["children"], data["fare_code"],
            data["direct_only"], 0,
            data["airline_filter"], data["target_price"], data["drop_rate"]
        ))
        new_id = cur.lastrowid
        conn.commit()
        conn.close()

        self.selected_campaign_id = new_id
        self.log(f"➕ 새 감시 조건 추가 완료 (#{new_id}): {self.origin_info['name']}→{self.dest_info['name']} ({self.start_date_str}~{self.end_date_str})")
        self.refresh_campaign_list(select_id=new_id)
        self.refresh_summary_table()

    def on_update_campaign(self):
        if not self.selected_campaign_id:
            messagebox.showinfo("안내", "목록에서 수정할 조건을 먼저 선택해 주세요.")
            return
        data = self.validate_form_inputs()
        if not data:
            return

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("""
            UPDATE campaigns SET
                trip_type=?, origin=?, destination=?, start_date=?, end_date=?,
                nights_list=?, weekdays_list=?, adults=?, children=?, fare_type=?,
                direct_only=?, airline_filter=?, target_price=?, drop_rate=?
            WHERE id=?
        """, (
            data["trip_type"], data["orig_str"], data["dest_str"],
            data["start_date"], data["end_date"],
            data["nights_list"], data["weekdays_list"],
            data["adults"], data["children"], data["fare_code"],
            data["direct_only"], data["airline_filter"],
            data["target_price"], data["drop_rate"],
            self.selected_campaign_id
        ))
        conn.commit()
        conn.close()

        self.log(f"💾 조건 #{self.selected_campaign_id} 수정 저장 완료 (기존 누적 시세 유지)")
        self.refresh_campaign_list(select_id=self.selected_campaign_id)
        self.refresh_summary_table()

    def on_toggle_campaign(self):
        if not self.selected_campaign_id:
            messagebox.showinfo("안내", "목록에서 상태를 변경할 조건을 선택해 주세요.")
            return

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT is_active FROM campaigns WHERE id=?", (self.selected_campaign_id,))
        row = cur.fetchone()
        if row:
            new_state = 0 if row[0] else 1
            cur.execute("UPDATE campaigns SET is_active=? WHERE id=?", (new_state, self.selected_campaign_id))
            conn.commit()
            state_txt = "🟢 감시중(ON)" if new_state else "⏸️ 일시제외(OFF)"
            self.log(f"⏯ 조건 #{self.selected_campaign_id} 상태 변경 ➔ {state_txt}")
        conn.close()
        self.refresh_campaign_list(select_id=self.selected_campaign_id)

    def on_delete_campaign(self):
        if not self.selected_campaign_id:
            messagebox.showinfo("안내", "목록에서 삭제할 조건을 선택해 주세요.")
            return

        if not messagebox.askyesno("삭제 확인", f"조건 #{self.selected_campaign_id}과(와) 누적된 시세 데이터를 삭제하시겠습니까?"):
            return

        target_id = self.selected_campaign_id
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("DELETE FROM campaigns WHERE id=?", (target_id,))
        cur.execute("DELETE FROM price_history WHERE campaign_id=?", (target_id,))
        cur.execute("DELETE FROM alert_logs WHERE campaign_id=?", (target_id,))
        conn.commit()
        conn.close()

        self.selected_campaign_id = None
        self.log(f"🗑️ 감시 조건 #{target_id} 삭제 완료")
        self.refresh_campaign_list(select_first=True)
        self.refresh_summary_table()

    def refresh_campaign_list(self, select_first=False, select_id=None):
        for item in self.camp_tree.get_children():
            self.camp_tree.delete(item)

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT id, trip_type, origin, destination, start_date, end_date, nights_list, adults, children, airline_filter, target_price, is_active FROM campaigns ORDER BY id ASC")
        rows = cur.fetchall()
        conn.close()

        target_iid = None
        for r in rows:
            cid, t_type, orig_s, dest_s, s_dt, e_dt, n_list, ad, ch, al_f, t_p, active = r
            o_name = orig_s.split("|")[0]
            d_name = dest_s.split("|")[0]
            status_txt = "🟢 감시중" if active else "⏸️ 제외됨"
            pax_txt = f"성인{ad}" + (f"·소아{ch}" if ch > 0 else "")
            route_txt = f"{o_name} → {d_name} ({pax_txt})"
            date_txt = f"{s_dt[2:4]}.{s_dt[4:6]}.{s_dt[6:]} ~ {e_dt[4:6]}.{e_dt[6:]}"
            nights_txt = "편도" if t_type == "OW" else f"{n_list.replace(',', '/')}박"

            iid = self.camp_tree.insert("", tk.END, values=(
                cid, status_txt, route_txt, date_txt, nights_txt, al_f, f"{t_p:,}원"
            ))
            if select_id == cid or (select_first and target_iid is None):
                target_iid = iid
                self.selected_campaign_id = cid

        if target_iid:
            self.camp_tree.selection_set(target_iid)
            self.load_campaign_into_form(self.selected_campaign_id)

    def on_campaign_select(self, event):
        sel = self.camp_tree.selection()
        if not sel:
            return
        vals = self.camp_tree.item(sel[0], "values")
        cid = int(vals[0])
        self.selected_campaign_id = cid
        self.load_campaign_into_form(cid)
        self.refresh_summary_table()

    def load_campaign_into_form(self, cid):
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT * FROM campaigns WHERE id=?", (cid,))
        row = cur.fetchone()
        conn.close()
        if not row:
            return

        _, trip_type, orig_str, dest_str, s_date, e_date, n_list, w_list, adults, children, fare_code, direct, _, airline_f, t_price, d_rate, _ = row
        self.select_trip_type(trip_type)

        if "|" in orig_str:
            n, c, s = orig_str.split("|")
            self.origin_info = {"name": n, "code": c, "sub": s}
        if "|" in dest_str:
            n, c, s = dest_str.split("|")
            self.dest_info = {"name": n, "code": c, "sub": s}

        self.update_city_cards()
        self.start_date_str = s_date
        self.end_date_str = e_date
        self.update_date_card()

        self.adults_var.set(adults)
        self.children_var.set(children)
        self.direct_var.set(bool(direct))
        self.airline_var.set(airline_f)
        self.target_price_var.set(t_price)
        self.drop_rate_var.set(int(d_rate * 100))

        for label, code in FARE_TYPES.items():
            if code == fare_code:
                self.fare_label_var.set(label)
                break

        if trip_type == "RT":
            saved_nights = [int(x) for x in n_list.split(",") if x]
            custom_list = []
            for n in self.night_vars:
                self.night_vars[n].set(n in saved_nights)
            for n in saved_nights:
                if n not in self.night_vars:
                    custom_list.append(str(n))
            self.custom_nights_var.set(", ".join(custom_list))

        saved_wd = [int(x) for x in w_list.split(",") if x]
        for idx in self.weekday_vars:
            self.weekday_vars[idx].set(idx in saved_wd)

    # ==========================================
    # 6. 대시보드 & 정밀 파싱 크롤링 엔진
    # ==========================================
    def refresh_summary_table(self):
        def _update():
            for item in self.tree.get_children():
                self.tree.delete(item)

            if not self.selected_campaign_id:
                self.dash_title_lbl.config(text="📊 체류 일정별 실시간 시세 비교 (조건을 추가하거나 선택해 주세요)")
                return

            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            cur.execute("SELECT id, trip_type, origin, destination, nights_list FROM campaigns WHERE id=?", (self.selected_campaign_id,))
            camp = cur.fetchone()
            if not camp:
                conn.close()
                return

            camp_id, trip_type, orig_s, dest_s, nights_list = camp
            o_name = orig_s.split("|")[0]
            d_name = dest_s.split("|")[0]
            self.dash_title_lbl.config(text=f"📊 [조건 #{camp_id}: {o_name} → {d_name}] 체류 일정별 실시간 시세 비교")

            nights = [int(x) for x in nights_list.split(",") if x]

            for n in nights:
                label = "편도 항공권" if trip_type == "OW" else f"{n}박 {n+1}일"
                cur.execute("""
                    SELECT price, dep_date, ret_date, airline, pay_cond
                    FROM price_history WHERE campaign_id = ? AND nights = ?
                """, (camp_id, n))
                rows = cur.fetchall()
                if not rows:
                    self.tree.insert("", tk.END, values=(label, "0회", "스캔 대기 중", "-", "-", "-"))
                else:
                    prices = [r[0] for r in rows]
                    median_p = int(statistics.median(prices))
                    min_row = min(rows, key=lambda x: x[0])
                    date_str = min_row[1] if trip_type == "OW" else f"{min_row[1]} ~ {min_row[2]}"
                    airline_info = f"{min_row[3]} ({min_row[4]})"
                    self.tree.insert("", tk.END, values=(
                        label, f"{len(rows)}회", f"{median_p:,}원",
                        f"{min_row[0]:,}원", airline_info, date_str
                    ))
            conn.close()

        self.root.after(0, _update)

    @staticmethod
    def format_naver_loc(code):
        city_codes = {"SEL", "TYO", "OSA", "BKK", "SIN", "HKG", "OKA", "PAR", "LON", "NYC"}
        loc_type = "city" if code.upper() in city_codes else "airport"
        return f"{code.upper()}:{loc_type}"

    def build_search_tasks(self, campaign):
        camp_id, trip_type, orig_str, dest_str, s_date, e_date, n_list, w_list, adults, children, fare_code, direct, _, airline_f, t_price, d_rate, _ = campaign
        orig_parts = orig_str.split("|")
        dest_parts = dest_str.split("|")
        origin_name, origin_code = orig_parts[0], orig_parts[1]
        dest_name, dest_code = dest_parts[0], dest_parts[1]

        orig_loc = self.format_naver_loc(origin_code)
        dest_loc = self.format_naver_loc(dest_code)

        start_dt = datetime.strptime(s_date, "%Y%m%d")
        end_dt = datetime.strptime(e_date, "%Y%m%d")
        nights = [int(x) for x in n_list.split(",") if x]
        weekdays = [int(x) for x in w_list.split(",") if x]

        tasks = []
        curr = start_dt
        while curr <= end_dt:
            if curr.weekday() in weekdays:
                dep_str = curr.strftime("%Y%m%d")
                direct_param = "&isDirect=true" if direct else ""

                if trip_type == "OW":
                    url = (
                        f"https://flight.naver.com/flights/international/"
                        f"{orig_loc}-{dest_loc}-{dep_str}"
                        f"?adult={adults}&child={children}&infant=0&fareType={fare_code}{direct_param}"
                    )
                    tasks.append({
                        "campaign_id": camp_id, "trip_type": "OW",
                        "origin": f"{origin_name}({origin_code})", "dest": f"{dest_name}({dest_code})",
                        "nights": 0, "dep_date": dep_str, "ret_date": "",
                        "url": url, "airline_filter": airline_f,
                        "target_price": t_price, "drop_rate": d_rate
                    })
                else:
                    for n in nights:
                        ret_dt = curr + timedelta(days=n)
                        ret_str = ret_dt.strftime("%Y%m%d")
                        url = (
                            f"https://flight.naver.com/flights/international/"
                            f"{orig_loc}-{dest_loc}-{dep_str}/{dest_loc}-{orig_loc}-{ret_str}"
                            f"?adult={adults}&child={children}&infant=0&fareType={fare_code}{direct_param}"
                        )
                        tasks.append({
                            "campaign_id": camp_id, "trip_type": "RT",
                            "origin": f"{origin_name}({origin_code})", "dest": f"{dest_name}({dest_code})",
                            "nights": n, "dep_date": dep_str, "ret_date": ret_str,
                            "url": url, "airline_filter": airline_f,
                            "target_price": t_price, "drop_rate": d_rate
                        })
            curr += timedelta(days=1)
        return tasks

    def match_airline_filter(self, detected_airline, filter_opt):
        if filter_opt == "전체 항공사":
            return True
        if filter_opt == "국적 대형사만 (대한항공/아시아나)":
            return any(k in detected_airline for k in ["대한항공", "아시아나"])
        return filter_opt in detected_airline

    def parse_page_flight(self, page, url, airline_filter="전체 항공사"):
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=35000)
            try:
                page.wait_for_selector("i[class*='item_num'], b[class*='item_num']", timeout=12000)
                page.wait_for_timeout(1500)
            except Exception:
                page.wait_for_timeout(8000)

            price_els = page.locator("i[class*='item_num'], b[class*='item_num']")
            count = price_els.count()

            candidates = []
            for i in range(min(count, 35)):
                el = price_els.nth(i)
                raw_num = el.inner_text().replace(",", "").strip()
                if not raw_num.isdigit():
                    continue
                price_val = int(raw_num)
                if price_val < 30000:
                    continue

                valid_card_text = ""
                for depth in range(4, 13):
                    try:
                        txt = el.locator(f"xpath=ancestor::div[{depth}]").inner_text()
                        if ("직항" in txt or "경유" in txt) and ("시간" in txt or "분" in txt):
                            if len(re.findall(r"\d{1,3}(?:,\d{3})+\s*원", txt)) <= 4:
                                valid_card_text = txt
                                break
                    except Exception:
                        continue

                if not valid_card_text:
                    continue

                has_perf = "이용실적" in valid_card_text
                pay_cond = "일반결제"
                for cond_kw in ["삼성 iD", "KB국민카드", "삼성카드", "현대카드", "신한카드", "롯데카드", "우리카드", "하나카드", "NH농협카드", "네이버페이", "모든 결제수단"]:
                    if cond_kw in valid_card_text:
                        pay_cond = f"{cond_kw}·실적조건" if has_perf else cond_kw
                        break
                if pay_cond == "일반결제" and has_perf:
                    pay_cond = "카드실적조건"

                detected_airline = "기타 항공사"
                for al in KNOWN_AIRLINES:
                    if al in valid_card_text:
                        detected_airline = al
                        break

                if not self.match_airline_filter(detected_airline, airline_filter):
                    continue

                candidates.append({
                    "price": price_val,
                    "airline": detected_airline,
                    "pay_cond": pay_cond
                })

            if not candidates:
                return None

            return min(candidates, key=lambda x: x["price"])

        except Exception as e:
            self.log(f"⚠️ 조회 중 오류: {e}")
            return None

    def send_discord_alert(self, title, description, color=16711680):
        webhook_url = self.get_setting("discord_webhook", "").strip()
        if not webhook_url:
            return False
        payload = {
            "embeds": [{
                "title": title,
                "description": description,
                "color": color,
                "footer": {"text": f"항공권 특가 분석기 v5.3 | {datetime.now().strftime('%Y-%m-%d %H:%M')}"}
            }]
        }
        try:
            res = requests.post(webhook_url, json=payload, timeout=10)
            return res.status_code in [200, 204]
        except Exception:
            return False

    def evaluate_and_alert(self, task, flight_info):
        current_price = flight_info["price"]
        airline = flight_info["airline"]
        pay_cond = flight_info["pay_cond"]

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()

        cur.execute("""
            SELECT price FROM price_history
            WHERE campaign_id = ? AND nights = ? AND dep_date = ?
            ORDER BY id DESC LIMIT 1
        """, (task["campaign_id"], task["nights"], task["dep_date"]))
        last_same_date_row = cur.fetchone()

        cur.execute("""
            SELECT price FROM price_history
            WHERE campaign_id = ? AND nights = ?
        """, (task["campaign_id"], task["nights"]))
        past_prices = [r[0] for r in cur.fetchall()]

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            INSERT INTO price_history (campaign_id, nights, dep_date, ret_date, airline, pay_cond, price, checked_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (task["campaign_id"], task["nights"], task["dep_date"], task["ret_date"], airline, pay_cond, current_price, now_str))
        conn.commit()

        reasons = []
        sched_label = "편도" if task["trip_type"] == "OW" else f"{task['nights']}박 {task['nights']+1}일"

        # 1. 희망 목표가 이하 도달
        if current_price <= task["target_price"]:
            reasons.append(f"🎯 희망 목표가({task['target_price']:,}원) 이하 도달!")

        # 2. 직전 동일 날짜 조회가 대비 급락
        if last_same_date_row:
            prev_price = last_same_date_row[0]
            if current_price <= prev_price * (1 - task["drop_rate"]):
                sudden_pct = ((prev_price - current_price) / prev_price) * 100
                reasons.append(f"⚡ 직전 조회가({prev_price:,}원) 대비 **-{sudden_pct:.1f}% 급락 특가!**")

        # 3. 역대 최저가 갱신 (초기 스캔 도배 방지: 최소 15회 누적 & 기존 최저가 대비 15,000원 이상 하락 시에만)
        if len(past_prices) >= 15:
            all_time_low = min(past_prices)
            if current_price <= all_time_low - 15000:
                diff = all_time_low - current_price
                reasons.append(f"🏆 {sched_label} 역대 최저가 대폭 갱신! (기존 최저 대비 -{diff:,}원)")

        # 4. 평소 시세(중앙값) 대비 급락 (최소 10회 이상 시세 데이터 확보 후 판별)
        if len(past_prices) >= 10:
            median_price = statistics.median(past_prices)
            if current_price <= median_price * (1 - task["drop_rate"]):
                drop_pct = ((median_price - current_price) / median_price) * 100
                reasons.append(f"📉 {sched_label} 평소 시세({int(median_price):,}원) 대비 **-{drop_pct:.1f}% 하락!**")

        if reasons:
            cur.execute("""
                SELECT last_alert_price, last_alert_time FROM alert_logs
                WHERE campaign_id = ? AND nights = ? AND dep_date = ?
            """, (task["campaign_id"], task["nights"], task["dep_date"]))
            alert_row = cur.fetchone()

            should_send = False
            if not alert_row:
                should_send = True
            else:
                last_p, last_t = alert_row
                last_dt = datetime.strptime(last_t, "%Y-%m-%d %H:%M:%S")
                # 이전 알림가보다 10,000원 이상 더 싸졌거나, 24시간(86400초)이 지났을 때만 재알림
                if current_price <= last_p - 10000 or (datetime.now() - last_dt).total_seconds() >= 86400:
                    should_send = True

            if should_send:
                date_info = f"`{task['dep_date']}` (편도)" if task["trip_type"] == "OW" else f"`{task['dep_date']}` ~ `{task['ret_date']}` ({sched_label})"
                title = f"🚨 [{task['origin']} → {task['dest']}] {sched_label} 특가 포착!"
                desc = (
                    f"• **일정:** {date_info}\n"
                    f"• **항공사 / 결제조건:** **{airline}** (`{pay_cond}`)\n"
                    f"• **현재 최저가:** **{current_price:,}원**\n"
                    f"• **포착 사유:** {' / '.join(reasons)}\n\n"
                    f"👉 [네이버 항공권에서 바로 확인하기]({task['url']})"
                )
                if self.send_discord_alert(title, desc):
                    self.log(f"📨 디스코드 특가 알림 발송! ({airline}, {current_price:,}원)")
                    cur.execute("""
                        REPLACE INTO alert_logs (campaign_id, nights, dep_date, last_alert_price, last_alert_time)
                        VALUES (?, ?, ?, ?, ?)
                    """, (task["campaign_id"], task["nights"], task["dep_date"], current_price, now_str))
                    conn.commit()

        conn.close()
        if task["campaign_id"] == self.selected_campaign_id:
            self.refresh_summary_table()

    def monitoring_loop(self):
        cycle_num = 0
        while self.is_running:
            cycle_num += 1
            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            cur.execute("SELECT * FROM campaigns WHERE is_active = 1 ORDER BY id ASC")
            active_campaigns = cur.fetchall()
            conn.close()

            if not active_campaigns:
                self.log("⚠️ 활성화된 감시 조건이 없습니다. 조건을 추가하거나 ON 상태로 켜주세요.")
                self.stop_monitoring()
                break

            all_tasks = []
            for camp in active_campaigns:
                all_tasks.extend(self.build_search_tasks(camp))

            if not all_tasks:
                self.log("⚠️ 선택한 날짜와 요일에 해당하는 검색 조합이 없습니다.")
                self.stop_monitoring()
                break

            self.log(f"🔄 [사이클 #{cycle_num}] 활성 조건 {len(active_campaigns)}개 / 총 {len(all_tasks)}개 조합 연속 스캔 시작...")

            with sync_playwright() as p:
                browser = p.chromium.launch(
                    channel="chrome",
                    headless=True,
                    args=["--disable-blink-features=AutomationControlled"]
                )
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                    viewport={"width": 1920, "height": 1080},
                    locale="ko-KR"
                )
                page = context.new_page()
                Stealth().apply_stealth_sync(page)

                try:
                    for idx, task in enumerate(all_tasks, 1):
                        if not self.is_running:
                            break

                        tag = "편도" if task["trip_type"] == "OW" else f"{task['nights']}박"
                        route_short = f"{task['origin'].split('(')[0]}→{task['dest'].split('(')[0]}"
                        self.root.after(0, lambda i=idx, t=len(all_tasks), r=route_short, d=task['dep_date'], tg=tag, c=cycle_num: self.status_label.config(
                            text=f"● 사이클 #{c} ({i}/{t}) - {r} {d}({tg})", fg="#00A832"
                        ))

                        result = self.parse_page_flight(page, task["url"], airline_filter=task["airline_filter"])
                        if result:
                            self.log(f"✅ [#{task['campaign_id']} {route_short} | {task['dep_date']} {tag}] {result['airline']} | {result['price']:,}원 ({result['pay_cond']})")
                            self.evaluate_and_alert(task, result)
                        else:
                            self.log(f"❌ [#{task['campaign_id']} {route_short} | {task['dep_date']} {tag}] 조건 일치 항공권 없음")

                        if not self.is_running:
                            break

                        if idx < len(all_tasks):
                            time.sleep(random.uniform(4.0, 7.0))
                finally:
                    browser.close()

            if not self.is_running:
                break

            if self.use_rest_var.get():
                rest_min = max(1, self.cycle_rest_var.get())
                rest_sec = rest_min * 60 + random.randint(0, 20)
                self.log(f"✨ [사이클 #{cycle_num}] 전 일정 스캔 완료! {rest_min}분 휴식 후 다음 사이클을 시작합니다.")
                self.root.after(0, lambda m=rest_min, c=cycle_num: self.status_label.config(
                    text=f"● 사이클 #{c} 완료 ({m}분 휴식 중)", fg=NAVER_BLUE
                ))

                for _ in range(rest_sec):
                    if not self.is_running:
                        break
                    time.sleep(1)
            else:
                self.log(f"✨ [사이클 #{cycle_num}] 전 일정 스캔 완료! 휴식 없이 즉시 다음 사이클을 시작합니다.")
                time.sleep(2)

    def start_monitoring(self):
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM campaigns")
        cnt = cur.fetchone()[0]
        conn.close()
        if cnt == 0:
            self.on_add_campaign()

        self.is_running = True
        self.start_btn.config(state=tk.DISABLED, bg="#E2E6EC", fg="#888888")
        self.stop_btn.config(state=tk.NORMAL, bg="#FF4D4F", fg="white")
        self.status_label.config(text="● 다중 조건 스캔 시작...", fg="#00A832")
        self.log("🚀 다중 감시 조건 고속 스캔 모드를 시작합니다.")

        self.worker_thread = threading.Thread(target=self.monitoring_loop, daemon=True)
        self.worker_thread.start()

    def stop_monitoring(self):
        self.is_running = False
        self.root.after(0, lambda: self.start_btn.config(state=tk.NORMAL, bg="#00C73C", fg="white"))
        self.root.after(0, lambda: self.stop_btn.config(state=tk.DISABLED, bg="#E2E6EC", fg="#555555"))
        self.root.after(0, lambda: self.status_label.config(text="● 중지됨", fg="#FF4D4F"))
        self.log("⏹ 감시가 중지되었습니다.")


if __name__ == "__main__":
    root = tk.Tk()
    app = FlightTrackerApp(root)
    root.mainloop()