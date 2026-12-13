"""진흥관 학생식당 좌석 서비스 프로토타입 (Streamlit)

실행: streamlit run app.py
같은 주소로 들어온 모든 기기가 서버의 좌석 상태 하나를 함께 쓰고,
화면은 2초마다 새로 받아 온다. 시연용 조작(학생 선택, 시간, 위치, QR 자리)은 사이드바에 있다.
"""
import time
from html import escape as esc

import streamlit as st

import core
from core import HANDS, MENU, RES, SEAT_IDS, TABLES, UIDS, USERS, T, hand, won

st.set_page_config(page_title="진흥관 학생식당 좌석 서비스", page_icon="🍚", layout="wide",
                   initial_sidebar_state="auto")


@st.cache_resource
def get_store(version):
    return core.Store()


store = get_store(core.APP_VERSION)
ss = st.session_state
ss.setdefault("persona", "hc")
ss.setdefault("view", "kiosk")
ss.setdefault("msg", {})
ss.setdefault("consent_ask", None)
ss.setdefault("qr_seat", "A2")
ss.setdefault("qr_last", "A2")
ss.setdefault("cart", {})

MSG_SEC = 12  # 안내 문구가 화면에 남아 있는 시간(초)

st.markdown("""
<style>
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css');
:root{color-scheme:light}
html,body,.stApp,.stApp button,.stApp input,.stApp textarea,[data-baseweb]{font-family:Pretendard,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif!important}
.block-container{padding-top:2.6rem;max-width:1360px}

/* 바탕: 항상 밝게 (기기·브라우저 다크 모드 무시) */
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:#f3f5f9!important;color:#1b2430!important}
[data-testid="stSidebar"],[data-testid="stSidebarContent"]{background:#ffffff!important;border-right:1px solid #e6e9ef}
header[data-testid="stHeader"]{background:transparent!important;pointer-events:none}
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"],header[data-testid="stHeader"] button[kind="headerNoPadding"]{pointer-events:auto}
[data-testid="stExpandSidebarButton"]{background:rgba(255,255,255,.9)!important;border-radius:999px!important;box-shadow:0 2px 8px rgba(20,32,56,.12)}
/* 오른쪽 위 Share · Deploy · 실행 표시 숨김 */
[data-testid="stToolbarActions"],[data-testid="stAppDeployButton"],[data-testid="stMainMenu"],[data-testid="stStatusWidget"],[data-testid="stDecoration"],.stAppDeployButton,#MainMenu{display:none!important}
header[data-testid="stHeader"] *,[data-testid="stToolbar"] *{color:#6b7480!important;fill:#6b7480}
.stApp p,.stApp label,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp li,.stApp summary,[data-testid="stMarkdownContainer"]{color:#1b2430}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] *{color:#6b7480!important}
hr{border-color:#e6e9ef!important}

/* 기기 카드 */
[class*="st-key-dev_"]{background:#ffffff!important;border:none!important;border-radius:24px!important;box-shadow:0 10px 30px rgba(20,32,56,.08),0 1px 3px rgba(20,32,56,.06);padding:18px 18px 20px!important}
[class*="st-key-battle_"]{background:#faf7ff!important;border:1.5px solid #d9c7fb!important;border-radius:16px!important}
[class*="st-key-tbl_"]{background:#f7f9fc!important;border:1px solid #e8ecf2!important;border-radius:16px!important;padding:8px 8px 10px!important}
[class*="st-key-tbl_"][class*="_res"]{background:#fff8f1!important;border-color:#f7dcc0!important}
.tlab{font-size:13px;font-weight:800;color:#1b2430;display:flex;align-items:center;justify-content:space-between;gap:4px;margin:0 0 12px;line-height:1.5}\n[class*="st-key-tbl_"] [data-testid="stHorizontalBlock"]{gap:6px!important}\n[class*="st-key-tbl_"]{gap:6px!important}
.tlab span{font-size:10.5px;font-weight:700;border-radius:999px;padding:0 7px}
.tlab.res span{color:#b45309;background:#ffe9d2}
.dev{display:flex;align-items:center;gap:7px;font-weight:700;font-size:14px;color:#4b5563;margin:4px 0 8px}
.dev:before{content:"";width:8px;height:8px;border-radius:50%;background:#2563eb}

/* 머리 */
.title{font-size:30px;font-weight:800;margin:0;line-height:1.25;letter-spacing:-.5px;color:#111827}
.sub{color:#6b7480;font-size:14px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 16px}
.chip{border-radius:999px;padding:5px 12px;font-size:13px;font-weight:700;border:1px solid transparent;display:inline-flex;align-items:center;gap:6px}
.chip:before{content:"";width:8px;height:8px;border-radius:50%;background:currentColor;opacity:.85}
.c-empty{background:#ffffff;border-color:#d5dbe3;color:#1b2430}
.c-eating{background:#e8ecf2;color:#3d4756}
.c-reserved{background:#fff1e1;border-color:#f6c58f;color:#9a4a00}
.c-unsure{background:#fff7f7;border:1px dashed #e06464;color:#a12626}
.c-battle{background:#f3ecff;border-color:#d9c7fb;color:#5a1fb0}
.c-mine{background:#eaf1ff;border-color:#b9cffb;color:#1d4ed8}
.c-wait{background:#fff8e1;border-color:#f3dd99;color:#7a5a00}

/* 기기 상단 바 */
.kh{background:#111827;color:#fff;border-radius:16px;padding:14px 16px;display:flex;justify-content:space-between;align-items:center}
.kh b{font-size:18px;color:#fff}.kh span{color:#cbd5e1;font-weight:600}
.hh{background:linear-gradient(135deg,#2563eb,#3b82f6);color:#fff;border-radius:16px;padding:14px 16px;display:flex;justify-content:space-between;align-items:center;box-shadow:0 6px 16px rgba(37,99,235,.25)}
.hh *{color:#fff!important}
[class*="st-key-dev_hey"] .hh{margin-bottom:10px}.hh small{display:block;opacity:.85;font-size:11px}
.url{background:#f1f3f7;border-radius:10px;padding:7px 12px;font-size:12.5px;color:#6b7480}
.qh{color:#ea580c;font-weight:800;font-size:21px;margin:10px 0 6px}
.qh small{font-size:13px;color:#6b7480;font-weight:500;margin-left:6px}
.step{font-weight:800;font-size:15px;color:#111827;margin:14px 0 4px;display:flex;align-items:center;gap:8px}
.step i{font-style:normal;width:22px;height:22px;border-radius:50%;background:#111827;color:#fff;font-size:12px;display:inline-flex;align-items:center;justify-content:center}

/* QR 큰 카드 */
.big{border-radius:16px;padding:16px 18px;margin:8px 0;border:2px solid transparent}
.big .id{font-size:34px;font-weight:800;line-height:1}
.s-empty{background:#ffffff;border-color:#d5dbe3;color:#1b2430}
.s-eating{background:#e8ecf2;color:#3d4756}
.s-reserved{background:#fff1e1;border-color:#f0a35e;color:#9a4a00}
.s-unsure{background:#fff7f7;border:2px dashed #e06464;color:#a12626}
.s-battle{background:#f3ecff;border-color:#9b6bf2;color:#5a1fb0}

/* 헤이영 요약 */
.trio{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:6px 0 10px}
.trio div{background:#f7f9fc;border:1px solid #e8ecf2;border-radius:14px;padding:9px 10px;font-size:11.5px;color:#6b7480}
.trio b{display:block;font-size:20px;color:#111827;margin:2px 0}
.trio .unk b{color:#b45309}
.tt{font-size:13px;margin:0;padding-left:0;list-style:none}
.tt li{padding:5px 8px;border-radius:8px}
.tt li.now{background:#eaf1ff;font-weight:700}
.tt li.past{opacity:.5}
.vs{text-align:center;font-size:20px;font-weight:800;margin:8px 0}
.vs em{color:#dc2626;font-style:normal;margin:0 12px}
.total{font-size:17px;font-weight:800;margin:6px 0;color:#111827}
.sideclock{font-size:32px;font-weight:800;font-variant-numeric:tabular-nums;line-height:1.1;color:#111827}

/* 예약 정지 카드 */
.ban{background:#fff1f1;border:1.5px solid #f6c9c9;border-radius:16px;padding:14px 16px;margin:8px 0}
.ban-h{display:flex;justify-content:space-between;align-items:center}
.ban-h b{color:#b91c1c;font-size:17px}
.ban-h em{font-style:normal;background:#dc2626;color:#fff;border-radius:999px;padding:3px 11px;font-size:13px;font-weight:700}
.ban p{color:#7f1d1d;font-size:13.5px;margin:6px 0 8px}
.ban-bar{height:8px;background:#fde2e2;border-radius:999px;overflow:hidden;margin-bottom:10px}
.ban-bar i{display:block;height:100%;background:#ef4444;border-radius:999px}
.ban-t{font-size:12.5px;font-weight:700;color:#991b1b;margin-bottom:4px}
.ban ul{list-style:none;margin:0 0 8px;padding:0}
.ban li{font-size:13px;color:#4b1d1d;padding:5px 0;border-top:1px dashed #f3c4c4}
.ban li span{display:inline-block;width:86px;color:#9b5555}
.ban li b{color:#b91c1c;margin-right:4px}
.ban-ok{font-size:12.5px;color:#14532d;background:#ecf8f1;border-radius:10px;padding:7px 10px}

/* 아래 탭 */
.block-container{padding-bottom:120px!important}
.st-key-bottomnav{position:fixed;left:0;right:0;bottom:0;z-index:999990;background:rgba(255,255,255,.96);backdrop-filter:blur(8px);
  border-top:1px solid #e6e9ef;box-shadow:0 -6px 20px rgba(20,32,56,.06);padding:8px max(12px,calc(50% - 300px)) calc(8px + env(safe-area-inset-bottom))!important}
.st-key-bottomnav [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:6px!important}
.st-key-bottomnav [data-testid="stColumn"]{min-width:0!important;width:auto!important;flex:1 1 0!important}
.st-key-bottomnav button{min-height:54px!important;padding:4px 2px!important;border-radius:14px!important;box-shadow:none!important}
.st-key-bottomnav button p{white-space:pre-line!important;font-size:12.5px!important;line-height:1.25!important;font-weight:700}
.st-key-bottomnav [data-testid="stBaseButton-secondary"]{border-color:transparent!important;background:transparent!important}
.st-key-bottomnav [data-testid="stBaseButton-secondary"] *{color:#6b7480!important}
@media (max-width:800px){.st-key-nav_all{display:none!important}
  .st-key-bottomnav [data-testid="stColumn"]:has(.st-key-nav_all){display:none!important}}
/* 좌석 배치도는 폰에서도 3열 · 2×2 유지 */
[class*="st-key-grid_"] [data-testid="stHorizontalBlock"]{flex-wrap:nowrap!important;gap:8px!important}
[class*="st-key-grid_"] [data-testid="stColumn"]{min-width:0!important;width:auto!important;flex:1 1 0!important}
[class*="st-key-tbl_"] [data-testid="stHorizontalBlock"]{gap:6px!important}

/* 운영 기록 */
.log{list-style:none;margin:0;padding:10px 14px;max-height:340px;overflow:auto;background:#fff;border-radius:18px;box-shadow:0 4px 16px rgba(20,32,56,.06)}
.log li{display:grid;grid-template-columns:46px 64px 1fr;gap:8px;font-size:13px;padding:6px 0;border-bottom:1px solid #f0f2f5;color:#1b2430}
.src{font-size:11px;font-weight:700;border-radius:999px;text-align:center;color:#fff;height:fit-content;padding:1px 0}
.src.k{background:#111827}.src.h{background:#2563eb}.src.w{background:#ea580c}.src.s{background:#8a93a0}

/* 버튼 */
.stApp button{border-radius:12px!important}
[data-testid="stBaseButton-secondary"],[data-testid="stPopover"] button{background:#ffffff!important;color:#1b2430!important;border:1.5px solid #d5dbe3!important}
[data-testid="stBaseButton-secondary"] *,[data-testid="stPopover"] button *{color:#1b2430!important}
[data-testid="stBaseButton-secondary"]:hover{border-color:#2563eb!important}
[data-testid="stBaseButton-primary"]{background:#2563eb!important;border:1.5px solid #2563eb!important;box-shadow:0 4px 12px rgba(37,99,235,.25)}
[data-testid="stBaseButton-primary"] *{color:#ffffff!important;font-weight:700}
[data-testid="stBaseButton-primary"]:disabled,[data-testid="stBaseButton-secondary"]:disabled{opacity:1;background:#f3f5f9!important;border-color:#e3e7ed!important;box-shadow:none}
[data-testid="stBaseButton-primary"]:disabled *,[data-testid="stBaseButton-secondary"]:disabled *{color:#9aa3ae!important}
/* 메뉴 칩 */
[data-testid="stButtonGroup"] button{background:#ffffff!important;border:1.5px solid #dde2e8!important;border-radius:999px!important}
[data-testid="stButtonGroup"] button *{color:#1b2430!important}
[data-testid="stButtonGroup"] button:hover{border-color:#2563eb!important;background:#f5f8ff!important}
/* 라디오·셀렉트 */
[data-baseweb="radio"]>div:first-child{background:#ffffff!important;border:2px solid #b8c0ca!important}
[data-baseweb="radio"]:has(input:checked)>div:first-child{border:6px solid #2563eb!important}
[data-baseweb="radio"]>div:first-child>div{background:transparent!important}
[data-baseweb="select"]>div{background:#ffffff!important;border:1.5px solid #d5dbe3!important;border-radius:12px!important}
[data-baseweb="select"] *{color:#1b2430!important}
[data-baseweb="select"] svg{fill:#6b7480!important}
[data-baseweb="popover"] ul,[data-baseweb="popover"] li,[data-baseweb="menu"]{background:#ffffff!important;color:#1b2430!important}
[data-baseweb="popover"] li:hover{background:#eaf1ff!important}
[data-testid="stPopoverBody"]{background:#ffffff!important;color:#1b2430!important}
/* 안내 상자 */
[data-testid="stAlertContainer"]{border:1px solid transparent;border-radius:14px!important}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]){background:#eef4ff!important;border-color:#cddcfb}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]){background:#ecf8f1!important;border-color:#bfe6cf}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]){background:#fff8e6!important;border-color:#f3dd99}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]){background:#fff1f1!important;border-color:#f6c9c9}
[data-testid="stAlertContentInfo"],[data-testid="stAlertContentInfo"] *{color:#1e3a8a!important}
[data-testid="stAlertContentSuccess"],[data-testid="stAlertContentSuccess"] *{color:#14532d!important}
[data-testid="stAlertContentWarning"],[data-testid="stAlertContentWarning"] *{color:#6b4e00!important}
[data-testid="stAlertContentError"],[data-testid="stAlertContentError"] *{color:#8f1d1d!important}
/* 펼침 상자·토스트 */
[data-testid="stExpander"] details{background:#ffffff!important;border:1px solid #e6e9ef!important;border-radius:14px!important}
[data-testid="stExpander"] summary,[data-testid="stExpander"] summary *{background:#ffffff!important;color:#1b2430!important}
[data-testid="stExpander"] svg{fill:#6b7480!important}
[data-testid="stToast"]{background:#ffffff!important;color:#1b2430!important;border:1px solid #e6e9ef;border-radius:14px!important;box-shadow:0 8px 24px rgba(20,32,56,.12)}
[data-testid="stToast"] *{color:#1b2430!important}
</style>
""", unsafe_allow_html=True)

