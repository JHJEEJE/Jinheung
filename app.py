"""진흥관 학식 좌석 연동 프로토타입 (Streamlit)

실행: streamlit run app.py
같은 주소로 들어온 모든 기기가 서버의 좌석 상태 하나를 함께 쓰고,
화면은 2초마다 새로 받아 온다.
"""
import time
from html import escape as esc

import streamlit as st

import core
from core import HANDS, MENU, RES, SEAT_IDS, TABLES, UIDS, USERS, T, hand, won

st.set_page_config(page_title="진흥관 학식 좌석 연동 프로토타입", page_icon="🍚", layout="wide")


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

STYLE = """
<style>
.block-container{padding-top:1.6rem;max-width:1320px}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 2px}
.chip{border-radius:999px;padding:3px 11px;font-size:13px;font-weight:600;border:1.5px solid transparent}
.c-empty{background:#fff;border-color:#9aa3ad;color:#1b1f24}
.c-eating{background:#3a4149;color:#fff}
.c-reserved{background:#ffe3c4;border-color:#e8711c;color:#8a4300}
.c-unsure{background:#fff;border:1.5px dashed #c62b2b;color:#8f1d1d}
.c-battle{background:#f3e6ff;border-color:#8a3ffc;color:#5a1fb0}
.c-mine{background:#1f5fd6;color:#fff}
.c-wait{background:#fff6dc;border-color:#e3c46a;color:#7a5a00}
.clock{font-size:40px;font-weight:700;font-variant-numeric:tabular-nums;line-height:1}
.badge{font-size:12px;font-weight:700;border-radius:999px;padding:2px 10px;background:#e3f3ea;color:#145a32;border:1px solid #9fd3b4;vertical-align:middle}
.dev{font-weight:700;font-size:15px;margin-bottom:2px}
.dev small{font-weight:400;color:#5b646e;margin-left:6px}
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
.seat.chk{outline:2px dashed #c62b2b;outline-offset:1px}
.kh{background:#15181c;color:#fff;border-radius:10px;padding:10px 14px;display:flex;justify-content:space-between;align-items:center}
.kh b{font-size:18px}
.hh{background:#1f5fd6;color:#fff;border-radius:10px;padding:10px 14px;display:flex;justify-content:space-between;align-items:center}
.hh small{display:block;opacity:.8;font-size:11px}
.url{background:#eef0f3;border-radius:8px;padding:5px 10px;font-size:12.5px;color:#5b646e}
.qh{color:#e8711c;font-weight:700;font-size:20px;margin:6px 0}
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
</style>
"""
st.markdown(STYLE, unsafe_allow_html=True)

LABEL = {"empty": "빈자리", "eating": "식사중", "reserved": "예약중", "battle": "가위바위보 중", "unsure": "현장 확인 필요"}
SRC_CLS = {"키오스크": "k", "헤이영": "h", "좌석 웹": "w", "시스템": "s"}


def say(where, res):
    if res:
        ss.msg[where] = res


def show_msg(where):
    m = ss.msg.get(where)
    if not m:
        return
    typ, text = m
    {"ok": st.success, "bad": st.error, "info": st.info}.get(typ, st.info)(text)


# ---------------------------------------------------------------- 콜백
def cb_advance(n):
    store.advance(n)


def cb_auto():
    store.toggle_auto()


def cb_new(mode, day=None):
    store.new_session(mode, day)
    ss.msg = {}
    ss.consent_ask = None
    for k in list(ss.keys()):
        if k.startswith("q_") or k in ("k_sel", "h_sel"):
            del ss[k]


def cb_clash():
    store.set_clash(ss.clash_sel)


def cb_loc():
    store.set_loc(ss.persona, ss.gps)


def cb_checkout():
    cart = {m["id"]: ss.get(f"q_{m['id']}", 0) for m in MENU}
    res = store.checkout(ss.persona, cart, list(ss.get("k_sel", [])))
    say("kiosk", res)
    if res[0] == "ok":
        for m in MENU:
            ss[f"q_{m['id']}"] = 0
        ss.k_sel = []


def do_hey(act, sid):
    if act == "reserve":
        res = store.hey_reserve(ss.persona, sid)
    else:
        res = store.hey_clash(ss.persona, sid)
    say("hey", res)
    if res and res[0] != "bad":
        ss.h_sel = None
        if store.S["battle"] and not store.S["battle"]["done"]:
            ss.qr_seat = store.S["battle"]["seat"]


