# -*- coding: utf-8 -*-
"""闸位配色自检: 合闸=红 分闸=绿 脱扣=暗红(面板/指示灯/状态条/大色块一致)。

运行: python _verify_seat.py
"""
import sys

from virtual_breaker import panel as PN
from virtual_breaker.gui import (App, C_SEAT_ON, C_SEAT_OFF, C_SEAT_TRIP)

FAIL = []


def check(name, ok, extra=""):
    print(("[PASS] " if ok else "[FAIL] ") + name + ("  " + extra if extra else ""))
    if not ok:
        FAIL.append(name)


app = App()
app.update()


def snap(switch, reason):
    s = dict(app.device.snapshot())
    s["switch"] = switch
    s["reason"] = reason
    s["status1"] = ((0x20 if switch else 0x00) | (reason & 0x1F))
    app._apply_snapshot(s)
    app.panel.set_state(s, listening=False, link_text="自检")
    # set_state 只缓存快照, 绘制发生在 _tick 里; 自检时手动同步手柄位置并重绘
    if switch:
        app.panel._hp = 1.0
    elif reason in PN.TRIP_REASONS:
        app.panel._hp = 0.5
    else:
        app.panel._hp = 0.0
    app.panel.redraw()
    return s


def small_ovals(fill):
    """面板上直径 < 40 的圆点(手柄状态点/指示灯)中 fill 匹配的个数。"""
    n = 0
    for i in app.panel.find_all():
        if app.panel.type(i) != "oval":
            continue
        if app.panel.itemcget(i, "fill").lower() != fill.lower():
            continue
        x1, y1, x2, y2 = (app.panel.coords(i) + [0] * 4)[:4]
        if 0 < (x2 - x1) < 40:
            n += 1
    return n


check("配色常量: 合闸=红", (C_SEAT_ON, PN.SEAT_ON) == ("#dc2626", "#dc2626"),
      str((C_SEAT_ON, PN.SEAT_ON)))
check("配色常量: 分闸=绿", (C_SEAT_OFF, PN.SEAT_OFF) == ("#16a34a", "#16a34a"),
      str((C_SEAT_OFF, PN.SEAT_OFF)))

# ---- 合闸 ----
snap(1, 0x00)
check("合闸 大色块为红", app.lbl_seat.cget("bg") == C_SEAT_ON,
      str(app.lbl_seat.cget("bg")))
check("合闸 大色块文字", str(app.lbl_seat.cget("text")).replace(" ", "") == "合闸",
      str(app.lbl_seat.cget("text")))
check("合闸 状态条文字为红", app.lbl_dev_state.cget("fg") == C_SEAT_ON,
      str(app.lbl_dev_state.cget("fg")))
check("合闸 面板红灯亮(合闸灯+手柄点)", small_ovals(C_SEAT_ON) >= 2,
      "red_dots=%d" % small_ovals(C_SEAT_ON))
check("合闸 面板绿点仅电源灯", small_ovals(C_SEAT_OFF) == 1,
      "green_dots=%d" % small_ovals(C_SEAT_OFF))

# ---- 分闸(遥控分闸 1EH: 正常分闸) ----
snap(0, 0x1E)
check("分闸 大色块为绿", app.lbl_seat.cget("bg") == C_SEAT_OFF,
      str(app.lbl_seat.cget("bg")))
check("分闸 状态条文字为绿", app.lbl_dev_state.cget("fg") == C_SEAT_OFF,
      str(app.lbl_dev_state.cget("fg")))
check("分闸 面板手柄点为绿(电源灯+手柄点)",
      small_ovals(C_SEAT_OFF) >= 2,
      "green_dots=%d" % small_ovals(C_SEAT_OFF))
check("分闸 面板红灯灭(无合闸指示)", small_ovals(C_SEAT_ON) == 0,
      "red_dots=%d" % small_ovals(C_SEAT_ON))

# ---- 脱扣(剩余电流 02H) ----
snap(0, 0x02)
check("脱扣 大色块为暗红", app.lbl_seat.cget("bg") == C_SEAT_TRIP,
      str(app.lbl_seat.cget("bg")))
check("脱扣 状态条文字为暗红", app.lbl_dev_state.cget("fg") == C_SEAT_TRIP,
      str(app.lbl_dev_state.cget("fg")))
check("脱扣 面板橙点(脱扣灯+手柄点)", small_ovals(PN.SEAT_TRIP) >= 2,
      "amber_dots=%d" % small_ovals(PN.SEAT_TRIP))

app.destroy()
print("\n%d 项检查, %d 失败" % (17, len(FAIL)))
if FAIL:
    sys.exit(1)
print("ALL PASS")
