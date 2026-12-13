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
                   initial_sidebar_state="expanded")


@st.cache_resource
def get_store():
    return core.Store()


store = get_store()
ss = st.session_state
ss.setdefault("persona", "hc")
ss.setdefault("view", "all")
ss.setdefault("msg", {})
ss.setdefault("consent_ask", None)
ss.setdefault("qr_seat", "A2")
ss.setdefault("qr_last", "A2")
ss.setdefault("cart", {})

MSG_SEC = 12  # 안내 문구가 화면에 남아 있는 시간(초)

st.markdown("""
<style>
.block-container{padding-top:3.2rem;max-width:1320px}
.stApp,[data-testid="stAppViewContainer"],[data-testid="stSidebar"]{background:#ffffff!important;color:#1b1f24!important}
.stApp p,.stApp label,.stApp h3,.stApp h4,.stApp li{color:#1b1f24}
[data-testid="stVerticalBlockBorderWrapper"]>div{background:#ffffff}
[data-testid="stExpander"] summary,[data-testid="stExpander"] details{background:#ffffff}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 10px}
.chip{border-radius:999px;padding:3px 11px;font-size:13px;font-weight:600;border:1.5px solid transparent}
.c-empty{background:#fff;border-color:#9aa3ad;color:#1b1f24}
.c-eating{background:#3a4149;color:#fff}
.c-reserved{background:#ffe3c4;border-color:#e8711c;color:#8a4300}
.c-unsure{background:#fff;border:1.5px dashed #c62b2b;color:#8f1d1d}
.c-battle{background:#f3e6ff;border-color:#8a3ffc;color:#5a1fb0}
.c-mine{background:#fff;border:2.5px solid #1f5fd6;color:#1f5fd6}
.c-wait{background:#fff6dc;border-color:#e3c46a;color:#7a5a00}
.title{font-size:28px;font-weight:700;margin:0;line-height:1.25}
.sub{color:#5b646e;font-size:14px}
.dev{font-weight:700;font-size:15px;margin-bottom:2px}
.map{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:6px 0}
.tbl{border:1px solid #d3d8de;border-radius:10px;padding:6px;background:#f6f7f9}
.tbl.res{background:#fff6ec;border-color:#f3c79c}
.tname{font-size:12px;font-weight:700;margin-bottom:4px}
.tname em{font-style:normal;font-weight:600;color:#9a5200;margin-left:4px;font-size:11px}
.tg{display:grid;grid-template-columns:1fr 1fr;gap:4px}
.seat{border-radius:8px;padding:4px 2px;text-align:center;font-size:12px;line-height:1.2;border:1.5px solid transparent;min-height:38px}
.seat b{display:block;font-size:13px}
.seat small{font-size:10.5px}
.s-empty{background:#fff;border-color:#9aa3ad}
.s-eating{background:#3a4149;color:#fff}
.s-reserved{background:#ffe3c4;border-color:#e8711c;color:#8a4300}
.s-unsure{background:#fff;border:1.5px dashed #c62b2b;color:#8f1d1d}
.s-battle{background:#f3e6ff;border-color:#8a3ffc;color:#5a1fb0}
.seat.mine{box-shadow:0 0 0 2.5px #1f5fd6 inset}
.seat.pick{outline:2.5px solid #1f8a4c;outline-offset:1px}
.seat.chk{outline:2px dashed #c62b2b;outline-offset:1px}
.kh{background:#15181c;color:#fff;border-radius:10px;padding:10px 14px;display:flex;justify-content:space-between;align-items:center}
.kh b{font-size:18px}
.hh{background:#1f5fd6;color:#fff;border-radius:10px;padding:10px 14px;display:flex;justify-content:space-between;align-items:center}
.hh small{display:block;opacity:.85;font-size:11px}
.url{background:#eef0f3;border-radius:8px;padding:5px 10px;font-size:12.5px;color:#5b646e}
.qh{color:#e8711c;font-weight:700;font-size:20px;margin:6px 0}
.qh small{font-size:13px;color:#5b646e;font-weight:500;margin-left:4px}
.big{border-radius:12px;padding:12px 14px;margin:6px 0}
.big .id{font-size:32px;font-weight:700;line-height:1}
.trio{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;margin:4px 0}
.trio div{background:#f6f7f9;border-radius:8px;padding:6px 8px;font-size:11.5px;color:#5b646e}
.trio b{display:block;font-size:17px;color:#1b1f24}
.trio .unk b{color:#7a5a00}
.tt{font-size:13px;margin:0;padding-left:0;list-style:none}
.tt li{padding:3px 6px;border-radius:6px}
.tt li.now{background:#e6eefc;font-weight:600}
.tt li.past{opacity:.5}
.log{list-style:none;margin:0;padding:0;max-height:340px;overflow:auto}
.log li{display:grid;grid-template-columns:44px 62px 1fr;gap:8px;font-size:13px;padding:3px 0;border-bottom:1px solid #eef0f3}
.src{font-size:11px;font-weight:700;border-radius:6px;text-align:center;color:#fff;height:fit-content}
.src.k{background:#15181c}.src.h{background:#1f5fd6}.src.w{background:#e8711c}.src.s{background:#7b858f}
.vs{text-align:center;font-size:18px;font-weight:700;margin:6px 0}
.vs em{color:#c62b2b;font-style:normal;margin:0 10px}
.total{font-size:15px;font-weight:700;margin:4px 0}
.sideclock{font-size:30px;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.1}
</style>
""", unsafe_allow_html=True)