def cb_hey(act):
    sid = ss.get("h_sel")
    if store.S["users"][ss.persona]["consent"] is None:
        ss.consent_ask = (act, sid)  # 동의 화면에서는 자리 선택 상자가 사라지므로 미리 기억
        return
    do_hey(act, sid)


def cb_consent(v):
    act = ss.consent_ask
    ss.consent_ask = None
    store.set_consent(ss.persona, v)
    if not v:
        say("hey", ("info", "위치 확인 없이는 예약만 막혀요. 나중에 언제든 동의할 수 있어요."))
        return
    if act:
        do_hey(*act)


def cb_toggle_consent():
    u = store.S["users"][ss.persona]
    store.set_consent(ss.persona, not u["consent"])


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


def cb_qr_seat():
    if ss.qr_seat is None:  # 같은 자리를 다시 눌러도 선택이 풀리지 않게
        ss.qr_seat = ss.get("qr_last", "A2")
    ss.qr_last = ss.qr_seat
    ss.msg.pop("qr", None)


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


def seat_map(S, me, picked=()):
    out = ['<div class="map">']
    for t in TABLES:
        res = t in RES
        out.append(f'<div class="tbl{" res" if res else ""}"><div class="tname">{t}{"<em>예약석</em>" if res else ""}</div><div class="tg">')
        for i in range(1, 5):
            s = S["seats"][f"{t}{i}"]
            cls = f"seat s-{s['status']}"
            if s["by"] == me:
                cls += " mine"
            if s["check"] or s["id"] in picked:
                cls += " chk"
            out.append(f'<div class="{cls}"><b>{s["id"]}</b><small>{esc(short(S, s, me))}</small></div>')
        out.append("</div></div>")
    out.append("</div>")
    return "".join(out)


def html(x):
    st.markdown(x, unsafe_allow_html=True)


# ---------------------------------------------------------------- 기기 화면
def kiosk_view(S):
    me = ss.persona
    u = S["users"][me]
    res = next((s for s in S["seats"].values() if s["by"] == me and s["status"] == "reserved"), None)
    eat = [s for s in S["seats"].values() if s["by"] == me and s["status"] == "eating"]
    html('<div class="dev">① 키오스크<small>진흥관 1층 식당 입구</small></div>')
    with st.container(border=True):
        html(f'<div class="kh"><b>진흥관 학생식당</b><span>{T(S["now"])}</span></div>')
        st.markdown("**1 · 메뉴 고르기**")
        for group in (False, True):
            items = [m for m in MENU if m["side"] == group]
            if group:
                st.caption("사이드")
            cols = st.columns(2)
            for i, m in enumerate(items):
                with cols[i % 2]:
                    st.number_input(f"{m['name']} {won(m['price'])}", 0, 9, key=f"q_{m['id']}", step=1)
        total = sum(m["price"] * ss.get(f"q_{m['id']}", 0) for m in MENU)
        st.markdown("**2 · 자리 고르기**")
        if eat:
            st.info(f"지금 {', '.join(s['id'] for s in eat)} 자리에서 식사 중이에요.")
        else:
            if res:
                st.info(f"헤이영 예약석 {res['id']}이 자동으로 배정돼요. 일행이 있으면 3자리까지 더 고르세요.")
            opts = [sid for sid in SEAT_IDS if S["seats"][sid]["status"] in ("empty", "unsure")]
            ss.k_sel = [x for x in ss.get("k_sel", []) if x in opts]
            html(seat_map(S, me, ss.k_sel))
            if any(s["status"] == "unsure" for s in S["seats"].values()):
                st.caption("빨간 점선 자리는 '현장 확인 필요'예요. 직접 보고 비어 있으면 골라서 앉아도 돼요.")
            mx = 4 - (1 if res else 0)
            if len(ss.k_sel) > mx:
                ss.k_sel = ss.k_sel[:mx]
            st.pills(f"앉을 자리 · 일행 포함 최대 4자리 ({len(ss.k_sel) + (1 if res else 0)}/4)", opts,
                     selection_mode="multi", key="k_sel")
        st.markdown("**3 · 학생증 태그 후 결제**")
        st.button(f"{USERS[me]['name']} {USERS[me]['sid']} · {won(total)} 결제", on_click=cb_checkout,
                  type="primary", width="stretch", disabled=bool(eat), key="pay")
        show_msg("kiosk")


