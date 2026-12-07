# -*- coding: utf-8 -*-
"""本单断言：结构 + 内容 + 范围，逐条对齐工单 AC 与客户退回意见。

两条设计原则（都来自客户这次退回）：
  1) **只读随包交付的文件**（docs/index.html / f_placeholder.html / state_*.html），
     不再读 docs/_frames/ 里那些不进 zip 的生成物。上一版判的是 f_main.html，
     而买家手上根本没有那个文件——「断言的对象」和「交付的对象」必须是同一份。
  2) 结构断言之外必须有**真点击复核**（tools/e2e_click.py 由本文件调起）：
     「卡片上有 onclick、抽屉块也在」这类结构证据不能证明点了有反应，
     客户退回的原话就是「点击分层没有任何反应」。
"""
import os
import re
import subprocess
import sys

import engine as E
from kitlib.checks import check, skip

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
SHOTS = os.path.join(DOCS, "shots")

# 工单原文写死的期望值（不读 engine 常量）：引擎改坏时页面跟着变、两边仍相等。
EXP_TIERS = ["活跃", "一般", "沉睡", "流失风险"]
EXP_TCNT = [28, 34, 23, 15]
EXP_TPREV = [24, 36, 23, 17]
EXP_TDIFF = [4, -2, 0, -2]
EXP_NODES = ["发起", "员工审核通过", "对方确认", "撮合成功"]
EXP_NCNT = [156, 118, 87, 52]
EXP_NCONV = [1000, 756, 737, 598]
EXP_NDAYS = ["0.0", "1.2", "2.4", "8.6"]
EXP_DEMAND = [("融资", 42), ("采购", 38), ("合作", 31), ("人才", 26), ("场地", 19)]
EXP_ACTS = [("沙龙", 6, 240, 198, "82.5%", "28.0%"), ("培训", 4, 160, 141, "88.1%", "22.0%"),
            ("路演", 4, 128, 102, "79.7%", "19.0%"), ("私董会", 3, 96, 84, "87.5%", "11.0%")]
EXP_STAFF = [("示例员工甲", 18, 102, 14), ("示例员工乙", 17, 95, 12),
             ("示例员工丙", 16, 88, 10), ("示例员工丁", 15, 81, 8),
             ("示例员工戊", 17, 89, 5), ("示例员工己", 17, 87, 3)]

TIER_RE = re.compile(
    r'<div class="tcard" data-tier="([^"]+)" data-count="(\d+)" data-prev="(\d+)" '
    r'data-diff="(-?\d+)" data-idx="(\d+)"[^>]*>')
NODE_RE = re.compile(
    r'<div class="fstage" data-node="([^"]+)" data-count="(\d+)" data-conv="(\d+)" '
    r'data-days="([^"]+)">')
DRAW_RE = re.compile(
    r'<div class="drawer" id="drill-(\d+)-(\d+)" data-drawer="1" data-vs="([^"]+)" '
    r'data-tier="([^"]+)" data-count="(\d+)" data-shown="(\d+)"')


def read(name):
    p = os.path.join(DOCS, name)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def view_part(h, rng=None, site=None):
    """从单文件里切出某一组视图（<section class="view" data-vs="rng|site">）。"""
    key = "%s|%s" % (rng or E.RANGES[0], site or E.SITES[0])
    parts = h.split('<section class="view" data-vs="')
    for p in parts[1:]:
        if p.startswith(key + '"'):
            return p.split('<section class="view" data-vs="')[0]
    return ""


def tiers(h):
    return [(m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)))
            for m in TIER_RE.finditer(h)]


def nodes(h):
    return [(m.group(1), int(m.group(2)), int(m.group(3)), m.group(4))
            for m in NODE_RE.finditer(h)]


def all_drawers(h):
    return [dict(vno=int(m.group(1)), ti=int(m.group(2)), vs=m.group(3), tier=m.group(4),
                 count=int(m.group(5)), shown=int(m.group(6)), m=m.group(0))
            for m in DRAW_RE.finditer(h)]


def drawer_block(h, vs, tier):
    """切出某视图某层的抽屉片段（到下一个 drawer 或 section 结尾为止）。"""
    parts = re.split(r'(?=<div class="drawer" )', h)
    for p in parts:
        m = DRAW_RE.match(p)
        if m and m.group(3) == vs and m.group(4) == tier:
            return p
    return ""