LABEL = {"empty": "빈자리", "eating": "식사중", "reserved": "예약중", "battle": "가위바위보 중", "unsure": "현장 확인 필요"}
SRC_CLS = {"키오스크": "k", "헤이영": "h", "좌석 웹": "w", "시스템": "s"}
VIEWS = {"all": "전체 화면", "kiosk": "키오스크", "hey": "헤이영 앱", "qr": "좌석 QR 웹"}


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


def battle_seat_follow():
    b = store.S["battle"]
    if b and not b["done"]:
        ss.qr_seat = ss.qr_last = b["seat"]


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
    battle_seat_follow()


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
        return "확인필요"
    if s["check"]:
        return "확인중"
    if s["status"] == "reserved":
        return ("나 " if s["by"] == me else "") + "~" + T(s["until"])
    if s["by"] == me and s["status"] != "empty":
        return "나"
    if s["status"] == "eating":
        return f"{S['now'] - s['since']}분"
    if s["status"] == "battle":
        return "VS"
    return ""


SEAT_STYLE = {  # 배경, 테두리, 글자 (밝은 화면에서 항상 읽히도록 색을 고정)
    "empty": ("#ffffff", "#9aa3ad", "#1b1f24"),
    "eating": ("#3a4149", "#3a4149", "#ffffff"),
    "reserved": ("#ffe3c4", "#e8711c", "#8a4300"),
    "unsure": ("#ffffff", "#c62b2b", "#8f1d1d"),
    "battle": ("#f3e6ff", "#8a3ffc", "#5a1fb0"),
}


def seat_grid(S, me, mode, pickable, picked):
    """좌석 24석을 버튼으로 그린다. pickable에 든 자리만 누를 수 있고, 누르면 고르거나 푼다."""
    css = []
    for t in TABLES:
        with st.container(border=True):
            st.markdown(f"**{t}** · 예약석" if t in RES else f"**{t}**")
            row = st.columns(4)
            for i in range(4):
                sid = f"{t}{i + 1}"
                s = S["seats"][sid]
                bg, bd, fg = SEAT_STYLE.get(s["status"], SEAT_STYLE["empty"])
                if s["by"] == me and s["status"] != "empty":
                    bd = "#1f5fd6"
                sel = sid in picked
                if sel:
                    bg, bd, fg = "#d9f2e3", "#1f8a4c", "#14532d"
                tail = short(S, s, me)
                label = f"{'✓ ' if sel else ''}{sid}" + (f"\n{tail}" if tail else "")
                key = f"{mode}_{sid}"
                row[i].button(label, key=key, on_click=cb_pick, args=(mode, sid),
                              disabled=not (sel or pickable(sid)), width="stretch")
                css.append(f".st-key-{key} button{{background:{bg}!important;border:2px solid {bd}!important;"
                           f"min-height:58px;padding:2px 0;font-weight:700;font-size:13px;line-height:1.25}}"
                           f".st-key-{key} button *{{color:{fg}!important}}"
                           f".st-key-{key} button:disabled{{opacity:1!important;background:{bg}!important}}")
    html("<style>" + "".join(css) + "</style>")