def hey_view(S):
    me = ss.persona
    u, info = S["users"][me], USERS[me]
    seats = S["seats"].values()
    html('<div class="dev">② 헤이영 앱<small>학생 폰</small></div>')
    with st.container(border=True):
        html(f'<div class="hh"><div><small>동국대학교 WISE</small><b>{info["name"]}</b> {info["sid"]}</div><span>헤이영 · 모의 연동</span></div>')
        chk = next((s for s in seats if s["by"] == me and (s["check"] or s["status"] == "unsure")), None)
        if chk:
            st.error(f"**{chk['id']} 자리 쓰고 계세요?** " + (
                f"다른 학생이 자리가 비었는지 물어봤어요. {T(chk['check']['deadline'])}까지 답이 없으면 '현장 확인 필요'로 표시돼요."
                if chk["check"] else "응답이 없어서 '현장 확인 필요'로 표시됐어요. 아직 먹고 있으면 알려주세요."))
            a, b = st.columns(2)
            a.button("아직 먹는 중", on_click=cb_respond, args=(chk["id"], True), key="r1", width="stretch", type="primary")
            b.button("다 먹었어요", on_click=cb_respond, args=(chk["id"], False), key="r2", width="stretch")
        cn = cls_now(S, me)
        nxt = next((c for c in today(S, me) if c["start"] > S["now"]), None)
        state = f"수업 중 · {cn['name']} ~{T(cn['end'])}" if cn else "공강" + (f" · 다음 수업 {T(nxt['start'])}" if nxt else "")
        ns = "예약 정지" if u["banned"] else f"노쇼 {u['no_show']}/3"
        st.markdown(f"**{state}**  \n<span style='font-size:12.5px;color:#5b646e'>시간표 연동 · {ns} · 오늘 취소 {u['cancels']}/3</span>", unsafe_allow_html=True)
        if u["banned"]:
            st.error("노쇼 3회로 7일 동안 예약이 막혔어요. 키오스크 주문과 자리 선택은 그대로 돼요. 노쇼 기록은 학기마다 초기화돼요.")
        elif u["no_show"] == 2:
            st.warning("노쇼 2회예요. 한 번 더 늦으면 7일 동안 예약이 정지돼요. (학기마다 초기화)")
        with st.expander(f"오늘 시간표 ({S['day']})"):
            tt = today(S, me)
            if tt:
                html('<ul class="tt">' + "".join(
                    f'<li class="{"now" if c is cn or (cn and c["start"] == cn["start"]) else "past" if S["now"] >= c["end"] else ""}">'
                    f'{T(c["start"])}–{T(c["end"])} · {esc(c["name"])} <small>{esc(c["room"])}</small></li>' for c in tt) + "</ul>")
            else:
                st.caption("오늘은 수업이 없어요.")
        loc = ("캠퍼스 안 확인됨" if u["loc"] == "in" else "캠퍼스 밖") if u["consent"] else "위치 확인 안 함" if u["consent"] is False else "예약할 때 확인해요"
        c1, c2 = st.columns([3, 2])
        c1.caption(f"위치 확인 (예약 전용) · **{loc}**")
        if u["consent"] is not None:
            c2.button("동의 철회" if u["consent"] else "동의하기", on_click=cb_toggle_consent, key="tc")

        walk = sum(1 for s in seats if s["status"] == "empty" and s["id"][0] not in RES)
        resv = sum(1 for s in seats if s["status"] == "empty" and s["id"][0] in RES)
        uns = sum(1 for s in seats if s["status"] == "unsure")
        st.markdown("**진흥관 식당 실시간 좌석** · 전체 24석")
        html(f'<div class="trio"><div>현장 빈자리<b>{walk}석</b>A~D 바로 앉기</div><div>예약 가능 좌석<b>{resv}석</b>E·F 예약 전용</div>'
             f'<div class="unk">현장 대기시간<b>미측정</b>줄 자료 없음</div></div>')
        html(seat_map(S, me))
        st.caption("빈자리가 많아도 결제·배식 줄은 길 수 있어요. 줄 대기시간은 현장 관찰 자료를 넣으면 표시해요." + (f" 현장 확인 필요 {uns}석." if uns else ""))

        res = next((s for s in seats if s["by"] == me and s["status"] == "reserved"), None)
        eat = [s for s in seats if s["by"] == me and s["status"] == "eating"]
        b = S["battle"]
        if ss.consent_ask:
            st.info("**캠퍼스 안에 있는지 확인해도 될까요?**  \n예약 버튼을 누르는 순간에만 캠퍼스 안인지 한 번 확인해요. 위치 기록은 저장하지 않아요. "
                    "동의하지 않으면 예약만 막히고 좌석 보기·키오스크 주문·좌석 QR은 그대로 써요.")
            a, bb = st.columns(2)
            a.button("동의하고 예약", on_click=cb_consent, args=(True,), key="cs1", type="primary", width="stretch")
            bb.button("동의 안 함", on_click=cb_consent, args=(False,), key="cs2", width="stretch")
        elif b and not b["done"] and me in (b["a"], b["b"]):
            other = USERS[b["b"] if b["a"] == me else b["a"]]["name"]
            st.warning(f"**{b['seat']} 동시 예약 발생** · {other}님과 같은 순간에 예약했어요. 좌석 웹에서 가위바위보로 정해요.")
        elif res:
            st.success(f"**내 예약 · {res['rule']} 규칙**  \n{res['id']} 자리 · 만료 {T(res['until'])} · {res['until'] - S['now']}분 남음  \n만료 전에 자리 QR을 찍거나 키오스크에서 주문하세요")
            st.button("예약 취소하기", on_click=cb_cancel, key="hc")
        elif eat:
            st.info(f"{', '.join(s['id'] for s in eat)} 자리에서 식사 중 · {S['now'] - eat[0]['since']}분째  \n다 먹으면 자리 QR에서 '밥 다 먹었어요'를 눌러주세요.")
        else:
            with store.lock:
                c = store.can_reserve(me)
            opts = [sid for sid in SEAT_IDS if sid[0] in RES and S["seats"][sid]["status"] == "empty"]
            if ss.get("h_sel") not in opts:
                ss.h_sel = None
            st.pills("예약석(E·F)에서 빈자리 고르기", opts, key="h_sel")
            st.caption(("✅ " if c["ok"] else "⛔ ") + c["msg"])
            picked = ss.h_sel is not None
            a, bb = st.columns(2)
            a.button("예약하기", on_click=cb_hey, args=("reserve",), key="hr", type="primary",
                     disabled=not (c["ok"] and picked), width="stretch")
            bb.button("동시 예약 상황 보기", on_click=cb_hey, args=("clash",), key="hx",
                      disabled=not (c["ok"] and picked and not b), width="stretch",
                      help="혼자 시연할 때 가상의 다른 학생이 같은 순간에 누른 상황을 만들어요")
        show_msg("hey")


