"""진흥관 학식 좌석 연동 프로토타입 - 공유 상태와 운영 규칙.

서버 프로세스 하나가 Store 객체 하나를 들고 있고, 접속한 모든 기기(세션)가
같은 Store를 읽고 쓴다. 기기마다 다른 것은 '체험할 학생'과 화면 선택뿐이다.
"""
from __future__ import annotations

import copy
import random
import threading
import time
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))

# ---------------------------------------------------------------- 고정 자료
MENU = [
    {"id": "bom", "name": "봄동비빔밥", "price": 5500, "side": False},
    {"id": "ram", "name": "라면", "price": 2900, "side": False},
    {"id": "don", "name": "돈까스", "price": 6500, "side": False},
    {"id": "jey", "name": "제육덮밥", "price": 6500, "side": False},
    {"id": "cur", "name": "카레", "price": 6500, "side": False},
    {"id": "gug", "name": "한우국밥", "price": 7500, "side": False},
    {"id": "ten", "name": "치킨텐더", "price": 1500, "side": True},
    {"id": "bap", "name": "공기밥", "price": 1000, "side": True},
    {"id": "egg", "name": "계란", "price": 500, "side": True},
    {"id": "chz", "name": "치즈", "price": 500, "side": True},
]
MENU_BY_ID = {m["id"]: m for m in MENU}
TABLES = ["A", "B", "C", "D", "E", "F"]
APP_VERSION = "2026-12-14"  # 규칙·학생이 바뀌면 올려서 서버의 좌석 상태를 새로 만든다
RES = {"E", "F"}  # 예약 전용 테이블
SEAT_IDS = [f"{t}{i}" for t in TABLES for i in range(1, 5)]

HANDS = {"scissors": ("가위", "✌️"), "rock": ("바위", "✊"), "paper": ("보", "🖐️")}
BEATS = {"rock": "scissors", "scissors": "paper", "paper": "rock"}

HOLD_FREE = 10    # 공강 예약: 예약 시각 + 10분에 만료
OPEN_BEFORE = 30  # 수업 중: 끝나기 30분 전부터 예약 가능 (수업은 정각에 끝나지 않는 경우가 많음)
HOLD_AFTER = 30   # 수업 직전 예약: 수업 종료 + 30분에 만료 (늦게 끝나는 수업 고려)
CLASH_SEC = 3     # 다른 기기에서 3초 안에 같은 자리를 누르면 동시 예약
ORDER_VALID = 60  # 좌석 QR 버튼은 주문 후 60분 안에만
FAST = 0.5        # 자동 진행 속도: 2초 = 1분 (분/초)

DAYS = ["월", "화", "수", "목", "금"]
HC_TT = {  # 희찬 실제 시간표 (2026-2학기)
    "월": [{"name": "비즈니스디자인씽킹종합설계", "room": "B403", "start": 630, "end": 810},
          {"name": "e-비즈니스경영", "room": "진흥관 컴퓨터실A", "start": 900, "end": 1080}],
    "화": [{"name": "데이터베이스응용", "room": "진흥관 컴퓨터실B", "start": 630, "end": 810},
          {"name": "네트워크경영종합설계", "room": "B403", "start": 900, "end": 1080}],
    "수": [{"name": "경제학입문", "room": "B308", "start": 720, "end": 900}],
    "목": [{"name": "정보보안", "room": "B306", "start": 630, "end": 810},
          {"name": "데이터분석과공정개선", "room": "정보경영전산실습실", "start": 900, "end": 1080}],
    "금": [],
}


def every(c):
    return {d: ([c] if c else []) for d in DAYS}


USERS = {
    "hc": {"name": "희찬", "sid": "2020214565", "tt": HC_TT},
    "ms": {"name": "민수", "sid": "2021213302", "tt": every(None)},
    "je": {"name": "지은", "sid": "2022211847",
           "tt": every({"name": "회계원리", "room": "B205", "start": 660, "end": 735})},
    "dy": {"name": "도윤", "sid": "2020217719", "tt": every(None)},
    "jh": {"name": "준호", "sid": "2021219034", "tt": every(None)},  # 노쇼 3회로 예약 정지된 학생
}
BAN_DAYS = 7
# 시연용: 준호의 지난 노쇼 기록 (날짜, 자리, 예약 만료 시각)
JH_NOSHOW = [("12/8 (화)", "E2", "12:10"), ("12/10 (목)", "F1", "12:25"), ("12/11 (금)", "E4", "12:05")]
UIDS = list(USERS)