LABEL = {"empty": "빈자리", "eating": "식사중", "reserved": "예약중", "battle": "가위바위보 중", "unsure": "현장 확인 필요"}
SRC_CLS = {"키오스크": "k", "헤이영": "h", "좌석 웹": "w", "시스템": "s"}
VIEWS = {"kiosk": "키오스크", "hey": "헤이영 앱", "qr": "좌석 QR 웹", "all": "전체 화면"}
NAV_ICON = {"kiosk": "🧾", "hey": "📱", "qr": "🔳", "all": "🖥️"}


def html(x):
    st.markdown(x, unsafe_allow_html=True)


def say(where, res):
    if res:
        ss.msg[where] = (res[0], res[1], time.time())


def show_msg(where):
    m = ss.msg.get(where)
    if not m or time.time() - m[2] > MSG_SEC:
        return
    {"ok": st.success, "bad": st.error, "info": st.info}.get(m[0], st.info)(m[1])


# ---------------------------------------------------------------- 콜백
def cb_persona():
    ss.cart = {}
    ss.consent_ask = None
    ss.msg = {}
    ss.h_sel = None
    ss.k_pick = []


def cb_new(mode, day=None):
    store.new_session(mode, day)
    ss.msg = {}
    ss.consent_ask = None
    ss.h_sel = None
    ss.k_pick = []
    ss.cart = {}