def qr_view(S):
    me = ss.persona
    b = S["battle"]
    html('<div class="dev">③ 좌석 QR 웹<small>테이블에 붙은 QR → 브라우저</small></div>')
    with st.container(border=True):
        html(f'<div class="url">jinheung-seat.kr/qr/<b>{b["seat"] if b else ss.qr_seat}</b></div><div class="qh">진흥관 자리 체크 <small style="font-size:13px;color:#5b646e">{USERS[me]["name"]}님</small></div>')
        if b:
            A, B = USERS[b["a"]]["name"], USERS[b["b"]]["name"]
            st.markdown(f"**{b['seat']} 자리 동시 예약 · 가위바위보**")
            html(f'<div class="vs">{A}<em>VS</em>{B}</div>')
            if b["done"]:
                d = b["done"]
                W, L = USERS[d["winner"]]["name"], USERS[d["loser"]]["name"]
                why = f"{L}님이 10초 안에 내지 않아서 자동으로 졌어요." if d["timeout"] else f"{A} {hand(b['last']['me'])} : {hand(b['last']['opp'])} {B}"
                st.success(f"**{W}님이 {b['seat']} 자리를 가져갔어요**  \n{why}  \n{L}님에게는 남은 예약석을 헤이영으로 안내해요.")
                st.button("확인", on_click=cb_close_battle, key="bc", width="stretch")
            else:
                left = max(0, int(b["deadline"] - time.time()))
                st.markdown(f"{b['round']}판째 · **{left}초** 안에 " + ("각자 폰에서 내주세요" if b["real"] else f"{A}님이 내주세요"))
                if b["last"]:
                    st.caption(f"비겼어요! {hand(b['last']['me'])} : {hand(b['last']['opp'])} · 한 번 더")
                player = me in (b["a"], b["b"]) if b["real"] else me == b["a"]
                mine = b["picks"].get(me) if b["real"] else None
                if not player:
                    st.info(f"{A}님과 {B}님이 내는 중이에요. 이 기기는 구경만 할 수 있어요.")
                elif mine:
                    st.info(f"{hand(mine)} 냈어요. 상대를 기다리는 중…")
                else:
                    cols = st.columns(3)
                    for col, k in zip(cols, ("scissors", "rock", "paper")):
                        col.button(hand(k), on_click=cb_play, args=(k,), key=f"p_{k}", width="stretch")
                st.caption("실시간 연동 · 두 사람이 모두 내면 결과가 두 폰에 동시에 떠요. 10초 안에 안 내면 져요."
                           if b["real"] else "상대는 자기 폰에서 동시에 내는 중이에요. 시연에서는 무작위로 내요.")
            return
        if ss.get("qr_seat") not in SEAT_IDS:
            ss.qr_seat = "A2"
        st.pills("어느 자리 QR을 찍었나요?", SEAT_IDS, key="qr_seat", on_change=cb_qr_seat)
        s = S["seats"][ss.qr_seat]
        detail = "지금 아무도 쓰지 않는 자리예요"
        whos = lambda by: "내가" if by == me else ("다른 학생이" if by == "npc" else USERS[by]["name"] + "님이")
        if s["status"] == "eating":
            detail = f"{whos(s['by'])} {S['now'] - s['since']}분째 식사 중" + (" · 일행 자리" if s["group"] else "") + (
                f" · 확인 요청 중 ({T(s['check']['deadline'])}까지)" if s["check"] else "")
        elif s["status"] == "reserved":
            detail = ("내" if s["by"] == me else ("다른 학생" if s["by"] == "npc" else USERS[s["by"]]["name"] + "님")) + f" 예약 · 만료 {T(s['until'])}"
        elif s["status"] == "unsure":
            detail = f"{s['why']} · 비어 있으면 '밥 먹고있어요'로 앉을 수 있어요"
        html(f'<div class="big s-{s["status"]}"><div class="id">{s["id"]}</div><b>{LABEL[s["status"]]}</b><br><small>{esc(detail)}</small></div>')
        u = S["users"][me]
        ok = bool(u["order"] and S["now"] - u["order"]["time"] <= core.ORDER_VALID)
        if ok:
            st.caption(f"주문 확인됨 · {USERS[me]['name']} #{u['order']['no']} ({T(u['order']['time'])} 주문)")
        else:
            st.caption(f"⛔ {USERS[me]['name']}님은 오늘 주문 내역이 없어요. 주문한 학생만 버튼을 쓸 수 있어요.")
        st.button("밥 먹고있어요", on_click=cb_qr, args=("eat",), key="qe", type="primary", disabled=not ok, width="stretch")
        grp = [x for x in S["seats"].values() if s["group"] and x["by"] == me and x["status"] == "eating" and x["group"] == s["group"]]
        if s["status"] == "eating" and s["by"] == me and len(grp) > 1:
            a, bb = st.columns(2)
            a.button("내 자리만 비우기", on_click=cb_qr, args=("done", False), key="qd1", width="stretch")
            bb.button("일행 자리 모두 비우기", on_click=cb_qr, args=("done", True), key="qd2", width="stretch")
        else:
            st.button("밥 다 먹었어요", on_click=cb_qr, args=("done", False), key="qd", disabled=not ok, width="stretch")
        if s["status"] == "eating" and s["by"] != me:
            st.button(f"확인 요청 중 · {T(s['check']['deadline'])}까지 응답 대기" if s["check"] else "실제로 비어 있나요? 자리 확인 요청",
                      on_click=cb_qr, args=("check",), key="qc", disabled=not ok or bool(s["check"]), width="stretch")
        show_msg("qr")