def T(m: int | None) -> str:
    if m is None:
        return "-"
    m %= 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def won(n: int) -> str:
    return f"{n:,}원"


def kst_now():
    d = datetime.now(KST)
    return d.hour * 60 + d.minute, "월화수목금토일"[d.weekday()]


def hand(k):
    label, emoji = HANDS[k]
    return f"{emoji} {label}"


# ---------------------------------------------------------------- 상태
def empty_seat(sid):
    return {"id": sid, "status": "empty", "by": None, "since": None, "since_ts": None,
            "until": None, "group": None, "check": None, "check_block": None,
            "leave_at": None, "rule": None, "why": None}


def fresh(mode="demo", day=None):
    seats = {sid: empty_seat(sid) for sid in SEAT_IDS}
    users = {k: {"no_show": 2 if k == "dy" else 0, "banned": False, "cancels": 0,
                 "order": None, "loc": "in", "consent": None, "ns_log": [], "ban_left": 0} for k in UIDS}
    users["jh"].update(no_show=3, banned=True, ban_left=BAN_DAYS - 2, consent=True,
                       ns_log=[{"day": d, "seat": st_, "until": u} for d, st_, u in JH_NOSHOW])
    k_min, k_day = kst_now()
    S = {"mode": mode, "now": 11 * 60 + 50, "day": day or "월", "seats": seats, "users": users,
         "clock": {"base": 11 * 60 + 50, "at": time.time(), "speed": 0.0},
         "battle": None, "order_seq": 101, "clash": "rps", "log": [], "rev": 0}
    if mode == "field":
        S["now"], S["day"] = k_min, k_day
        S["log"].append({"t": k_min, "src": "시스템",
                         "text": f"현장 모드 · 실제 시각({k_day}요일 {T(k_min)}) · 24석 모두 빈자리에서 운영을 시작해요."})
        return S

    def npc(sid, since, leave="rnd"):
        seats[sid].update(status="eating", by="npc", since=since,
                          leave_at=since + random.randint(25, 35) if leave == "rnd" else leave)
    npc("A1", 11 * 60 + 12, None); npc("A2", 11 * 60 + 35); npc("B1", 11 * 60 + 40); npc("B3", 11 * 60 + 40)
    npc("C2", 11 * 60 + 45); npc("D1", 11 * 60 + 30); npc("D4", 11 * 60 + 48); npc("E3", 11 * 60 + 42)
    seats["F2"].update(status="reserved", by="npc", until=11 * 60 + 53, since=11 * 60 + 48)
    S["log"].append({"t": S["now"], "src": "시스템",
                     "text": f"{S['day']}요일 11:50 · 다른 학생 8명이 식사 중이고 F2는 11:53까지 예약돼 있어요."})
    return S


def locked(fn):
    """공유 상태를 바꾸는 메서드: 잠금 → 시계 따라잡기 → 실행 → 변경 번호 올리기."""
    def wrap(self, *a, **kw):
        with self.lock:
            self.catch_up()
            r = fn(self, *a, **kw)
            self.S["rev"] += 1
            return r
    wrap.__name__ = fn.__name__
    return wrap


