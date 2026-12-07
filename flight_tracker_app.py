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

DB_FILE = "flight_tracker.db"

DOMESTIC_CITIES = [
    ("서울", "SEL", "모든 공항"),
    ("인천", "ICN", "인천국제공항"),
    ("김포", "GMP", "김포국제공항"),
    ("부산", "PUS", "김해국제공항"),
    ("제주", "CJU", "제주국제공항"),
    ("청주", "CJJ", "청주국제공항"),
    ("대구", "TAE", "대구국제공항"),
    ("광주", "KWJ", "광주공항"),
    ("여수", "RSU", "여수공항"),
]

INTERNATIONAL_CITIES = [
    ("도쿄", "TYO", "모든 공항"),
    ("도쿄/나리타", "NRT", "나리타국제공항"),
    ("도쿄/하네다", "HND", "하네다공항"),
    ("오사카", "KIX", "간사이국제공항"),
    ("후쿠오카", "FUK", "후쿠오카공항"),
    ("삿포로", "CTS", "신치토세공항"),
    ("오키나와", "OKA", "나하공항"),
    ("다낭", "DAD", "다낭국제공항"),
    ("나트랑", "CXR", "깜라인국제공항"),
    ("방콕", "BKK", "수완나품공항"),
    ("치앙마이", "CNX", "치앙마이국제공항"),
    ("세부", "CEB", "막탄세부공항"),
    ("발리", "DPS", "응우라라이공항"),
    ("싱가포르", "SIN", "창이국제공항"),
    ("타이베이", "TPE", "타오위안공항"),
    ("홍콩", "HKG", "홍콩국제공항"),
    ("괌", "GUM", "앤토니오 B. 원 팻"),
    ("하와이", "HNL", "호놀룰루공항"),
    ("로스앤젤레스", "LAX", "LA국제공항"),
    ("파리", "CDG", "샤를드골공항"),
    ("런던", "LHR", "히드로공항"),
    ("취리히", "ZRH", "취리히공항"),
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
        self.root.title("✈️ 스마트 항공권 특가 시세 분석기 v4.0")
        self.root.geometry("1040x860")
        self.root.configure(bg=BG_PAGE)
        self.root.resizable(True, True)

        self.is_running = False
        self.worker_thread = None

        self.origin_info = {"name": "인천", "code": "ICN", "sub": "인천국제공항"}
        self.dest_info = {"name": "오키나와", "code": "OKA", "sub": "나하공항"}

        self.start_date_str = "20270803"
        self.end_date_str = "20270810"

        self.init_db()
        self.setup_styles()
        self.create_widgets()
        self.load_saved_settings()
        self.update_city_cards()
        self.update_date_card()
        self.on_trip_type_change()
        self.refresh_summary_table()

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
            rowheight=32,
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
                drop_rate REAL
            )
        """)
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
        header = tk.Frame(self.root, bg=NAVER_BLUE, height=62)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        title_box = tk.Frame(header, bg=NAVER_BLUE)
        title_box.pack(side=tk.LEFT, padx=24, pady=12)
        tk.Label(
            title_box, text="✈️ 스마트 항공권 특가 시세 분석기",
            bg=NAVER_BLUE, fg="white", font=("맑은 고딕", 14, "bold")
        ).pack(side=tk.LEFT)
        tk.Label(
            title_box, text="  전 일정 빠른 스캔 · 카드할인/실적조건 포함 최저가 포착",
            bg=NAVER_BLUE, fg="#D6E6FF", font=("맑은 고딕", 9)
        ).pack(side=tk.LEFT, pady=(3, 0))

        tk.Button(
            header, text="🔔 디스코드 알림 설정", command=self.open_webhook_modal,
            bg="#1557C7", fg="white", activebackground="#0F44A3", activeforeground="white",
            relief="flat", font=("맑은 고딕", 9, "bold"), padx=14, pady=6, cursor="hand2"
        ).pack(side=tk.RIGHT, padx=24)

        container = tk.Frame(self.root, bg=BG_PAGE)
        container.pack(fill=tk.BOTH, expand=True, padx=24, pady=16)

        # ==========================================
        # [카드 1] 항공권 검색 조건 설정 카드
        # ==========================================
        search_card = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        search_card.pack(fill=tk.X, pady=(0, 14))

        tab_bar = tk.Frame(search_card, bg=BG_CARD)
        tab_bar.pack(fill=tk.X, padx=20, pady=(14, 8))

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

        tk.Label(right_opts, text="사이클 휴식(분):", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8, "bold")).pack(side=tk.RIGHT, padx=(10, 2))
        self.cycle_rest_var = tk.IntVar(value=5)
        ttk.Spinbox(right_opts, from_=1, to=60, textvariable=self.cycle_rest_var, width=3).pack(side=tk.RIGHT)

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

        # 출발지 <-> 도착지 + 달력 날짜 카드 + 인원 + 조건 적용 버튼
        hero_row = tk.Frame(search_card, bg=BG_CARD)
        hero_row.pack(fill=tk.X, padx=20, pady=(4, 14))

        self.orig_box = tk.Frame(hero_row, bg="#F8FAFC", highlightbackground=BORDER_COLOR, highlightthickness=1, width=175, height=68, cursor="hand2")
        self.orig_box.pack(side=tk.LEFT)
        self.orig_box.pack_propagate(False)
        self.orig_name_lbl = tk.Label(self.orig_box, text="인천 ⌄", bg="#F8FAFC", fg=TEXT_PRIMARY, font=("맑은 고딕", 13, "bold"), cursor="hand2")
        self.orig_name_lbl.pack(anchor="w", padx=14, pady=(10, 0))
        self.orig_code_lbl = tk.Label(self.orig_box, text="ICN 인천국제공항", bg="#F8FAFC", fg=NAVER_BLUE, font=("맑은 고딕", 8, "bold"), cursor="hand2")
        self.orig_code_lbl.pack(anchor="w", padx=14, pady=(2, 0))
        for w in (self.orig_box, self.orig_name_lbl, self.orig_code_lbl):
            w.bind("<Button-1>", lambda e: self.open_city_picker("origin"))

        tk.Button(
            hero_row, text="⇄", command=self.swap_cities, bg=BG_CARD, fg=NAVER_BLUE,
            relief="solid", bd=1, font=("맑은 고딕", 11, "bold"), width=3, cursor="hand2"
        ).pack(side=tk.LEFT, padx=6)

        self.dest_box = tk.Frame(hero_row, bg="#F8FAFC", highlightbackground=BORDER_COLOR, highlightthickness=1, width=175, height=68, cursor="hand2")
        self.dest_box.pack(side=tk.LEFT)
        self.dest_box.pack_propagate(False)
        self.dest_name_lbl = tk.Label(self.dest_box, text="오키나와 ⌄", bg="#F8FAFC", fg=TEXT_PRIMARY, font=("맑은 고딕", 13, "bold"), cursor="hand2")
        self.dest_name_lbl.pack(anchor="w", padx=14, pady=(10, 0))
        self.dest_code_lbl = tk.Label(self.dest_box, text="OKA 나하공항", bg="#F8FAFC", fg=NAVER_BLUE, font=("맑은 고딕", 8, "bold"), cursor="hand2")
        self.dest_code_lbl.pack(anchor="w", padx=14, pady=(2, 0))
        for w in (self.dest_box, self.dest_name_lbl, self.dest_code_lbl):
            w.bind("<Button-1>", lambda e: self.open_city_picker("dest"))

        self.date_box = tk.Frame(hero_row, bg="#F8FAFC", highlightbackground=BORDER_COLOR, highlightthickness=1, width=255, height=68, cursor="hand2")
        self.date_box.pack(side=tk.LEFT, padx=(10, 0))
        self.date_box.pack_propagate(False)

        self.date_top_lbl = tk.Label(self.date_box, text="📅 출발 탐색 기간 (클릭하여 달력 열기)", bg="#F8FAFC", fg=TEXT_SECONDARY, font=("맑은 고딕", 8), cursor="hand2")
        self.date_top_lbl.pack(anchor="w", padx=12, pady=(9, 2))
        self.date_val_lbl = tk.Label(self.date_box, text="2027.08.03(화) ~ 08.10(화)", bg="#F8FAFC", fg=TEXT_PRIMARY, font=("맑은 고딕", 11, "bold"), cursor="hand2")
        self.date_val_lbl.pack(anchor="w", padx=12, pady=(1, 0))
        for w in (self.date_box, self.date_top_lbl, self.date_val_lbl):
            w.bind("<Button-1>", lambda e: self.open_calendar_picker())

        pax_box = tk.Frame(hero_row, bg="#F8FAFC", highlightbackground=BORDER_COLOR, highlightthickness=1, height=68)
        pax_box.pack(side=tk.LEFT, padx=(10, 0), fill=tk.Y)
        tk.Label(pax_box, text="👤 탑승 인원", bg="#F8FAFC", fg=TEXT_SECONDARY, font=("맑은 고딕", 8)).pack(anchor="w", padx=10, pady=(9, 2))
        p_inner = tk.Frame(pax_box, bg="#F8FAFC")
        p_inner.pack(padx=10)
        tk.Label(p_inner, text="성인", bg="#F8FAFC", font=("맑은 고딕", 9)).pack(side=tk.LEFT)
        self.adults_var = tk.IntVar(value=2)
        ttk.Spinbox(p_inner, from_=1, to=9, textvariable=self.adults_var, width=2).pack(side=tk.LEFT, padx=(2, 6))
        tk.Label(p_inner, text="소아", bg="#F8FAFC", font=("맑은 고딕", 9)).pack(side=tk.LEFT)
        self.children_var = tk.IntVar(value=0)
        ttk.Spinbox(p_inner, from_=0, to=9, textvariable=self.children_var, width=2).pack(side=tk.LEFT)

        tk.Button(
            hero_row, text="조건 적용", command=self.on_save_campaign,
            bg=NAVER_BLUE, fg="white", activebackground=NAVER_BLUE_DARK, activeforeground="white",
            relief="flat", font=("맑은 고딕", 11, "bold"), width=9, cursor="hand2"
        ).pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))

        # 세부 필터
        tk.Frame(search_card, bg=BORDER_COLOR, height=1).pack(fill=tk.X, padx=20)
        sub_filter = tk.Frame(search_card, bg=BG_CARD)
        sub_filter.pack(fill=tk.X, padx=20, pady=12)

        f_row1 = tk.Frame(sub_filter, bg=BG_CARD)
        f_row1.pack(fill=tk.X, pady=(0, 8))

        tk.Label(f_row1, text="시즌 빠른선택:", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 9, "bold")).pack(side=tk.LEFT)
        tk.Button(
            f_row1, text="☀️ 여름방학", command=self.set_summer_preset,
            bg=NAVER_LIGHT_BLUE, fg=NAVER_BLUE, relief="flat", font=("맑은 고딕", 8, "bold"), padx=8, pady=2, cursor="hand2"
        ).pack(side=tk.LEFT, padx=(6, 4))
        tk.Button(
            f_row1, text="❄️ 겨울방학", command=self.set_winter_preset,
            bg=NAVER_LIGHT_BLUE, fg=NAVER_BLUE, relief="flat", font=("맑은 고딕", 8, "bold"), padx=8, pady=2, cursor="hand2"
        ).pack(side=tk.LEFT, padx=(0, 16))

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
        # [카드 2] 일정별 실시간 시세 비교 대시보드
        # ==========================================
        dash_card = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        dash_card.pack(fill=tk.BOTH, expand=True, pady=(0, 14))

        dash_header = tk.Frame(dash_card, bg=BG_CARD)
        dash_header.pack(fill=tk.X, padx=20, pady=(12, 6))
        tk.Label(dash_header, text="📊 체류 일정별 실시간 시세 비교", bg=BG_CARD, fg=TEXT_PRIMARY, font=("맑은 고딕", 11, "bold")).pack(side=tk.LEFT)
        tk.Label(dash_header, text="카드/실적 조건 포함 실제 최저가와 항공사 정보를 비교합니다", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8)).pack(side=tk.RIGHT)

        columns = ("nights", "samples", "median_price", "min_price", "airline", "best_dates")
        self.tree = ttk.Treeview(dash_card, columns=columns, show="headings", height=5, style="Custom.Treeview")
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
        self.tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 14))

        # ==========================================
        # [카드 3] 하단 실행 제어 바 & 로그 카드
        # ==========================================
        bottom_card = tk.Frame(container, bg=BG_CARD, highlightbackground=BORDER_COLOR, highlightthickness=1)
        bottom_card.pack(fill=tk.BOTH, expand=True)

        ctrl_bar = tk.Frame(bottom_card, bg=BG_CARD)
        ctrl_bar.pack(fill=tk.X, padx=20, pady=(12, 8))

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

        self.log_text = tk.Text(
            bottom_card, height=7, state=tk.DISABLED,
            bg="#F8FAFC", fg="#333333", relief="flat", font=("Consolas", 9), padx=10, pady=8
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 14))

    # ==========================================
    # 3. 달력 팝업 & 도시 선택 & 웹훅 모달
    # ==========================================
    def open_calendar_picker(self):
        modal = tk.Toplevel(self.root)
        modal.title("출발 탐색 기간 선택")
        modal.geometry("430x480")
        modal.configure(bg=BG_CARD)
        modal.transient(self.root)
        modal.grab_set()

        sel_start = [datetime.strptime(self.start_date_str, "%Y%m%d")]
        sel_end = [datetime.strptime(self.end_date_str, "%Y%m%d")]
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
            self.start_date_str = sel_start[0].strftime("%Y%m%d")
            self.end_date_str = sel_end[0].strftime("%Y%m%d")
            self.update_date_card()
            modal.destroy()

        tk.Button(
            modal, text="선택 기간 적용 완료", command=confirm_dates,
            bg=NAVER_BLUE, fg="white", relief="flat", font=("맑은 고딕", 10, "bold"), pady=8, cursor="hand2"
        ).pack(fill=tk.X, padx=20, pady=(8, 16))

        update_tabs()
        render_calendar()

    def update_date_card(self):
        wd_names = ["월", "화", "수", "목", "금", "토", "일"]
        s_dt = datetime.strptime(self.start_date_str, "%Y%m%d")
        e_dt = datetime.strptime(self.end_date_str, "%Y%m%d")
        s_str = f"{s_dt.strftime('%Y.%m.%d')}({wd_names[s_dt.weekday()]})"
        e_str = f"{e_dt.strftime('%m.%d')}({wd_names[e_dt.weekday()]})"
        self.date_val_lbl.config(text=f"{s_str} ~ {e_str}")

    def open_city_picker(self, target):
        modal = tk.Toplevel(self.root)
        modal.title("출발지 선택" if target == "origin" else "도착지 선택")
        modal.geometry("460x540")
        modal.configure(bg=BG_CARD)
        modal.transient(self.root)
        modal.grab_set()

        top_box = tk.Frame(modal, bg=BG_CARD)
        top_box.pack(fill=tk.X, padx=20, pady=(18, 12))

        tk.Label(top_box, text="3자리 공항코드 직접 입력 (예: FUK, CTS)", bg=BG_CARD, fg=TEXT_SECONDARY, font=("맑은 고딕", 8)).pack(anchor="w", pady=(0, 4))
        search_row = tk.Frame(top_box, bg=BG_CARD)
        search_row.pack(fill=tk.X)

        custom_var = tk.StringVar()
        entry = tk.Entry(search_row, textvariable=custom_var, font=("맑은 고딕", 10), bg="#F8FAFC", relief="solid", bd=1)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5, padx=(0, 6))
        entry.focus_set()

        def apply_custom():
            raw = custom_var.get().strip().upper()
            if len(raw) >= 3:
                code = raw[:3]
                self.set_city(target, code, code, "직접 입력 공항")
                modal.destroy()

        tk.Button(search_row, text="적용", command=apply_custom, bg=NAVER_BLUE, fg="white", relief="flat", font=("맑은 고딕", 9, "bold"), padx=12, pady=5, cursor="hand2").pack(side=tk.RIGHT)

        body = tk.Frame(modal, bg=BG_CARD)
        body.pack(fill=tk.BOTH, expand=True, padx=20, pady=6)

        tk.Label(body, text="📍 국내 주요 도시", bg=BG_CARD, fg=TEXT_PRIMARY, font=("맑은 고딕", 10, "bold")).pack(anchor="w", pady=(4, 6))
        dom_grid = tk.Frame(body, bg=BG_CARD)
        dom_grid.pack(fill=tk.X, pady=(0, 14))

        for idx, (name, code, sub) in enumerate(DOMESTIC_CITIES):
            tk.Button(
                dom_grid, text=f"{name} ({code})",
                command=lambda n=name, c=code, s=sub: (self.set_city(target, n, c, s), modal.destroy()),
                bg=BG_CARD, fg=TEXT_PRIMARY, activebackground=NAVER_LIGHT_BLUE, activeforeground=NAVER_BLUE,
                relief="solid", bd=1, font=("맑은 고딕", 9), width=15, pady=5, cursor="hand2"
            ).grid(row=idx // 3, column=idx % 3, padx=4, pady=4)

        tk.Label(body, text="✈️ 해외 인기 도시", bg=BG_CARD, fg=TEXT_PRIMARY, font=("맑은 고딕", 10, "bold")).pack(anchor="w", pady=(4, 6))
        int_grid = tk.Frame(body, bg=BG_CARD)
        int_grid.pack(fill=tk.X)

        for idx, (name, code, sub) in enumerate(INTERNATIONAL_CITIES[:15]):
            tk.Button(
                int_grid, text=f"{name} ({code})",
                command=lambda n=name, c=code, s=sub: (self.set_city(target, n, c, s), modal.destroy()),
                bg=BG_CARD, fg=TEXT_PRIMARY, activebackground=NAVER_LIGHT_BLUE, activeforeground=NAVER_BLUE,
                relief="solid", bd=1, font=("맑은 고딕", 9), width=15, pady=5, cursor="hand2"
            ).grid(row=idx // 3, column=idx % 3, padx=4, pady=4)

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

    def open_webhook_modal(self):
        modal = tk.Toplevel(self.root)
        modal.title("디스코드 웹훅 알림 연동")
        modal.geometry("500x200")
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
    # 4. 상태 제어 및 캠페인 저장/로드
    # ==========================================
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

    def set_summer_preset(self):
        year = datetime.now().year
        if datetime.now().month > 8:
            year += 1
        self.start_date_str = f"{year}0715"
        self.end_date_str = f"{year}0820"
        self.update_date_card()
        self.log(f"☀️ 여름방학 시즌 프리셋 적용 ({year}0715 ~ {year}0820)")

    def set_winter_preset(self):
        year = datetime.now().year + 1
        self.start_date_str = f"{year}0102"
        self.end_date_str = f"{year}0220"
        self.update_date_card()
        self.log(f"❄️ 겨울방학 시즌 프리셋 적용 ({year}0102 ~ {year}0220)")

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

    def on_save_campaign(self):
        trip_type = self.trip_type_var.get()
        nights = self.get_selected_nights()
        weekdays = self.get_selected_weekdays()

        if trip_type == "RT" and not nights:
            messagebox.showwarning("경고", "왕복 선택 시 최소 1개 이상의 체류 기간(박 수)을 선택해 주세요.")
            return
        if not weekdays:
            messagebox.showwarning("경고", "최소 1개 이상의 출발 요일을 선택해 주세요.")
            return

        orig_str = f"{self.origin_info['name']}|{self.origin_info['code']}|{self.origin_info['sub']}"
        dest_str = f"{self.dest_info['name']}|{self.dest_info['code']}|{self.dest_info['sub']}"
        fare_code = FARE_TYPES.get(self.fare_label_var.get(), "Y")

        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("DELETE FROM campaigns")
        cur.execute("""
            INSERT INTO campaigns (
                trip_type, origin, destination, start_date, end_date, nights_list, weekdays_list,
                adults, children, fare_type, direct_only, all_payment_only, airline_filter,
                target_price, drop_rate
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            trip_type, orig_str, dest_str,
            self.start_date_str, self.end_date_str,
            ",".join(map(str, nights)), ",".join(map(str, weekdays)),
            self.adults_var.get(), self.children_var.get(), fare_code,
            1 if self.direct_var.get() else 0,
            0,  # 모든 결제조건(카드할인/실적조건 포함) 허용
            self.airline_var.get(),
            self.target_price_var.get(),
            self.drop_rate_var.get() / 100.0
        ))
        conn.commit()
        conn.close()

        self.log(f"💾 조건 적용: {self.origin_info['name']}→{self.dest_info['name']} | {self.airline_var.get()} | 체류일: {nights}박")
        self.refresh_summary_table()

    def load_saved_settings(self):
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT * FROM campaigns LIMIT 1")
        row = cur.fetchone()
        conn.close()
        if row:
            _, trip_type, orig_str, dest_str, s_date, e_date, n_list, w_list, adults, children, fare_code, direct, _, airline_f, t_price, d_rate = row
            self.select_trip_type(trip_type)

            if "|" in orig_str:
                n, c, s = orig_str.split("|")
                self.origin_info = {"name": n, "code": c, "sub": s}
            if "|" in dest_str:
                n, c, s = dest_str.split("|")
                self.dest_info = {"name": n, "code": c, "sub": s}

            self.start_date_str = s_date
            self.end_date_str = e_date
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
    # 5. 대시보드 & 고속 배치 크롤링 엔진
    # ==========================================
    def refresh_summary_table(self):
        def _update():
            for item in self.tree.get_children():
                self.tree.delete(item)

            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            cur.execute("SELECT id, trip_type, nights_list FROM campaigns LIMIT 1")
            camp = cur.fetchone()
            if not camp:
                conn.close()
                return

            camp_id, trip_type, nights_list = camp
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
        camp_id, trip_type, orig_str, dest_str, s_date, e_date, n_list, w_list, adults, children, fare_code, direct, _, airline_f, t_price, d_rate = campaign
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
        """이미 열려 있는 브라우저 탭(page)을 재사용해 빠르게 가격·항공사·결제조건 파싱"""
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=35000)
            # 가격 요소가 화면에 렌더링될 때까지 스마트 대기 (최대 12초, 뜨자마자 즉시 진행)
            try:
                page.wait_for_selector("i[class*='item_num'], b[class*='item_num']", timeout=12000)
                page.wait_for_timeout(1500)  # 추가 정렬 안정화 대기
            except Exception:
                page.wait_for_timeout(8000)

            cards = page.locator("div[class*='concurrent_ConcurrentItemContainer'], div[class*='indivisual_IndivisualItem'], div[class*='item_Item']")
            count = cards.count()

            if count == 0:
                cards = page.locator("i[class*='item_num'], b[class*='item_num']").locator("xpath=ancestor::div[position()=8]")
                count = cards.count()

            candidates = []
            for i in range(min(count, 25)):
                card_text = cards.nth(i).inner_text()

                price_matches = re.findall(r"(\d{1,3}(?:,\d{3})+)\s*원", card_text)
                if not price_matches:
                    continue

                prices_in_card = [int(p.replace(",", "")) for p in price_matches if int(p.replace(",", "")) >= 30000]
                if not prices_in_card:
                    continue
                price_val = min(prices_in_card)

                # 결제 조건 라벨 추출 (이용실적 충족시도 제외하지 않고 투명하게 표시)
                has_perf = "이용실적" in card_text
                pay_cond = "일반결제"
                for cond_kw in ["KB국민카드", "삼성카드", "현대카드", "신한카드", "롯데카드", "우리카드", "하나카드", "NH농협카드", "네이버페이", "모든 결제수단"]:
                    if cond_kw in card_text:
                        pay_cond = f"{cond_kw}·실적조건" if has_perf else cond_kw
                        break
                if pay_cond == "일반결제" and has_perf:
                    pay_cond = "카드실적조건"

                # 항공사 판별
                detected_airline = "기타 항공사"
                for al in KNOWN_AIRLINES:
                    if al in card_text:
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
                "footer": {"text": f"항공권 특가 분석기 v4.0 | {datetime.now().strftime('%Y-%m-%d %H:%M')}"}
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

        # 1) 동일 날짜 직전 조회가
        cur.execute("""
            SELECT price FROM price_history
            WHERE campaign_id = ? AND nights = ? AND dep_date = ?
            ORDER BY id DESC LIMIT 1
        """, (task["campaign_id"], task["nights"], task["dep_date"]))
        last_same_date_row = cur.fetchone()

        # 2) 동일 체류 일정(박 수)의 전체 누적 가격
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

        # 조건 A: 희망 목표가 도달
        if current_price <= task["target_price"]:
            reasons.append(f"🎯 희망 목표가({task['target_price']:,}원) 이하 도달!")

        # 조건 B: 직전 조회 가격 대비 급락 (갑작스러운 특가 오픈 포착)
        if last_same_date_row:
            prev_price = last_same_date_row[0]
            if current_price <= prev_price * (1 - task["drop_rate"]):
                sudden_pct = ((prev_price - current_price) / prev_price) * 100
                reasons.append(f"⚡ 직전 조회가({prev_price:,}원) 대비 **-{sudden_pct:.1f}% 급락 특가!**")

        # 조건 C: 해당 체류 일정(박 수)의 역대 최저가 갱신 (최소 3회 이상 누적 시)
        if len(past_prices) >= 3:
            all_time_low = min(past_prices)
            if current_price < all_time_low:
                diff = all_time_low - current_price
                reasons.append(f"🏆 {sched_label} 역대 최저가 갱신! (기존 최저 대비 -{diff:,}원)")

        # 조건 D: 평소 시세(중앙값) 대비 설정 비율 이상 하락
        if len(past_prices) >= 5:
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
                if current_price < last_p or (datetime.now() - last_dt).total_seconds() >= 21600:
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
        self.refresh_summary_table()

    def monitoring_loop(self):
        cycle_num = 0
        while self.is_running:
            cycle_num += 1
            conn = sqlite3.connect(DB_FILE)
            cur = conn.cursor()
            cur.execute("SELECT * FROM campaigns LIMIT 1")
            campaign = cur.fetchone()
            conn.close()

            if not campaign:
                self.log("⚠️ 저장된 감시 조건이 없습니다. 먼저 [조건 적용]을 눌러주세요.")
                self.stop_monitoring()
                break

            tasks = self.build_search_tasks(campaign)
            if not tasks:
                self.log("⚠️ 선택한 날짜와 요일에 해당하는 검색 조합이 없습니다.")
                self.stop_monitoring()
                break

            self.log(f"🔄 [사이클 #{cycle_num}] 총 {len(tasks)}개 일정 조합 연속 스캔 시작...")

            # 한 사이클 동안 브라우저 세션을 1번만 열어 빠르게 순회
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
                    for idx, task in enumerate(tasks, 1):
                        if not self.is_running:
                            break

                        tag = "편도" if task["trip_type"] == "OW" else f"{task['nights']}박"
                        self.root.after(0, lambda i=idx, t=len(tasks), d=task['dep_date'], tg=tag, c=cycle_num: self.status_label.config(
                            text=f"● 사이클 #{c} 스캔 중 ({i}/{t}) - {d} ({tg})", fg="#00A832"
                        ))

                        result = self.parse_page_flight(page, task["url"], airline_filter=task["airline_filter"])
                        if result:
                            self.log(f"✅ [{task['dep_date']} | {tag}] {result['airline']} | {result['price']:,}원 ({result['pay_cond']})")
                            self.evaluate_and_alert(task, result)
                        else:
                            self.log(f"❌ [{task['dep_date']} | {tag}] 조건에 맞는 항공권 없음")

                        if not self.is_running:
                            break

                        # 사이클 내 건별 짧은 텀 (4~7초: 사람처럼 자연스럽게 다음 날짜 클릭)
                        if idx < len(tasks):
                            time.sleep(random.uniform(4.0, 7.0))
                finally:
                    browser.close()

            if not self.is_running:
                break

            # 한 사이클이 모두 끝난 후 설정된 휴식 시간(기본 5분) 대기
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

    def start_monitoring(self):
        self.on_save_campaign()
        self.is_running = True
        self.start_btn.config(state=tk.DISABLED, bg="#E2E6EC", fg="#888888")
        self.stop_btn.config(state=tk.NORMAL, bg="#FF4D4F", fg="white")
        self.status_label.config(text="● 전 일정 스캔 시작...", fg="#00A832")
        self.log("🚀 전 일정 고속 스캔 모드를 시작합니다.")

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