def log_html(S, n=60):
    return '<ul class="log">' + "".join(
        f'<li><span>{T(l["t"])}</span><span class="src {SRC_CLS.get(l["src"], "s")}">{esc(l["src"])}</span><span>{esc(l["text"])}</span></li>'
        for l in S["log"][:n]) + "</ul>"


def rules():
    st.markdown(f"""
**예약 만료 규칙**

| 상황 | 예약 가능 | 만료 시각 | 예시 |
|---|---|---|---|
| 공강 | 언제든 | 예약 시각 + {core.HOLD_FREE}분 | 금 12:00 예약 → 12:10 |
| 수업 직전 | 종료 {core.OPEN_BEFORE}분 전부터 | 수업 종료 + {core.HOLD_AFTER}분 | 월 13:25 예약 → 13:40 |
| 수업 중 | 불가 | – | 월 11:50 → 13:25부터 |

좌석 칸 · 헤이영 내 예약 · 좌석 웹 · 로그에 같은 만료 시각이 나와요. 만료 시각이 되면 세 화면 모두 빈자리로 바뀌어요.

**좌석 화면 표시 기준**
- 현장 빈자리: A~D 테이블에서 지금 비어 있는 자리
- 예약 가능 좌석: E·F 예약 전용 8석 중 비어 있는 자리
- 현장 대기시간: 결제·배식 줄 자료가 없어서 '미측정'. 빈자리가 많아도 줄은 길 수 있음

**퇴석 처리**
- 기본: 좌석 QR에서 찍은 내 자리만 비움. 일행 자리를 한꺼번에 비우려면 '일행 자리 모두 비우기'를 따로 누름
- 무응답: 확인 요청 3분 무응답이나 식사 40분 무응답이면 빈자리로 바꾸지 않고 '현장 확인 필요'. 현장 학생은 키오스크와 좌석 QR로 앉을 수 있고 헤이영 예약은 불가

**기타 규칙**
- 위치 확인: 첫 예약 때 동의, 예약하는 순간 캠퍼스 안인지만 확인. 미동의면 예약만 막힘
- 도착 확인: 자리 QR '밥 먹고있어요' 또는 키오스크 주문
- 노쇼 (모의 운영 규칙): 만료까지 안 오면 자동 취소 + 1회, 3회면 7일 예약 정지, 학기마다 초기화
- 직접 취소: 노쇼로 세지 않고 하루 3번까지
- 동시 예약 (모의 운영 규칙): 같은 자리를 거의 동시에 누르면 아래 방식으로 정함. 기기 간 반영 시간 때문에 다른 기기끼리는 {core.CLASH_SEC}초 안을 동시로 봄
- 좌석 웹 버튼: 오늘 주문한 학생만 (주문 후 60분 안)
- 예약석: E·F 8석(전체 1/3)만 예약, 나머지는 현장 이용
""")