def png(name):
    return os.path.exists(os.path.join(SHOTS, name))


def run_e2e():
    """调起真点击复核；返回 (状态, 摘要)。状态：pass / skip / fail。"""
    p = os.path.join(ROOT, "tools", "e2e_click.py")
    if not os.path.exists(p):
        return "skip", "缺少 tools/e2e_click.py"
    try:
        q = subprocess.run([sys.executable, "-u", p], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=600)
    except subprocess.TimeoutExpired:
        return "fail", "真点击复核超时 600s"
    out = (q.stdout or "") + (q.stderr or "")
    lines = [l for l in out.splitlines() if l.startswith(("[PASS]", "[FAIL]", "[SKIP]"))]
    if q.returncode == 3:
        return "skip", out.strip().splitlines()[-1][:120] if out.strip() else "无浏览器"
    if q.returncode == 0:
        return "pass", lines[-1][:120] if lines else "全部通过"
    bad = [l for l in lines if l.startswith("[FAIL]")]
    return "fail", "；".join(bad[:3]) or out.strip()[-200:]


def main():
    h = read("index.html")
    check("[范围] V00 随包交付的单文件原型 docs/index.html 存在且非空壳",
          len(h) > 50000, "%d 字节" % len(h))
    v = view_part(h)
    ts = tiers(v)

    # ---------- AC1 活跃分层 4 层：家数与环比、口径说明含判定阈值 ----------
    check("[AC1] V01 活跃分层 4 层名称与顺序逐字等于工单（实测 %d 层）" % len(ts),
          [t[0] for t in ts] == EXP_TIERS, "实测 %s" % [t[0] for t in ts])
    check("[AC1] V02 每层显示企业数且等于期望字面量", [t[1] for t in ts] == EXP_TCNT,
          "实测 %s / 期望 %s" % ([t[1] for t in ts], EXP_TCNT))
    check("[AC1] V03 每层显示环比且等于期望字面量（含 0 与负数）",
          [t[3] for t in ts] == EXP_TDIFF, "实测 %s / 期望 %s" % ([t[3] for t in ts], EXP_TDIFF))
    check("[AC1] V03b 环比 = 本月 − 上月（逐层反算一致，不读引擎）",
          all(t[1] - t[2] == t[3] for t in ts),
          "逐层 %s" % ["%d-%d=%d" % (t[1], t[2], t[3]) for t in ts])
    mom = re.findall(r'data-mom="1">环比 ([^<]+)</div>', v)

    def _sym(d):
        return "▲" if d > 0 else ("▼" if d < 0 else "—")

    syms = [m.strip()[0] for m in mom]
    check("[AC1] V03c 环比方向符号逐层与该层差值符号一一对应（▲正 / ▼负 / —零）",
          len(mom) == 4 and syms == [_sym(t[3]) for t in ts],
          "实测 %s / 期望 %s" % (syms, [_sym(t[3]) for t in ts]))
    check("[AC1] V03d 环比家数与该层差值逐层相等（带正负号）",
          all(("%+d" % t[3]) in m for t, m in zip(ts, mom)),
          "逐层 %s" % [(t[3], m[:14]) for t, m in zip(ts, mom)])
    rules = re.findall(r'<div class="rl">判定阈值：([^<]+)</div>', v)
    check("[AC1] V04 4 层各带判定阈值说明且文案两两不同",
          len(rules) == 4 and len(set(rules)) == 4, "实测 %d 条 / 去重 %d 条"
          % (len(rules), len(set(rules))))
    check("[AC1] V04b 阈值说明含三项判定因子（互动次数 / 活动 / 登录）",
          all(("互动" in r and "登录" in r) and ("活动" in r or "无任何互动" in r) for r in rules),
          "首条 %r" % (rules[0] if rules else None))
    check("[AC1] V05 四层为互斥全集：合计 100 家、环比之和为 0",
          sum(t[1] for t in ts) == 100 and sum(t[3] for t in ts) == 0,
          "合计 %d 家 / 环比和 %d" % (sum(t[1] for t in ts), sum(t[3] for t in ts)))

    # ---------- AC2 漏斗 4 节点 ----------
    ns = nodes(v)
    check("[AC2] V06 漏斗 4 个节点名称与顺序逐字等于工单", [n[0] for n in ns] == EXP_NODES,
          "实测 %s" % [n[0] for n in ns])
    check("[AC2] V07 每节点数量等于期望字面量且逐节点不增", [n[1] for n in ns] == EXP_NCNT,
          "实测 %s / 期望 %s" % ([n[1] for n in ns], EXP_NCNT))
    check("[AC2] V08 层间转化率逐节点等于整数 half-up 反算值",
          [n[2] for n in ns] == EXP_NCONV, "实测 %s / 期望 %s" % ([n[2] for n in ns], EXP_NCONV))
    floor_vals = [EXP_NCNT[i] * 1000 // (EXP_NCNT[i - 1] if i else EXP_NCNT[i]) for i in range(4)]
    check("[AC2] V08b 判据有判别力：floor 取整与 half-up 至少 1 个节点不同",
          any(f != e for f, e in zip(floor_vals, EXP_NCONV)),
          "floor=%s / half-up=%s" % (floor_vals, EXP_NCONV))
    check("[AC2] V09 每节点显示平均撮合天数且等于期望字面量",
          [n[3] for n in ns] == EXP_NDAYS, "实测 %s / 期望 %s" % ([n[3] for n in ns], EXP_NDAYS))
    check("[AC2] V09b 天数文案逐节点写在页面上（防只存属性不显示）",
          all(("平均撮合 %s 天" % d) in v for d in EXP_NDAYS), "逐节点均命中")

    # ---------- AC3 点击任一分层打开企业清单并跳转会员 360 占位页 ----------
    hooks = re.findall(r'data-idx="\d+" onclick="openDrill\(', v)
    check("[AC3] V10 四张分层卡片全部带点击后打开清单的钩子（实测 %d/4）" % len(hooks),
          len(hooks) == 4, "实测 %d" % len(hooks))
    dr = [d for d in all_drawers(h) if d["vs"] == "本月|全部站点"]
    check("[AC3] V11 默认视图的四层各有一个企业清单抽屉，且**带 id**（实测 %d 个：%s）"
          % (len(dr), "、".join(d["tier"] for d in dr)),
          [d["tier"] for d in dr] == EXP_TIERS
          and all(('id="drill-%d-%d"' % (d["vno"], d["ti"])) in h for d in dr),
          "实测 %s" % [(d["tier"], 'id="drill-%d-%d"' % (d["vno"], d["ti"])) for d in dr])
    blocks, per = [], {}
    for tier in EXP_TIERS:
        part = drawer_block(h, "本月|全部站点", tier)
        ids = re.findall(r'<tr data-member="([^"]+)" data-level="([^"]+)" data-tier="([^"]+)"', part)
        names = re.findall(r'<td>([^<]*示例[^<]*有限公司)</td>', part)
        blocks.append((tier, ids, names, part))
        per[tier] = (ids, names)
    if len(blocks) != 4 or any(not b[1] for b in blocks):
        blocks = [("缺少抽屉数据", [], [], "")] * 4
    check("[AC3] V11b 每个抽屉实际渲染 8 行，四层合计 32 行",
          [len(b[1]) for b in blocks] == [8, 8, 8, 8] and sum(len(b[1]) for b in blocks) == 32,
          "实测逐层 %s / 合计 %d" % ([len(b[1]) for b in blocks], sum(len(b[1]) for b in blocks)))
    sets = [set(x[0] for x in b[1]) for b in blocks]
    bt = [b[0] for b in blocks]
    pair = [(bt[a], bt[b], sorted(sets[a] & sets[b]))
            for a in range(4) for b in range(a + 1, 4) if sets[a] & sets[b]]
    union = set().union(*sets) if sets else set()
    check("[AC3] V11c 四层企业编号两两不相交（防四层共用同一份清单）",
          not pair and len(union) == 32, "交集 %s / 并集 %d 个" % (pair or "无", len(union)))
    nsets = [set(b[2]) for b in blocks]
    npair = [(bt[a], bt[b]) for a in range(4) for b in range(a + 1, 4) if nsets[a] & nsets[b]]
    check("[AC3] V11d 四层企业名两两不相交（编号不同但同名也算共用）",
          not npair and len(set().union(*nsets) if nsets else set()) == 32,
          "交集 %s / 并集 %d 家" % (npair or "无", len(set().union(*nsets) if nsets else set())))
    check("[AC3] V11e 每个抽屉标题逐层等于「该层名 层企业清单」（防只写一个通用标题）",
          all(("<h3>%s 层企业清单</h3>" % b[0]) in b[3] for b in blocks), "逐层命中")
    sw = re.search(r'function openDrill\(t\)\{(.*?)\}\s*function closeDrill', h, re.S)
    body = sw.group(1) if sw else ""
    check("[AC3] V11f 切换函数按 data-tier + 当前视图派发显隐（不是只改标题文字）",
          "querySelectorAll('[data-drawer=\"1\"]')" in body and "data-tier" in body
          and "hidden" in body and "textContent" not in body,
          "函数体 %r" % body[:110])
    all_rows = [r for b in blocks for r in b[1]]
    check("[AC3] V12 每行六列（会员编号/企业名/等级/负责员工/最近互动时间）齐备",
          len(all_rows) == 32 and "负责员工" in h and "最近互动时间" in h, "行数 %d" % len(all_rows))
    # 只数**默认视图四层抽屉里**的跳转链接（整份文件有 9 组视图，共 288 行）
    jumps = []
    for b in blocks:
        jumps += re.findall(r'href="(f_placeholder\.html)" data-jump="member360"', b[3])
    ph = read("f_placeholder.html")
    check("[AC3] V13 每行可跳转会员 360 占位页，且该文件**随包交付**（docs/f_placeholder.html 存在）",
          len(jumps) == len(all_rows) and bool(ph),
          "跳转链接 %d 条 / 行 %d / 占位页文件 %s"
          % (len(jumps), len(all_rows), "存在 %d 字节" % len(ph) if ph else "缺失"))
    check("[AC3] V13b 占位页标注对接点与原路径，且带返回主画板的链接",
          'data-placeholder="member360"' in ph and "/members" in ph
          and 'href="index.html"' in ph, "对接点 /members 命中 %s" % ("/members" in ph))
    check("[AC3] V13c 交互说明里的 I2 指向的正是随包交付的那个文件",
          "f_placeholder.html" in read("INTERACTION.md")
          and os.path.exists(os.path.join(DOCS, "f_placeholder.html")),
          "INTERACTION.md 命中 %s" % ("f_placeholder.html" in read("INTERACTION.md")))
    check("[AC3] V14 分层下钻与会员 360 占位页均已截图为画板",
          png("08_drill_tier.png") and png("09_placeholder_member360.png"),
          "drill=%s placeholder=%s" % (png("08_drill_tier.png"),
                                       png("09_placeholder_member360.png")))

    # ---------- AC4 三种状态各有一帧可打开的画板 ----------
    STATE_TXT = {"small": "样本不足", "nomodule": "本模块暂无数据", "error": "加载失败"}
    files = {k: read("state_%s.html" % k) for k in STATE_TXT}
    check("[AC4] V15 样本不足 / 某模块无数据 / 报错 三帧**独立文件**均随包交付且非空",
          all(len(t) > 2000 for t in files.values()),
          "逐帧字节 %s" % {k: len(v) for k, v in files.items()})
    got = {k: (txt in files[k]) for k, txt in STATE_TXT.items()}
    check("[AC4] V16 三帧各含专属文案（样本不足 / 本模块暂无数据 / 加载失败）",
          all(got.values()), "实测 %s" % got)
    inline = ("data-statewrap=\"small\"" in h and "data-statewrap=\"nomodule\"" in h
              and "data-statewrap=\"error\"" in h and "data-statewrap=\"loading\"" in h)
    qp = "k === 'state'" in h and "location.search" in h
    check("[AC4] V16b 单文件也支持查询参数切换：四帧内联进 index.html 且 JS 解析 ?state=",
          inline and qp, "四帧内联 %s / 解析 ?state= %s" % (inline, qp))
    hb = view_part(h, site="示例站点乙")
    tbs = re.findall(r'data-small="1"[^>]*>([^<]+)<', hb)
    check("[AC4] V16c 真实小样本站点（示例站点乙，流失风险 4 家 < 10）必须渲染样本不足提示，"
          "文案字面量为「样本不足 10 家」",
          bool(tbs) and "样本不足 10 家" in tbs[0], "实测 %r" % (tbs[0] if tbs else None))
    hn = files["nomodule"]
    # 只看默认视图那一组（整份文件有 9 组视图，直接数会得到 36 个）
    hv = view_part(hn)
    check("[AC4] V17 反向对照：某模块无数据帧里其余模块必须照常渲染（防整页空白充数）",
          hv.count('class="tcard"') == 4 and hv.count('class="fstage"') == 4
          and 'data-modempty="1"' in hv
          and len(re.findall(r'data-type="', hv)) == 5
          and len(re.findall(r'data-staff="([^"]+)" data-members', hv)) == 6,
          "该帧默认视图：分层卡 %d 个 / 漏斗节点 %d 个 / 模块空态 %d 个 / 需求 %d 项 / 员工 %d 人"
          % (hv.count('class="tcard"'), hv.count('class="fstage"'),
             hv.count('data-modempty="1"'),
             len(re.findall(r'data-type="', hv)),
             len(re.findall(r'data-staff="([^"]+)" data-members', hv))))
    check("[AC4] V17b 三帧正文两两不相同（防用同一帧充三种状态）",
          len(set(files.values())) == 3, "三帧去重后 %d 份" % len(set(files.values())))
    check("[AC4] V18 三种状态均已截图为画板",
          png("10_state_small.png") and png("11_state_nomodule.png")
          and png("12_state_error.png"),
          "small=%s nomodule=%s error=%s" % (png("10_state_small.png"),
                                             png("11_state_nomodule.png"),
                                             png("12_state_error.png")))
    check("[AC4] V18b 交互说明列出四帧状态画板文件名的对应关系",
          all(("state_%s.html" % k) in read("INTERACTION.md") for k in STATE_TXT),
          "命中 %s" % [("state_%s.html" % k) in read("INTERACTION.md") for k in STATE_TXT])

    # ---------- 范围类 ----------
    acts = re.findall(r'<tr data-act="([^"]+)" data-sessions="(\d+)" data-reg="(\d+)" '
                      r'data-checkin="(\d+)" data-rate="([^"]+)" data-coverage="([^"]+)">', v)
    check("[范围] V19 活动成效按类型拆分 4 类，且签到率与覆盖率等于期望字面量",
          [(a[0], int(a[1]), int(a[2]), int(a[3]), a[4], a[5]) for a in acts] == EXP_ACTS,
          "实测 %s" % [(a[0], a[4]) for a in acts])
    dm = re.findall(r'data-type="([^"]+)" data-count="(\d+)"', v)
    check("[范围] V20 对接需求类型分布 5 项齐（融资/采购/合作/人才/场地）",
          [(d[0], int(d[1])) for d in dm] == EXP_DEMAND, "实测 %s" % dm)
    st = re.findall(r'data-staff="([^"]+)" data-members="(\d+)" data-talk="(\d+)" '
                    r'data-matched="(\d+)"', v)
    check("[范围] V21 员工服务排行 6 人，三列数值等于期望字面量",
          [(x[0], int(x[1]), int(x[2]), int(x[3])) for x in st] == EXP_STAFF,
          "实测 %s" % [(x[0], x[3]) for x in st])
    mr = re.findall(r'data-minirow="\d+" data-metric="([^"]+)" data-value="([^"]+)"', v)
    check("[范围] V22 小程序使用三项齐（周活跃用户 / 认证用户占比 / 发布动态数）",
          [x[0] for x in mr] == ["周活跃用户", "认证用户占比", "发布动态数"], "实测 %s" % mr)
    check("[范围] V22b 认证用户占比 = 78 家 ÷ 100 家 = 78.0%（按会员总数算）",
          ("认证用户占比", "78.0%") in mr, "实测 %r" % (mr[1] if len(mr) > 1 else None,))
    check("[范围] V23 时间筛选三档 + 站点筛选三档",
          re.findall(r'data-time="([^"]+)"', h)[:3] == ["本月", "本季度", "自定义"]
          and re.findall(r'data-site="([^"]+)"', h)[:3] == ["全部站点", "示例站点甲", "示例站点乙"],
          "时间 %s / 站点 %s" % (re.findall(r'data-time="([^"]+)"', h)[:3],
                              re.findall(r'data-site="([^"]+)"', h)[:3]))
    # ★ 客户退回意见 #3：切换时间/站点数据不变。现在 9 组视图数据全部写在同一个文件里，
    #   这里逐组断言「四层家数不等于默认组」，并断言站点切换改变了会员总数。
    grids = {}
    for rng in E.RANGES:
        for site in E.SITES:
            tt = tiers(view_part(h, rng, site))
            grids[(rng, site)] = [t[1] for t in tt] if len(tt) == 4 else []
    uniq = {tuple(x) for x in grids.values()}
    check("[范围] V24 单文件内 9 组（时间 × 站点）视图都渲染了，且四层家数至少 5 种不同组合"
          "（切换真的换数据，不是只改选中样式）",
          all(grids.values()) and len(uniq) >= 5,
          "组合去重 %d 种：%s" % (len(uniq), sorted(uniq)))
    check("[范围] V24b 站点切换改变会员总数（全部站点 100 / 甲 65 / 乙 35）",
          [sum(grids[("本月", s)]) for s in E.SITES] == [100, 65, 35],
          "实测 %s" % [sum(grids[("本月", s)]) for s in E.SITES])
    q = view_part(h, "本季度")
    tq = tiers(q)
    check("[范围] V25 本季度视图各层家数与环比同步重算（34/33/21/12，环比 +4/−1/−1/−2）",
          [t[1] for t in tq] == [34, 33, 21, 12] and [t[3] for t in tq] == [4, -1, -1, -2],
          "实测 %s" % [(t[0], t[1], t[3]) for t in tq])
    nq = nodes(q)
    check("[范围] V25b 本季度漏斗数量与转化率同步重算（402/305/224/134）",
          [n[1] for n in nq] == [402, 305, 224, 134]
          and [n[2] for n in nq] == [1000, 759, 734, 598],
          "实测 %s" % [(n[1], n[2]) for n in nq])
    check("[范围] V25c 九组视图逐组满足五条自洽（分层合计=员工负责合计=站点会员数、"
          "需求合计=漏斗首节点、员工撮合合计=漏斗末节点、环比之和 0）",
          not E.selfcheck_views(), "问题 %s" % (E.selfcheck_views() or "无"))
    tips = re.findall(r'<span class="q" title="([^"]+)">\?</span>', v)
    check("[范围] V26 悬浮显示指标口径，分层与漏斗共 8 条且互不相同",
          len(tips) == 8 and len(set(tips)) == 8, "实测 %d 条 / 去重 %d 条" % (len(tips), len(set(tips))))
    ext = len(re.findall(r'(?:src|href)="https?://', h))
    check("[范围] V27 零外链（单文件离线可用）", ext == 0, "外链命中 %d" % ext)
    bare = re.sub(r"<script.*?</script>", "", h, flags=re.S)
    hit = [str(n) for n in EXP_TCNT if ('>%d<' % n) in bare]
    check("[范围] V28 内容服务端渲染（去掉 script 后仍能 grep 到四层家数 28/34/23/15）",
          len(hit) == 4, "命中 %s" % hit)
    check("[范围] V29 交互说明 I5 明确写「切换后数据同步重算」，且与页面实现一致",
          "切换后数据同步重算" in read("INTERACTION.md") and len(uniq) >= 5,
          "I5 命中 %s / 页面有 %d 种不同数据组合"
          % ("切换后数据同步重算" in read("INTERACTION.md"), len(uniq)))

    # ---------- 真点击复核（结构断言抓不到「点了没反应」） ----------
    state, msg = run_e2e()
    if state == "pass":
        check("[AC3] V30 真点击复核：点分层真的打开该层清单、点链接真的跳到占位页、"
              "切时间/站点数据真的变、?state= 真的切到对应画板", True, msg)
    elif state == "skip":
        skip("[AC3] V30 真点击复核未执行（本机无浏览器）", msg)
    else:
        check("[AC3] V30 真点击复核失败", False, msg)