def cb_pick(mode, sid):
    """좌석 버튼을 누르면 고르고, 다시 누르면 푼다. 키오스크는 여러 자리, 헤이영은 예약석 한 자리."""
    if mode == "k":
        cur = list(ss.get("k_pick") or [])
        ss.k_pick = [x for x in cur if x != sid] if sid in cur else cur + [sid]
    else:
        ss.h_sel = None if ss.get("h_sel") == sid else sid


def cb_clash():
    store.set_clash(ss.clash_sel)


def cb_loc():
    store.set_loc(ss.persona, ss.gps)


def cb_qr_seat():
    if ss.qr_seat is None:
        ss.qr_seat = ss.qr_last
    ss.qr_last = ss.qr_seat
    ss.msg.pop("qr", None)


def cb_add_menu(key):
    k = ss.get(key)
    if k:
        cart = ss.setdefault("cart", {})
        cart[k] = min(9, cart.get(k, 0) + 1)
    ss[key] = None
    ss.msg.pop("kiosk", None)


def cb_clear_cart():
    ss.cart = {}


def cb_checkout():
    res = store.checkout(ss.persona, dict(ss.get("cart", {})), list(ss.get("k_pick") or []))
    say("kiosk", res)
    if res[0] == "ok":
        ss.cart = {}
        ss.k_pick = []