def name(uid):
    return "다른 학생" if uid == "npc" else USERS[uid]["name"]


def battle_box(S, where):
    """가위바위보. 헤이영 카드와 좌석 QR 웹 양쪽에서 같은 판을 보여준다."""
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
    with st.container(border=True):
        html(f'<div class="kh"><b>진흥관 학생식당</b><span>{T(S["now"])}</span></div>')
        st.markdown("**1 · 메뉴 고르기**")
        fmt = lambda k: f"{core.MENU_BY_ID[k]['name']} {core.MENU_BY_ID[k]['price']:,}"
        st.pills("메뉴", [m["id"] for m in MENU if not m["side"]], key="pick_main",
                 on_change=cb_add_menu, args=("pick_main",), format_func=fmt)
        st.pills("사이드", [m["id"] for m in MENU if m["side"]], key="pick_side",
                 on_change=cb_add_menu, args=("pick_side",), format_func=fmt)
        cart = ss.get("cart", {})
        total = sum(core.MENU_BY_ID[k]["price"] * q for k, q in cart.items())
        if cart:
            c1, c2 = st.columns([3, 1], vertical_alignment="center")
            c1.markdown(" · ".join(f"{core.MENU_BY_ID[k]['name']} ×{q}" for k, q in cart.items()))
            c2.button("비우기", on_click=cb_clear_cart, key="cart_clear", width="stretch")
        st.markdown("**2 · 자리 고르기**")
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
        st.markdown("**3 · 학생증 태그 후 결제**")
        html(f'<div class="total">합계 {won(total)}</div>')
        st.button(f"{USERS[me]['name']} {USERS[me]['sid']} 결제하기", on_click=cb_checkout,
                  type="primary", width="stretch", disabled=bool(eat), key="pay")
        show_msg("kiosk")


def hey_view(S):
    me = ss.persona
    u, info = S["users"][me], USERS[me]
    seats = S["seats"].values()
    html('<div class="dev">헤이영 앱</div>')
    with st.container(border=True):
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
        in_battle = bool(b) and me in (b["a"], b["b"]) and (not b["done"] or ss.get("view") == "hey")
        if in_battle:
            bid = f"{b['seat']}-{b['a']}-{b['b']}"
            if not b["done"] and ss.get("battle_seen") != bid:
                ss.battle_seen = bid
                st.toast(f"{b['seat']} 자리 동시 예약! 가위바위보를 내주세요.")
            with st.container(border=True):
                battle_box(S, "hey")
        cn = cls_now(S, me)
        nxt = next((c for c in today(S, me) if c["start"] > S["now"]), None)
        state = f"수업 중 · {cn['name']} ~{T(cn['end'])}" if cn else "공강" + (f" · 다음 수업 {T(nxt['start'])}" if nxt else "")
        ns = "예약 정지" if u["banned"] else f"노쇼 {u['no_show']}/3"
        html(f"<b>{esc(state)}</b><br><span style='font-size:12.5px;color:#5b646e'>{ns} · 오늘 취소 {u['cancels']}/3</span>")
        if u["banned"]:
            st.error("노쇼 3회로 7일 동안 예약할 수 없어요. 키오스크 주문과 자리 선택은 그대로 돼요.")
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
        hopts = [] if (res or eat or in_battle) else [sid for sid in SEAT_IDS if sid[0] in RES and S["seats"][sid]["status"] == "empty"]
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
            if not c["ok"]:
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
    b = S["battle"]
    players = (b["a"], b["b"]) if b else ()
    show_battle = bool(b) and (me in players or (ss.qr_seat == b["seat"] and not b["done"]))
    seat = b["seat"] if show_battle else ss.qr_seat
    html('<div class="dev">좌석 QR 웹</div>')
    with st.container(border=True):
        html(f'<div class="url">jinheung-seat.kr/qr/<b>{seat}</b></div><div class="qh">진흥관 자리 체크<small>{USERS[me]["name"]}님</small></div>')
        if show_battle:
            battle_box(S, "qr")
            return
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
    st.radio("보여줄 화면", list(VIEWS), key="view", format_func=VIEWS.get)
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
        _, mid, _ = st.columns([1, 2, 1])
        with mid:
            views[ss.view](S)


main()