# ---------------------------------------------------------------- 사이드바 (기기별 설정)
with st.sidebar:
    st.header("이 기기 설정")
    st.radio("이 기기 화면", ["all", "kiosk", "hey", "qr"], key="view",
             format_func={"all": "세 화면 모두", "kiosk": "① 키오스크", "hey": "② 헤이영", "qr": "③ 좌석 QR"}.get)
    st.radio("체험할 학생", UIDS, key="persona", horizontal=True, format_func=lambda k: USERS[k]["name"],
             help="기기마다 다른 학생을 고르면 실제로 겹치는 예약을 만들 수 있어요")
    st.caption("희찬: 실제 시간표 · 민수: 공강 · 지은: 매일 11:00–12:15 수업 · 도윤: 노쇼 2회")
    ss.gps = store.S["users"][ss.persona]["loc"]
    st.selectbox("모의 GPS", ["in", "out"], key="gps", on_change=cb_loc,
                 format_func={"in": "캠퍼스 안", "out": "캠퍼스 밖"}.get)
    st.divider()
    st.subheader("운영 (모든 기기 공통)")
    with st.popover("새로 시작하기", width="stretch"):
        st.warning("접속한 모든 기기의 좌석 상태가 처음으로 돌아가요.")
        day = st.selectbox("시연 요일", core.DAYS, key="new_day")
        st.button(f"시연 모드로 시작 ({day}요일 11:50)", on_click=cb_new, args=("demo", day), width="stretch", type="primary")
        st.button("현장 모드로 시작 (실제 시각 · 가상 학생 없음)", on_click=cb_new, args=("field",), width="stretch")
    st.caption("같은 주소로 들어온 기기는 모두 같은 좌석 상태를 봐요. 서버가 다시 켜지면 처음 상태로 돌아가요.")