def do_hey(act, sid):
    res = store.hey_reserve(ss.persona, sid) if act == "reserve" else store.hey_clash(ss.persona, sid)
    say("hey", res)
    if res and res[0] != "bad":
        ss.h_sel = None


def cb_hey(act):
    sid = ss.get("h_sel")
    if act == "clash" and not sid:
        st.toast("헤이영 화면에서 예약석(E·F) 빈자리를 먼저 골라주세요.")
        return
    if store.S["users"][ss.persona]["consent"] is None:
        ss.consent_ask = (act, sid)  # 동의 카드가 뜨면 자리 선택 칸이 사라지므로 미리 기억
        return
    do_hey(act, sid)


def cb_consent(v):
    act = ss.consent_ask
    ss.consent_ask = None
    store.set_consent(ss.persona, v)
    if not v:
        say("hey", ("info", "위치 확인 없이는 예약만 막혀요. 좌석 보기와 키오스크 주문은 그대로 쓸 수 있어요."))
        return
    if act:
        do_hey(*act)


def cb_toggle_consent():
    u = store.S["users"][ss.persona]
    store.set_consent(ss.persona, not u["consent"])
    ss.msg.pop("hey", None)


def cb_cancel():
    say("hey", store.hey_cancel(ss.persona))


def cb_respond(sid, still):
    store.respond_check(ss.persona, sid, still)


def cb_play(k):
    store.play(ss.persona, k)


def cb_close_battle():
    store.close_battle()
    ss.msg.pop("hey", None)


def cb_qr(act, all_group=False):
    sid = ss.qr_seat
    if act == "eat":
        res = store.qr_eat(ss.persona, sid)
    elif act == "done":
        res = store.qr_done(ss.persona, sid, all_group)
    else:
        res = store.qr_check(ss.persona, sid)
    say("qr", res)


# ---------------------------------------------------------------- 그리기 도우미
def today(S, uid):
    return USERS[uid]["tt"].get(S["day"], [])


def cls_now(S, uid):
    return next((c for c in today(S, uid) if c["start"] <= S["now"] < c["end"]), None)


def short(S, s, me):
    if s["status"] == "unsure":
        return "확인"
    if s["check"]:
        return "확인중"
    if s["status"] == "reserved":
        return ("나 " if s["by"] == me else "") + T(s["until"])
    if s["by"] == me and s["status"] != "empty":
        return "나"
    if s["status"] == "eating":
        return f"{S['now'] - s['since']}분"
    if s["status"] == "battle":
        return "VS"
    return ""


SEAT_STYLE = {  # 배경, 테두리, 글자 (어떤 화면 설정에서도 읽히도록 색을 고정)
    "empty": ("#ffffff", "#d5dbe3", "#1b2430"),
    "eating": ("#e8ecf2", "#e8ecf2", "#3d4756"),
    "reserved": ("#fff1e1", "#f0a35e", "#9a4a00"),
    "unsure": ("#fff7f7", "#e06464", "#a12626"),
    "battle": ("#f3ecff", "#9b6bf2", "#5a1fb0"),
}