class Store:
    def __init__(self, mode="demo"):
        self.lock = threading.RLock()
        self.S = fresh(mode)

    # ---------- 공통
    def log(self, src, text):
        self.S["log"].insert(0, {"t": self.S["now"], "src": src, "text": text})
        del self.S["log"][80:]

    def nim(self, by):
        return "다른 학생" if by == "npc" else USERS[by]["name"] + "님"

    def who(self, by):
        return "다른 학생" if by == "npc" else USERS[by]["name"]

    def today(self, uid):
        return USERS[uid]["tt"].get(self.S["day"], [])

    def cls_now(self, uid):
        n = self.S["now"]
        return next((c for c in self.today(uid) if c["start"] <= n < c["end"]), None)

    def seat_of(self, uid, status=None):
        return next((s for s in self.S["seats"].values()
                     if s["by"] == uid and (status is None or s["status"] == status)), None)

    def my_seats(self, uid, status=None):
        return [s for s in self.S["seats"].values() if s["by"] == uid and (status is None or s["status"] == status)]

    def in_battle(self, uid):
        b = self.S["battle"]
        return bool(b and not b["done"] and uid in (b["a"], b["b"]))

    def clear(self, s):
        s.update({k: v for k, v in empty_seat(s["id"]).items() if k != "id"})

    def order_valid(self, uid):
        o = self.S["users"][uid]["order"]
        return bool(o and self.S["now"] - o["time"] <= ORDER_VALID)

    # ---------- 시계
    def clock_now(self):
        if self.S["mode"] == "field":
            return kst_now()[0]
        c = self.S["clock"]
        return int(c["base"] + (time.time() - c["at"]) * c["speed"])

    def catch_up(self):
        S, n = self.S, 0
        if S["mode"] == "field":
            k_min, k_day = kst_now()
            if k_day != S["day"] or k_min < S["now"] - 60:
                S["day"], S["now"] = k_day, k_min
                self.log("시스템", f"날짜가 바뀌어 {k_day}요일 {T(k_min)}로 맞췄어요.")
            target = k_min
        else:
            target = self.clock_now()
        while S["now"] < target and n < 720:
            S["now"] += 1
            self.tick()
            n += 1
        b = S["battle"]
        if b and not b["done"] and time.time() >= b["deadline"]:
            if b["real"]:
                pa, pb = b["picks"].get(b["a"]), b["picks"].get(b["b"])
                self.finish(b["a"] if pa and not pb else b["b"], True)
            else:
                self.finish(b["b"], True)

    def tick(self):
        S = self.S
        peak = 690 <= S["now"] < 810
        if S["mode"] == "demo" and random.random() < (0.55 if peak else 0.15):
            free = [s for s in S["seats"].values() if s["status"] == "empty" and s["id"][0] not in RES]
            if len(free) > 2:
                s = random.choice(free)
                s.update(status="eating", by="npc", since=S["now"],
                         leave_at=None if random.random() < 0.1 else S["now"] + random.randint(20, 35))
        for s in S["seats"].values():
            if s["status"] == "eating" and s["by"] == "npc" and s["leave_at"] and S["now"] >= s["leave_at"] and not s["check"]:
                self.clear(s)
                continue
            if s["status"] == "reserved" and S["now"] >= s["until"]:
                by, until = s["by"], s["until"]
                self.clear(s)
                if by == "npc":
                    self.log("시스템", f"{s['id']} 예약(다른 학생) 만료 {T(until)} → 자동 취소 → 키오스크·헤이영·좌석 웹 모두 {s['id']} 빈자리")
                    continue
                u = S["users"][by]
                u["no_show"] += 1
                u["ns_log"].append({"day": f"오늘 ({S['day']})", "seat": s["id"], "until": T(until)})
                t = f"{USERS[by]['name']}님 {s['id']} 예약 만료 {T(until)} → 자동 취소 → 세 화면 모두 {s['id']} 빈자리 · 노쇼 {u['no_show']}/3"
                if u["no_show"] >= 3:
                    u["banned"], u["ban_left"] = True, BAN_DAYS
                    t += " → 7일 예약 정지"
                self.log("시스템", t)
            elif s["status"] == "eating":
                if s["check"]:
                    if s["by"] == "npc" and S["now"] == s["check"]["at"] + 1 and S["now"] - s["since"] < 20:
                        s["check"], s["check_block"] = None, S["now"] + 10
                        self.log("헤이영", f"{s['id']} 자리 주인이 '아직 먹는 중'이라고 응답 → 확인 요청 취소")
                        continue
                    if S["now"] >= s["check"]["deadline"]:
                        self.log("시스템", f"{s['id']} 확인 요청에 3분 동안 응답 없음 → 빈자리로 바꾸지 않고 '현장 확인 필요' 표시")
                        s.update(status="unsure", check=None, why="확인 요청 3분 무응답")
                        continue
                el = S["now"] - s["since"]
                if el == 30:
                    self.log("헤이영", f"{self.who(s['by'])}님께 알림 \"아직 식사 중이세요?\" ({s['id']}, 30분 지남)")
                if el >= 40:
                    self.log("시스템", f"{s['id']} 40분 동안 응답 없음 ({self.who(s['by'])}) → '현장 확인 필요' 표시")
                    s.update(status="unsure", check=None, why="40분 무응답")

    @locked
    def advance(self, n):
        if self.S["mode"] == "field":
            return
        self.S["clock"] = {"base": self.S["now"] + n, "at": time.time(), "speed": self.S["clock"]["speed"]}
        self.catch_up()

    @locked
    def toggle_auto(self):
        if self.S["mode"] == "field":
            return
        sp = 0.0 if self.S["clock"]["speed"] else FAST
        self.S["clock"] = {"base": self.S["now"], "at": time.time(), "speed": sp}
        self.log("시스템", "자동 진행 시작 (2초 = 1분)" if sp else "자동 진행 멈춤")

    @locked
    def new_session(self, mode, day=None):
        rev = self.S["rev"]
        self.S = fresh(mode, day)
        self.S["rev"] = rev

    @locked
    def set_clash(self, v):
        self.S["clash"] = "first" if v == "first" else "rps"
        self.log("시스템", "동시 예약 처리 방식 → " + ("가위바위보(팀 설계안)" if self.S["clash"] == "rps" else "먼저 누른 사람(비교안)"))

    def snapshot(self):
        with self.lock:
            self.catch_up()
            return copy.deepcopy(self.S)

    # ---------- 예약 규칙
    def can_reserve(self, uid):
        S, u = self.S, self.S["users"][uid]
        if u["banned"]:
            return {"ok": False, "msg": f"노쇼 3회로 예약이 정지됐어요. {u['ban_left']}일 뒤에 다시 예약할 수 있어요."}
        if u["cancels"] >= 3:
            return {"ok": False, "msg": "오늘 직접 취소를 3번 해서 내일부터 다시 예약할 수 있어요."}
        r = self.seat_of(uid, "reserved")
        if r:
            return {"ok": False, "msg": f"이미 {r['id']} 자리를 예약했어요."}
        e = self.seat_of(uid, "eating")
        if e:
            return {"ok": False, "msg": f"지금 {e['id']} 자리에서 식사 중이에요."}
        if self.in_battle(uid):
            return {"ok": False, "msg": "가위바위보가 진행 중이에요."}
        if u["consent"] is False:
            return {"ok": False, "msg": "위치 확인에 동의해야 예약할 수 있어요. 좌석 보기·키오스크 주문·QR은 그대로 돼요."}
        if u["consent"] and u["loc"] == "out":
            return {"ok": False, "msg": "캠퍼스 밖에서는 예약할 수 없어요. 캠퍼스 안으로 들어와서 다시 해주세요."}
        c = self.cls_now(uid)
        if c:
            open_at = c["end"] - OPEN_BEFORE
            if S["now"] < open_at:
                return {"ok": False, "msg": f"지금은 {c['name']} 수업 중이라 예약할 수 없어요. 수업이 {T(c['end'])}에 끝나서 {T(open_at)}부터 예약할 수 있어요."}
            until = c["end"] + HOLD_AFTER
            return {"ok": True, "until": until, "rule": "수업 직전",
                    "msg": f"수업 직전 예약이에요. 만료 {T(until)} (수업 종료 {T(c['end'])} + {HOLD_AFTER}분)"}
        until = S["now"] + HOLD_FREE
        return {"ok": True, "until": until, "rule": "공강",
                "msg": f"공강 예약이에요. 만료 {T(until)} (예약 시각 {T(S['now'])} + {HOLD_FREE}분)"}

    def _reserve(self, uid, sid, src="헤이영"):
        c = self.can_reserve(uid)
        if not c["ok"]:
            return c
        self.S["seats"][sid].update(status="reserved", by=uid, until=c["until"], since=self.S["now"],
                                    since_ts=time.time(), rule=c["rule"])
        self.log(src, f"{USERS[uid]['name']}님이 {sid} 예약 · {c['rule']} 규칙 · 만료 {T(c['until'])} → 키오스크·좌석 웹에 '{sid} 예약중 ~{T(c['until'])}' 표시")
        return c

    @locked
    def set_loc(self, uid, v):
        self.S["users"][uid]["loc"] = "out" if v == "out" else "in"

    @locked
    def set_consent(self, uid, v):
        self.S["users"][uid]["consent"] = bool(v)
        self.log("헤이영", f"{USERS[uid]['name']}님 위치 확인 {'동의' if v else '거부/철회'}")

    @locked
    def hey_reserve(self, uid, sid):
        S = self.S
        s = S["seats"].get(sid) if sid else None
        # 다른 기기에서 거의 같은 순간에 같은 자리를 누른 경우
        if (s and s["status"] == "reserved" and s["by"] in UIDS and s["by"] != uid
                and time.time() - (s["since_ts"] or 0) <= CLASH_SEC):
            me = self.can_reserve(uid)
            if not me["ok"]:
                return ("bad", me["msg"])
            opp, A, B = s["by"], USERS[uid]["name"], USERS[s["by"]]["name"]
            if S["clash"] == "first":
                self.log("헤이영", f"{A}·{B}님 {sid} 동시 예약 (기기 2대) → 비교안: 먼저 도착한 {B}님 예약 유지, {A}님은 다른 예약석 안내")
                return ("bad", f"{B}님이 {time.time() - s['since_ts']:.1f}초 먼저 눌러서 {sid}를 가져갔어요. 다른 예약석을 골라주세요.")
            self.clear(s)
            s["status"] = "battle"
            S["battle"] = {"seat": sid, "a": uid, "b": opp, "round": 1, "deadline": time.time() + 10,
                           "last": None, "done": None, "real": True, "picks": {}}
            self.log("헤이영", f"{A}·{B}님이 서로 다른 기기에서 {sid}를 3초 안에 예약 → 두 사람 헤이영 예약 화면에 가위바위보 표시")
            return ("info", f"{B}님도 거의 같은 순간에 {sid}를 눌렀어요. 가위바위보로 정해요!")
        if not s or s["status"] != "empty" or sid[0] not in RES:
            return ("bad", "예약석(E·F)에서 빈자리를 골라주세요.")
        r = self._reserve(uid, sid)
        return ("ok", f"{sid} 예약 완료. {r['msg']}") if r["ok"] else ("bad", r["msg"])

    @locked
    def hey_cancel(self, uid):
        s = self.seat_of(uid, "reserved")
        if not s:
            return ("bad", "취소할 예약이 없어요.")
        u = self.S["users"][uid]
        u["cancels"] += 1
        self.log("헤이영", f"{USERS[uid]['name']}님이 {s['id']} 예약을 직접 취소 (노쇼 아님 · 오늘 취소 {u['cancels']}/3)")
        self.clear(s)
        if u["cancels"] >= 3:
            return ("info", "예약을 취소했어요. 오늘 취소를 3번 해서 내일부터 다시 예약할 수 있어요.")
        return ("info", f"예약을 취소했어요. 직접 취소는 노쇼가 아니지만 하루 3번까지만 돼요 ({u['cancels']}/3).")

    @locked
    def hey_clash(self, uid, sid):
        """혼자 시연할 때: 가상의 다른 학생이 같은 순간에 누른 상황."""
        S = self.S
        s = S["seats"].get(sid) if sid else None
        if not s or s["status"] != "empty" or sid[0] not in RES:
            return ("bad", "먼저 예약석(E·F)에서 빈자리를 골라주세요.")
        me = self.can_reserve(uid)
        if not me["ok"]:
            return ("bad", me["msg"])
        opp = "npc"  # 같은 순간에 누른 다른 학생
        A, B = USERS[uid]["name"], self.who(opp)
        if S["clash"] == "first":
            r = self._reserve(uid, sid)
            self.log("헤이영", f"{A}님·다른 학생 {sid} 동시 예약 → 비교안: 서버에 먼저 도착한 {A}님 예약, 다른 학생은 다른 예약석 안내")
            return ("ok", f"다른 학생과 거의 동시에 눌렀지만 먼저 도착해서 {sid}를 예약했어요. {r['msg']}")
        S["battle"] = {"seat": sid, "a": uid, "b": opp, "round": 1, "deadline": time.time() + 10,
                       "last": None, "done": None, "real": False, "picks": {}}
        s["status"] = "battle"
        self.log("헤이영", f"{A}님과 다른 학생이 {sid}를 3초 안에 동시에 예약 → 헤이영 예약 화면에 가위바위보 표시")
        return ("info", f"다른 학생도 같은 순간에 {sid}를 눌렀어요. 가위바위보로 정해요!")

    # ---------- 가위바위보
    @locked
    def play(self, uid, k):
        b = self.S["battle"]
        if not b or b["done"] or k not in HANDS:
            return
        if b["real"]:
            if uid not in (b["a"], b["b"]) or b["picks"].get(uid):
                return
            b["picks"][uid] = k
            x, y = b["picks"].get(b["a"]), b["picks"].get(b["b"])
            if x and y:
                b["last"] = {"me": x, "opp": y}
                if x == y:
                    b["round"] += 1
                    b["picks"] = {}
                    b["deadline"] = time.time() + 10
                    self.log("헤이영", f"{b['seat']} 가위바위보 {b['round'] - 1}판 비김 → 한 번 더")
                else:
                    self.finish(b["a"] if BEATS[x] == y else b["b"], False)
            return
        if uid != b["a"]:
            return
        o = random.choice(list(HANDS))
        b["last"] = {"me": k, "opp": o}
        if k == o:
            b["round"] += 1
            b["deadline"] = time.time() + 10
            return
        self.finish(b["a"] if BEATS[k] == o else b["b"], False)

    def finish(self, winner, timeout):
        b = self.S["battle"]
        if not b or b["done"]:
            return
        loser = b["b"] if winner == b["a"] else b["a"]
        seat = self.S["seats"][b["seat"]]
        self.clear(seat)
        b["done"] = {"winner": winner, "loser": loser, "timeout": timeout}
        self.log("헤이영", f"가위바위보{' (시간 초과)' if timeout else ''} → {self.nim(winner)} 승리 / {self.nim(loser)}은 다른 자리 안내")
        if winner == "npc":
            until = self.S["now"] + HOLD_FREE
            seat.update(status="reserved", by="npc", since=self.S["now"], since_ts=time.time(), until=until, rule="공강")
            self.log("헤이영", f"다른 학생이 {seat['id']} 예약 · 만료 {T(until)}")
        else:
            self._reserve(winner, b["seat"], "헤이영")

    @locked
    def close_battle(self):
        if self.S["battle"] and self.S["battle"]["done"]:
            self.S["battle"] = None

    # ---------- 키오스크
    @locked
    def checkout(self, uid, cart, picks):
        S = self.S
        items = [(k, q) for k, q in cart.items() if q > 0 and k in MENU_BY_ID]
        if not items:
            return ("bad", "메뉴를 먼저 골라주세요.")
        if self.seat_of(uid, "eating"):
            return ("bad", "이미 식사 중인 자리가 있어요.")
        res = self.seat_of(uid, "reserved")
        picks = [p for p in picks if p in S["seats"]]
        taken = [p for p in picks if S["seats"][p]["status"] not in ("empty", "unsure")]
        if taken:
            return ("bad", f"방금 다른 사람이 {', '.join(taken)} 자리를 가져갔어요. 다시 골라주세요.")
        chk = [p for p in picks if S["seats"][p]["status"] == "unsure"]
        ids = ([res["id"]] if res else []) + picks
        if not ids:
            return ("bad", "앉을 자리를 골라주세요.")
        total = sum(MENU_BY_ID[k]["price"] * q for k, q in items)
        no = S["order_seq"]
        S["order_seq"] += 1
        grp = no if len(ids) > 1 else None
        S["users"][uid]["order"] = {"no": no, "time": S["now"], "total": total}
        for sid in ids:
            S["seats"][sid].update(status="eating", by=uid, since=S["now"], until=None, group=grp, why=None, rule=None)
        extra = f" (일행 {len(ids)}명)" if grp else ""
        if res:
            extra += " · 예약석 도착 확인"
        if chk:
            extra += f" · {', '.join(chk)} 현장 확인 후 착석"
        self.log("키오스크", f"주문 #{no} {USERS[uid]['name']} · {', '.join(ids)}{extra} → 헤이영·좌석 웹에 '식사중' 반영")
        return ("ok", f"주문번호 {no}번 · {won(total)} 결제 완료. {', '.join(ids)} 자리로 가세요.")

    # ---------- 좌석 QR 웹
    @locked
    def qr_eat(self, uid, sid):
        S, s = self.S, self.S["seats"][sid]
        if not self.order_valid(uid):
            return ("bad", "오늘 주문 내역이 없어요. 키오스크에서 먼저 주문해주세요.")
        if s["status"] == "battle":
            return ("bad", "이 자리는 지금 가위바위보 중이에요.")
        if s["status"] == "eating":
            if s["by"] == uid:
                return ("info", "이미 식사 중으로 표시돼 있어요. 맛있게 드세요!")
            return ("bad", "다른 학생이 식사 중인 자리예요. 실제로 비어 있으면 '자리 확인 요청'을 눌러주세요.")
        if s["status"] == "reserved" and s["by"] != uid:
            return ("bad", f"{self.who(s['by'])}님이 {T(s['until'])}까지 예약한 자리예요.")
        mine = self.my_seats(uid, "eating")
        if len(mine) > 1:
            return ("bad", f"일행 자리({', '.join(x['id'] for x in mine)})를 쓰고 있어요. 옮기려면 먼저 '밥 다 먹었어요'를 눌러주세요.")
        prev = mine[0] if mine else None
        if prev:
            self.clear(prev)
        was_res, was_un = s["status"] == "reserved", s["status"] == "unsure"
        s.update(status="eating", by=uid, since=S["now"], until=None, why=None, rule=None, group=None, since_ts=None)
        extra = " (예약 도착 확인)" if was_res else ""
        if was_un:
            extra += " (현장 확인 필요 자리 · 직접 보고 착석)"
        if prev:
            extra += f" ({prev['id']}에서 이동)"
        self.log("좌석 웹", f"{USERS[uid]['name']}님 {sid} '밥 먹고있어요'{extra} → 헤이영·키오스크에 '식사중'")
        moved = f" {prev['id']} 자리는 비워뒀어요." if prev else ""
        return ("ok", f"{sid} 자리를 식사 중으로 표시했어요.{moved}")

    @locked
    def qr_done(self, uid, sid, all_group=False):
        s = self.S["seats"][sid]
        if not self.order_valid(uid):
            return ("bad", "오늘 주문 내역이 없어요. 키오스크에서 먼저 주문해주세요.")
        if s["status"] != "eating" or s["by"] != uid:
            return ("bad", "이 자리에서 식사 중인 기록이 없어요.")
        g = s["group"]
        grp = [x for x in self.my_seats(uid, "eating") if x["group"] == g] if (all_group and g) else [s]
        ids = [x["id"] for x in grp]
        for x in grp:
            self.clear(x)
        left = [x["id"] for x in self.my_seats(uid, "eating") if g and x["group"] == g]
        how = "'일행 자리 모두 비우기'" if len(ids) > 1 else "'내 자리만 비우기'"
        keep = f" · 일행 {', '.join(left)}은 식사중 유지" if left else ""
        self.log("좌석 웹", f"{USERS[uid]['name']}님 {', '.join(ids)} {how} → 헤이영·키오스크에 '빈자리'{keep}")
        return ("ok", f"{', '.join(ids)} 자리가 비었다고 알렸어요. 다음 사람이 바로 앉을 수 있어요.")

    @locked
    def qr_check(self, uid, sid):
        S, s = self.S, self.S["seats"][sid]
        if not self.order_valid(uid):
            return ("bad", "오늘 주문한 학생만 자리 확인을 요청할 수 있어요.")
        if s["status"] != "eating" or s["by"] == uid:
            return ("bad", "확인 요청은 다른 학생이 식사 중인 자리에서만 할 수 있어요.")
        if s["check"]:
            return ("info", f"이미 확인 요청 중이에요. {T(s['check']['deadline'])}까지 응답이 없으면 '현장 확인 필요'로 바뀌어요.")
        if s["check_block"] and S["now"] < s["check_block"]:
            return ("bad", f"방금 '아직 먹는 중'이라고 답한 자리예요. {T(s['check_block'])}부터 다시 요청할 수 있어요.")
        s["check"] = {"by": uid, "at": S["now"], "deadline": S["now"] + 3}
        self.log("좌석 웹", f"{USERS[uid]['name']}님이 {sid} 자리 확인 요청 → {self.who(s['by'])}님께 \"자리 쓰고 계세요?\" 알림 (3분 안에 응답)")
        return ("ok", f"자리 주인에게 알림을 보냈어요. {T(s['check']['deadline'])}까지 응답이 없으면 '현장 확인 필요'로 바뀌어요.")

    @locked
    def respond_check(self, uid, sid, still):
        S, s = self.S, self.S["seats"][sid]
        if s["by"] != uid or (not s["check"] and s["status"] != "unsure"):
            return
        if still:
            s.update(check=None, check_block=S["now"] + 10, status="eating", why=None)
            self.log("헤이영", f"{USERS[uid]['name']}님 {sid} '아직 먹는 중' 응답 → 식사중 유지")
        else:
            self.log("헤이영", f"{USERS[uid]['name']}님 {sid} '다 먹었어요' 응답 → 빈자리")
            self.clear(s)