# ---------------------------------------------------------------- 본문 (2초마다 새로 받기)
@st.fragment(run_every=2)
def main():
    S = store.snapshot()
    demo = S["mode"] == "demo"
    html(f'<h2 style="margin:0">진흥관 학식 좌석 연동 프로토타입 <span class="badge">실시간 연동</span></h2>'
         f'<div style="color:#5b646e;font-size:13px">키오스크 주문 → 자리 선택 → 헤이영 실시간 좌석 · 예약 → 좌석 QR 체크 · '
         f'{"시연 모드 · " + S["day"] + "요일" if demo else "현장 모드 · 실제 시각(KST) · " + S["day"] + "요일 · 가상 학생 없음"}</div>')
    c = st.columns([1.3, 0.8, 0.8, 0.9, 1.4, 5], vertical_alignment="center")
    c[0].markdown(f'<div class="clock">{T(S["now"])}</div>', unsafe_allow_html=True)
    if demo and ss.view == "all":
        c[1].button("+1분", on_click=cb_advance, args=(1,), key="a1", width="stretch")
        c[2].button("+5분", on_click=cb_advance, args=(5,), key="a5", width="stretch")
        c[3].button("+30분", on_click=cb_advance, args=(30,), key="a30", width="stretch")
        c[4].button("자동 멈춤" if S["clock"]["speed"] else "자동 진행", on_click=cb_auto, key="au", width="stretch",
                    type="primary" if S["clock"]["speed"] else "secondary", help="2초 = 1분")
    if demo and ss.view != "all":
        st.caption("시간 조작은 '세 화면 모두' 화면(발표용 노트북)에서 해요.")
    seats = S["seats"].values()
    cnt = lambda k: sum(1 for s in seats if s["status"] == k)
    html(f'<div class="chips"><span class="chip c-empty">빈자리 {cnt("empty")}</span><span class="chip c-eating">식사중 {cnt("eating")}</span>'
         f'<span class="chip c-reserved">예약중 {cnt("reserved")}</span><span class="chip c-unsure">확인 필요 {cnt("unsure")}</span>'
         f'<span class="chip c-battle">가위바위보 {cnt("battle")}</span><span class="chip c-wait">현장 대기시간 미측정</span>'
         f'<span class="chip c-mine">내 자리 = 파란 테두리</span></div>')

    views = {"kiosk": kiosk_view, "hey": hey_view, "qr": qr_view}
    if ss.view == "all":
        with st.expander("체험 순서", expanded=False):
            st.markdown("""
1. **핵심 시연** 11:50 F2 예약중(다른 학생 · 만료 11:53) → +5분 → 키오스크·헤이영·좌석 웹 F2 빈자리 · 로그 확인
2. 희찬(월) 11:50 수업 중 예약 불가 사유 확인 → +30분 3번 · +5분 → 13:25 수업 직전 예약 → 만료 13:40
3. 희찬(금) 공강 → E·F 빈자리 고르면 예약 버튼 활성화 → 만료 = 예약 시각 + 10분
4. 민수 모의 GPS 캠퍼스 밖 → 예약 막힘
5. 민수 키오스크 일행 3자리 → 좌석 웹 '내 자리만 비우기'와 '일행 자리 모두 비우기' 비교
6. 좌석 웹 A2 확인 요청 → '아직 먹는 중' / D1 확인 요청 → 3분 무응답 → '현장 확인 필요'
7. 도윤(노쇼 2회) 예약 후 시간 경과 → 예약 정지 (모의 운영 규칙)
8. 동시 예약 처리 방식 바꿔 보기: 가위바위보 / 먼저 누른 사람
9. **실시간 연동** 폰 2대에서 같은 주소 열기 → 각자 다른 학생 고르기 → 같은 E·F 자리를 3초 안에 예약 → 두 폰에서 가위바위보
""")
        cols = st.columns(3)
        for col, k in zip(cols, ("kiosk", "hey", "qr")):
            with col:
                views[k](S)
        l, r = st.columns([1.3, 1])
        with l:
            st.subheader("실시간 동기화 로그")
            html(log_html(S))
        with r:
            st.subheader("적용된 규칙")
            ss.clash_sel = S["clash"]
            st.radio("동시 예약 처리 비교", ["rps", "first"], key="clash_sel", on_change=cb_clash, horizontal=True,
                     format_func={"rps": "가위바위보 (팀 설계안)", "first": "먼저 누른 사람 (비교안)"}.get)
            with st.expander("규칙 전체 보기"):
                rules()
    else:
        _, mid, _ = st.columns([1, 2, 1])
        with mid:
            views[ss.view](S)
            st.subheader("실시간 동기화 로그")
            html(log_html(S, 15))


main()