def seat_grid(S, me, mode, pickable, picked):
    """처음 배치도 모양(테이블 6개 · 3열, 테이블마다 2×2 좌석) 그대로 좌석을 눌러 고르게 한다.
    pickable에 든 자리만 누를 수 있고, 누르면 고르고 다시 누르면 푼다."""
    css = []
    grid = st.container(key=f"grid_{mode}")
    cols = grid.columns(3, gap="small")
    for n, t in enumerate(TABLES):
        with cols[n % 3]:
            with st.container(border=True, key=f"tbl_{mode}_{t}" + ("_res" if t in RES else "")):
                html(f'<div class="tlab{" res" if t in RES else ""}">{t}{"<span>예약석</span>" if t in RES else ""}</div>')
                for r in (0, 2):
                    pair = st.columns(2, gap="small")
                    for j in range(2):
                        sid = f"{t}{r + j + 1}"
                        s = S["seats"][sid]
                        bg, bd, fg = SEAT_STYLE.get(s["status"], SEAT_STYLE["empty"])
                        if s["by"] == me and s["status"] != "empty":
                            bd = "#2563eb"
                        sel = sid in picked
                        if sel:
                            bg, bd, fg = "#2563eb", "#2563eb", "#ffffff"
                        tail = "✓" if sel else short(S, s, me)
                        label = sid + (f"\n{tail}" if tail else "")
                        key = f"{mode}_{sid}"
                        pair[j].button(label, key=key, on_click=cb_pick, args=(mode, sid),
                                       disabled=not (sel or pickable(sid)), width="stretch")
                        css.append(f".stApp div.st-key-{key} button{{background:{bg}!important;border:2px {'dashed' if s['status'] == 'unsure' else 'solid'} {bd}!important;"
                                   f"opacity:1!important;border-radius:10px!important;min-height:50px;padding:2px 0!important;line-height:1.15;"
                                   f"box-shadow:0 1px 2px rgba(16,24,40,.06)}}"
                                   f".stApp div.st-key-{key} button p,.stApp div.st-key-{key} button div{{font-size:12.5px!important;font-weight:700;letter-spacing:-.2px;"
                                   f"white-space:pre-line!important;overflow:visible!important;text-overflow:clip!important;word-break:keep-all}}"
                                   f".stApp div.st-key-{key} button *{{color:{fg}!important}}"
                                   f".stApp div.st-key-{key} button:not(:disabled):hover{{box-shadow:0 4px 10px rgba(37,99,235,.2)}}")
    html("<style>" + "".join(css) + "</style>")


def name(uid):
    return "다른 학생" if uid == "npc" else USERS[uid]["name"]


def battle_box(S, where):
    """가위바위보. 동시에 예약한 두 학생의 헤이영 예약 화면에만 보여준다."""
    me, b = ss.persona, S["battle"]
    A, B = name(b["a"]), name(b["b"])
    st.markdown(f"**{b['seat']} 자리 동시 예약 · 가위바위보**")
    html(f'<div class="vs">{A}<em>VS</em>{B}</div>')
    if b["done"]:
        d = b["done"]
        W, L = name(d["winner"]), name(d["loser"])
        why = f"{L}{'님이' if d['loser'] != 'npc' else '이'} 10초 안에 내지 않아서 자동으로 졌어요." if d["timeout"] else f"{A} {hand(b['last']['me'])} : {hand(b['last']['opp'])} {B}"
        tail = "남은 예약석을 다시 골라주세요." if me == d["loser"] else ""
        (st.success if me == d["winner"] else st.info)(f"**{W}{'님이' if d['winner'] != 'npc' else '이'} {b['seat']} 자리를 예약했어요**  \n{why}  \n{tail}")
        st.button("확인", on_click=cb_close_battle, key=f"bc_{where}", width="stretch")
        return
    left = max(0, int(b["deadline"] - time.time()))
    st.markdown(f"{b['round']}판째 · **{left}초** 안에 내주세요")
    if b["last"]:
        st.caption(f"비겼어요! {hand(b['last']['me'])} : {hand(b['last']['opp'])} · 한 번 더")
    player = me in (b["a"], b["b"]) if b["real"] else me == b["a"]
    mine = b["picks"].get(me) if b["real"] else None
    if not player:
        st.info(f"{A}님과 {B}님이 가위바위보 중이에요.")
    elif mine:
        st.info(f"{hand(mine)} 냈어요. 상대를 기다리는 중이에요.")
    else:
        cols = st.columns(3)
        for col, k in zip(cols, ("scissors", "rock", "paper")):
            col.button(hand(k), on_click=cb_play, args=(k,), key=f"p_{where}_{k}", width="stretch")
        st.caption("10초 안에 내지 않으면 자동으로 져요.")


# ---------------------------------------------------------------- 기기 화면
def kiosk_view(S):
    me = ss.persona
    res = next((s for s in S["seats"].values() if s["by"] == me and s["status"] == "reserved"), None)
    eat = [s for s in S["seats"].values() if s["by"] == me and s["status"] == "eating"]
    html('<div class="dev">키오스크</div>')
    with st.container(border=True, key="dev_kiosk"):
        html(f'<div class="kh"><b>진흥관 학생식당</b><span>{T(S["now"])}</span></div>')
        html('<div class="step"><i>1</i>메뉴 고르기</div>')
        fmt = lambda k: f"{core.MENU_BY_ID[k]['name']} {core.MENU_BY_ID[k]['price']:,}"
        st.pills("메뉴", [m["id"] for m in MENU if not m["side"]], key="pick_main", label_visibility="collapsed",
                 on_change=cb_add_menu, args=("pick_main",), format_func=fmt)
        st.pills("사이드", [m["id"] for m in MENU if m["side"]], key="pick_side",
                 on_change=cb_add_menu, args=("pick_side",), format_func=fmt)
        cart = ss.get("cart", {})
        total = sum(core.MENU_BY_ID[k]["price"] * q for k, q in cart.items())
        if cart:
            c1, c2 = st.columns([3, 1], vertical_alignment="center")
            c1.markdown(" · ".join(f"{core.MENU_BY_ID[k]['name']} ×{q}" for k, q in cart.items()))
            c2.button("비우기", on_click=cb_clear_cart, key="cart_clear", width="stretch")
        html('<div class="step"><i>2</i>자리 고르기</div>')
        if eat:
            st.info(f"{', '.join(s['id'] for s in eat)} 자리에서 식사 중이에요.")
        else:
            if res:
                st.info(f"헤이영으로 예약한 {res['id']} 자리가 자동으로 배정돼요. 같이 앉을 자리는 더 골라 주세요.")
            opts = [sid for sid in SEAT_IDS if S["seats"][sid]["status"] in ("empty", "unsure")]
            ss.k_pick = [x for x in (ss.get("k_pick") or []) if x in opts]
            seat_grid(S, me, "k", lambda sid: sid in opts, ss.k_pick)
            if any(s["status"] == "unsure" for s in S["seats"].values()):
                st.caption("점선 자리는 앉은 사람이 응답하지 않은 자리예요. 비어 있으면 골라서 앉아도 돼요.")
            st.caption("고른 자리: " + (", ".join(ss.k_pick) if ss.k_pick else "없음"))
        html('<div class="step"><i>3</i>학생증 태그 후 결제</div>')
        html(f'<div class="total">합계 {won(total)}</div>')
        st.button(f"{USERS[me]['name']} {USERS[me]['sid']} 결제하기", on_click=cb_checkout,
                  type="primary", width="stretch", disabled=bool(eat), key="pay")
        show_msg("kiosk")


def hey_view(S):
    me = ss.persona
    u, info = S["users"][me], USERS[me]
    seats = S["seats"].values()
    html('<div class="dev">헤이영 앱</div>')
    with st.container(border=True, key="dev_hey"):
        html(f'<div class="hh"><div><small>동국대학교 WISE</small><b>{info["name"]}</b> {info["sid"]}</div><span>{T(S["now"])}</span></div>')
        chk = next((s for s in seats if s["by"] == me and (s["check"] or s["status"] == "unsure")), None)
        if chk:
            st.error(f"**{chk['id']} 자리 쓰고 계세요?** " + (
                f"다른 학생이 자리가 비었는지 물어봤어요. {T(chk['check']['deadline'])}까지 답해 주세요."
                if chk["check"] else "응답이 없어서 다른 학생에게 '현장 확인 필요'로 보이고 있어요."))
            a, b = st.columns(2)
            a.button("아직 먹는 중", on_click=cb_respond, args=(chk["id"], True), key="r1", width="stretch", type="primary")
            b.button("다 먹었어요", on_click=cb_respond, args=(chk["id"], False), key="r2", width="stretch")
        b = S["battle"]
        in_battle = bool(b) and me in (b["a"], b["b"])
        if in_battle:
            bid = f"{b['seat']}-{b['a']}-{b['b']}"
            if not b["done"] and ss.get("battle_seen") != bid:
                ss.battle_seen = bid
                st.toast(f"{b['seat']} 자리 동시 예약! 가위바위보를 내주세요.")
            with st.container(border=True, key="battle_hey"):
                battle_box(S, "hey")
        cn = cls_now(S, me)
        nxt = next((c for c in today(S, me) if c["start"] > S["now"]), None)
        state = f"수업 중 · {cn['name']} ~{T(cn['end'])}" if cn else "공강" + (f" · 다음 수업 {T(nxt['start'])}" if nxt else "")
        ns = "예약 정지" if u["banned"] else f"노쇼 {u['no_show']}/3"
        html(f"<b>{esc(state)}</b><br><span style='font-size:12.5px;color:#5b646e'>{ns} · 오늘 취소 {u['cancels']}/3</span>")
        if u["banned"]:
            rows = "".join(f'<li><span>{esc(r["day"])}</span><b>{esc(r["seat"])}</b> 예약 · {esc(r["until"])} 만료까지 미도착</li>' for r in u["ns_log"][-3:])
            html(f'<div class="ban"><div class="ban-h"><b>예약 정지 중</b><em>{u["ban_left"]}일 남음</em></div>'
                 f'<p>노쇼가 3번 쌓여서 {core.BAN_DAYS}일 동안 헤이영 예약석(E·F)을 예약할 수 없어요.</p>'
                 f'<div class="ban-bar"><i style="width:{100 * (core.BAN_DAYS - u["ban_left"]) / core.BAN_DAYS:.0f}%"></i></div>'
                 f'<div class="ban-t">노쇼 기록 {u["no_show"]}/3</div><ul>{rows}</ul>'
                 f'<div class="ban-ok">키오스크 주문 · 현장 빈자리(A~D) 선택 · 좌석 QR은 그대로 쓸 수 있어요.</div></div>')
        elif u["no_show"] == 2:
            st.warning("노쇼 2회예요. 한 번 더 늦으면 7일 동안 예약이 정지돼요.")
        with st.expander(f"오늘 시간표 ({S['day']})"):
            tt = today(S, me)
            if tt:
                html('<ul class="tt">' + "".join(
                    f'<li class="{"now" if cn and c["start"] == cn["start"] else "past" if S["now"] >= c["end"] else ""}">'
                    f'{T(c["start"])}–{T(c["end"])} · {esc(c["name"])} <small>{esc(c["room"])}</small></li>' for c in tt) + "</ul>")
            else:
                st.caption("오늘은 수업이 없어요.")

        walk = sum(1 for s in seats if s["status"] == "empty" and s["id"][0] not in RES)
        resv = sum(1 for s in seats if s["status"] == "empty" and s["id"][0] in RES)
        st.markdown("**진흥관 식당 실시간 좌석**")
        html(f'<div class="trio"><div>현장 빈자리<b>{walk}석</b>A~D 바로 앉기</div><div>예약 가능<b>{resv}석</b>E·F 예약석</div>'
             f'<div class="unk">줄 대기시간<b>미측정</b>결제·배식 줄</div></div>')
        res = next((s for s in seats if s["by"] == me and s["status"] == "reserved"), None)
        eat = [s for s in seats if s["by"] == me and s["status"] == "eating"]
        hopts = [] if (res or eat or in_battle or u["banned"]) else [sid for sid in SEAT_IDS if sid[0] in RES and S["seats"][sid]["status"] == "empty"]
        if ss.get("h_sel") not in hopts:
            ss.h_sel = None
        seat_grid(S, me, "h", lambda sid: sid in hopts, [ss.h_sel] if ss.get("h_sel") else [])
        st.caption("빈자리가 많아도 결제·배식 줄은 길 수 있어요.")

        res = next((s for s in seats if s["by"] == me and s["status"] == "reserved"), None)
        eat = [s for s in seats if s["by"] == me and s["status"] == "eating"]
        if ss.consent_ask:
            st.info("**캠퍼스 안에 있는지 확인해도 될까요?**  \n예약 버튼을 누르는 순간에만 한 번 확인하고 위치 기록은 저장하지 않아요. "
                    "동의하지 않으면 예약만 막히고 좌석 보기와 키오스크 주문은 그대로 쓸 수 있어요.")
            a, bb = st.columns(2)
            a.button("동의하고 예약", on_click=cb_consent, args=(True,), key="cs1", type="primary", width="stretch")
            bb.button("동의 안 함", on_click=cb_consent, args=(False,), key="cs2", width="stretch")
        elif in_battle:
            pass
        elif res:
            st.success(f"**{res['id']} 자리 예약 · 만료 {T(res['until'])} ({res['until'] - S['now']}분 남음)**  \n"
                       f"{res['rule']} 예약이에요. 만료 전에 자리 QR을 찍거나 키오스크에서 주문해 주세요.")
            st.button("예약 취소", on_click=cb_cancel, key="hc")
        elif eat:
            st.info(f"{', '.join(s['id'] for s in eat)} 자리에서 식사 중 · {S['now'] - eat[0]['since']}분째  \n다 먹으면 자리 QR에서 '밥 다 먹었어요'를 눌러주세요.")
        else:
            with store.lock:
                c = store.can_reserve(me)
            opts = hopts
            if u["banned"]:
                pass
            elif not c["ok"]:
                st.warning(c["msg"])
            elif opts:
                st.caption("예약석(E·F)의 빈자리를 눌러 고르세요. " + (f"선택: {ss.h_sel}" if ss.get("h_sel") else "아직 고르지 않았어요."))
                st.caption(c["msg"])
            else:
                st.caption("지금 비어 있는 예약석이 없어요.")
            if c["ok"] and opts:
                ss.clash_sel = store.S["clash"]
                a, bb = st.columns(2)
                a.button("예약하기", on_click=cb_hey, args=("reserve",), key="hr", type="primary",
                         disabled=not ss.get("h_sel"), width="stretch")
                bb.button("동시 예약 재현", on_click=cb_hey, args=("clash",), key="hclash", width="stretch",
                          help="고른 예약석을 다른 학생이 같은 순간에 누른 상황")
                st.radio("동시 예약 처리", ["rps", "first"], key="clash_sel", horizontal=True, on_change=cb_clash,
                         format_func={"rps": "가위바위보", "first": "먼저 누른 사람"}.get)
        u_c = u["consent"]
        if u_c is not None and not ss.consent_ask:
            loc = ("캠퍼스 안" if u["loc"] == "in" else "캠퍼스 밖") if u_c else "꺼짐"
            c1, c2 = st.columns([3, 2], vertical_alignment="center")
            c1.caption(f"예약 위치 확인 · {loc}")
            c2.button("동의 철회" if u_c else "위치 확인 켜기", on_click=cb_toggle_consent, key="tc", width="stretch")
        if not in_battle:
            show_msg("hey")


def qr_view(S):
    me = ss.persona
    seat = ss.qr_seat
    html('<div class="dev">좌석 QR 웹</div>')
    with st.container(border=True, key="dev_qr"):
        html(f'<div class="url">jinheung-seat.kr/qr/<b>{seat}</b></div><div class="qh">진흥관 자리 체크<small>{USERS[me]["name"]}님</small></div>')
        s = S["seats"][seat]
        whos = lambda by: "내가" if by == me else ("다른 학생이" if by == "npc" else USERS[by]["name"] + "님이")
        detail = "지금 아무도 쓰지 않는 자리예요"
        if s["status"] == "eating":
            detail = f"{whos(s['by'])} {S['now'] - s['since']}분째 식사 중" + (" · 일행 자리" if s["group"] else "") + (
                f" · 확인 요청 중 ({T(s['check']['deadline'])}까지)" if s["check"] else "")
        elif s["status"] == "reserved":
            detail = ("내" if s["by"] == me else ("다른 학생" if s["by"] == "npc" else USERS[s["by"]]["name"] + "님")) + f" 예약 · 만료 {T(s['until'])}"
        elif s["status"] == "unsure":
            detail = "앉은 사람이 응답하지 않았어요. 비어 있으면 '밥 먹고있어요'를 눌러 앉으세요"
        html(f'<div class="big s-{s["status"]}"><div class="id">{s["id"]}</div><b>{LABEL[s["status"]]}</b><br><small>{esc(detail)}</small></div>')
        u = S["users"][me]
        ok = bool(u["order"] and S["now"] - u["order"]["time"] <= core.ORDER_VALID)
        if ok:
            st.caption(f"주문 확인 · #{u['order']['no']} ({T(u['order']['time'])} 주문)")
        else:
            st.warning("오늘 주문 내역이 없어요. 키오스크에서 주문한 뒤에 쓸 수 있어요.")
        mine_here = s["status"] == "eating" and s["by"] == me
        st.button("밥 먹고있어요", on_click=cb_qr, args=("eat",), key="qe", type="primary",
                  disabled=not ok or mine_here, width="stretch")
        grp = [x for x in S["seats"].values() if s["group"] and x["by"] == me and x["status"] == "eating" and x["group"] == s["group"]]
        if mine_here and len(grp) > 1:
            a, bb = st.columns(2)
            a.button("내 자리만 비우기", on_click=cb_qr, args=("done", False), key="qd1", width="stretch")
            bb.button("일행 자리 모두 비우기", on_click=cb_qr, args=("done", True), key="qd2", width="stretch")
        else:
            st.button("밥 다 먹었어요", on_click=cb_qr, args=("done", False), key="qd", disabled=not mine_here, width="stretch")
        if s["status"] == "eating" and s["by"] != me:
            st.button(f"확인 요청 중 · {T(s['check']['deadline'])}까지 응답 대기" if s["check"] else "실제로 비어 있나요? 자리 확인 요청",
                      on_click=cb_qr, args=("check",), key="qc", disabled=not ok or bool(s["check"]), width="stretch")
        show_msg("qr")


def log_html(S, n=60):
    return '<ul class="log">' + "".join(
        f'<li><span>{T(l["t"])}</span><span class="src {SRC_CLS.get(l["src"], "s")}">{esc(l["src"])}</span><span>{esc(l["text"])}</span></li>'
        for l in S["log"][:n]) + "</ul>"


# ---------------------------------------------------------------- 사이드바: 시연 설정
@st.fragment(run_every=2)
def side_clock():
    S = store.snapshot()
    demo = S["mode"] == "demo"
    html(f'<div class="sideclock">{T(S["now"])}</div><div class="sub">{S["day"]}요일 · {"시연 모드" if demo else "현장 모드 (실제 시각)"}</div>')
    if demo:
        on = bool(S["clock"]["speed"])
        r1, r2 = st.columns(2), st.columns(2)
        for col, n in zip((r1[0], r1[1], r2[0]), (1, 5, 30)):
            if col.button(f"+{n}분", key=f"adv{n}", width="stretch"):
                store.advance(n)
                st.rerun()
        if r2[1].button("멈춤" if on else "자동", key="auto", width="stretch", type="primary" if on else "secondary",
                        help="자동 진행: 2초에 1분씩"):
            store.toggle_auto()
            st.rerun()


with st.sidebar:
    st.markdown("### 시연 설정")
    st.radio("로그인한 학생", UIDS, key="persona", horizontal=True, on_change=cb_persona,
             format_func=lambda k: USERS[k]["name"])
    side_clock()
    st.divider()
    ss.gps = store.S["users"][ss.persona]["loc"]
    st.selectbox("현재 위치", ["in", "out"], key="gps", on_change=cb_loc,
                 format_func={"in": "캠퍼스 안", "out": "캠퍼스 밖"}.get)
    st.selectbox("QR을 찍은 자리", SEAT_IDS, key="qr_seat", on_change=cb_qr_seat,
                 format_func=lambda x: f"{x}" + (" (예약석)" if x[0] in RES else ""))
    st.divider()
    with st.popover("처음부터 다시 시작", width="stretch"):
        day = st.selectbox("요일", core.DAYS, key="new_day")
        st.button(f"시연 모드 ({day}요일 11:50)", on_click=cb_new, args=("demo", day), width="stretch", type="primary")
        st.button("현장 모드 (실제 시각 · 빈 식당)", on_click=cb_new, args=("field",), width="stretch")


# ---------------------------------------------------------------- 본문 (2초마다 새로 받기)
@st.fragment(run_every=2)
def main():
    S = store.snapshot()
    me = ss.persona
    seats = S["seats"].values()
    cnt = lambda k: sum(1 for s in seats if s["status"] == k)
    mine = sum(1 for s in seats if s["by"] == me and s["status"] != "empty")
    views = {"kiosk": kiosk_view, "hey": hey_view, "qr": qr_view}
    html(f'<div class="title">진흥관 학생식당 좌석 서비스</div><div class="sub">{S["day"]}요일 {T(S["now"])} · 전체 24석</div>')
    html(f'<div class="chips"><span class="chip c-empty">빈자리 {cnt("empty")}</span><span class="chip c-eating">식사중 {cnt("eating")}</span>'
         f'<span class="chip c-reserved">예약중 {cnt("reserved")}</span><span class="chip c-unsure">현장 확인 필요 {cnt("unsure")}</span>'
         + (f'<span class="chip c-battle">가위바위보 {cnt("battle")}</span>' if cnt("battle") else "")
         + f'<span class="chip c-wait">줄 대기시간 미측정</span><span class="chip c-mine">내 자리 {mine}</span></div>')
    if ss.view == "all":
        cols = st.columns(3)
        for col, k in zip(cols, ("kiosk", "hey", "qr")):
            with col:
                views[k](S)
        st.markdown("#### 운영자 화면 · 실시간 기록")
        html(log_html(S))
    else:
        _, mid, _ = st.columns([1, 1.7, 1])
        with mid:
            views[ss.view](S)


def cb_view(v):
    ss.view = v


main()

# 아래 탭: 눌러서 키오스크 · 헤이영 · 좌석 QR 화면을 하나씩 본다 (전체 화면은 노트북 시연용)
with st.container(key="bottomnav"):
    for col, (k, label) in zip(st.columns(len(VIEWS), gap="small"), VIEWS.items()):
        col.button(f"{NAV_ICON[k]}\n{label}", key=f"nav_{k}", on_click=cb_view, args=(k,), width="stretch",
                   type="primary" if ss.view == k else "secondary")
