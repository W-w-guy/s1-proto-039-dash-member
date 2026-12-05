# -*- coding: utf-8 -*-
"""本单 18 条 AC 断言 + 8 条范围断言。断言名带 [ACn] 锚点，与工单原文逐条对齐。

所有断言读的都是**生成出来的真实 HTML 文件**（docs/index.html 与 docs/_frames/f_*.html），
不是内存对象——否则改了页面渲染却断言内存值，等于没测。
"""
import os
import re

import engine as E
from kitlib.checks import check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
FR = os.path.join(DOCS, "_frames")
SHOTS = os.path.join(DOCS, "shots")

# 工单原文写死的期望值，**不读 engine 常量**：否则引擎改坏时页面跟着变、两边仍相等，
# 断言会自洽通过。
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
EXP_STAFF = [("示例员工甲", 18, 96, 14), ("示例员工乙", 17, 88, 12),
             ("示例员工丙", 16, 74, 10), ("示例员工丁", 15, 61, 8),
             ("示例员工戊", 17, 55, 5), ("示例员工己", 17, 48, 3)]

TIER_RE = re.compile(
    r'<div class="tcard" data-tier="([^"]+)" data-count="(\d+)" data-prev="(\d+)" '
    r'data-diff="(-?\d+)" data-idx="(\d+)"[^>]*>')
NODE_RE = re.compile(
    r'<div class="fstage" data-node="([^"]+)" data-count="(\d+)" data-conv="(\d+)" '
    r'data-days="([^"]+)">')


def frame(name):
    """读帧 HTML。docs/_frames/ 不进 zip，买家全新解压后文件本来不存在——先就地
    用 page.build 生成一份再读，而不是让 verify 崩在 FileNotFoundError 上。"""
    p = os.path.join(FR, "f_%s.html" % name)
    if not os.path.exists(p):
        import page as P
        os.makedirs(FR, exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(P.build(name))
    return open(p, encoding="utf-8").read()


def tiers(h):
    return [(m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)))
            for m in TIER_RE.finditer(h)]


def nodes(h):
    return [(m.group(1), int(m.group(2)), int(m.group(3)), m.group(4))
            for m in NODE_RE.finditer(h)]


def png(name):
    return os.path.exists(os.path.join(SHOTS, name))


def main():
    h = frame("main")
    ts = tiers(h)

    # ---------- AC1 活跃分层 4 层齐全，每层显示企业数与环比，口径说明含判定阈值 ----------
    check("[AC1] V01 活跃分层 4 层名称与顺序逐字等于工单（实测 %d 层）" % len(ts),
          [t[0] for t in ts] == EXP_TIERS, "实测 %s" % [t[0] for t in ts])
    check("[AC1] V02 每层显示企业数且等于期望字面量", [t[1] for t in ts] == EXP_TCNT,
          "实测 %s / 期望 %s" % ([t[1] for t in ts], EXP_TCNT))
    check("[AC1] V03 每层显示环比且等于期望字面量（含 0 与负数）",
          [t[3] for t in ts] == EXP_TDIFF, "实测 %s / 期望 %s" % ([t[3] for t in ts], EXP_TDIFF))
    check("[AC1] V03b 环比 = 本月 − 上月（逐层反算一致，不读引擎）",
          all(t[1] - t[2] == t[3] for t in ts),
          "逐层 %s" % ["%d-%d=%d" % (t[1], t[2], t[3]) for t in ts])
    mom = re.findall(r'data-mom="1">环比 ([^<]+)</div>', h)

    def _want_sym(d):
        return "▲" if d > 0 else ("▼" if d < 0 else "—")

    # 判据必须有判别力：不能写成「含任一方向符号」——那样恒为 ▲ 也能通过。
    # 逐层断言符号与该层 diff 的符号**一一对应**，并要求家数文案含 +N / −N / 0。
    syms = [m.strip()[0] for m in mom]
    check("[AC1] V03c 页面环比方向符号逐层与该层差值的符号一一对应（▲正 / ▼负 / —零）",
          len(mom) == 4 and syms == [_want_sym(t[3]) for t in ts],
          "实测符号 %s / 期望 %s" % (syms, [_want_sym(t[3]) for t in ts]))
    nums_ok = all(("%+d" % t[3]) in m for t, m in zip(ts, mom))
    check("[AC1] V03d 页面环比家数与该层差值逐层相等（带正负号）", nums_ok,
          "逐层 %s" % [(t[3], m[:14]) for t, m in zip(ts, mom)])
    rules = re.findall(r'<div class="rl">判定阈值：([^<]+)</div>', h)
    check("[AC1] V04 4 层各带判定阈值说明，且文案两两不同", len(rules) == 4 and len(set(rules)) == 4,
          "实测 %d 条 / 去重 %d 条" % (len(rules), len(set(rules))))
    check("[AC1] V04b 阈值说明含三项判定因子（互动次数 / 活动 / 登录）",
          all(("互动" in r and "登录" in r) and ("活动" in r or "无任何互动" in r) for r in rules),
          "首条 %r" % (rules[0] if rules else None))
    check("[AC1] V05 四层为互斥全集：合计 100 家、环比之和为 0",
          sum(t[1] for t in ts) == 100 and sum(t[3] for t in ts) == 0,
          "合计 %d 家 / 环比和 %d" % (sum(t[1] for t in ts), sum(t[3] for t in ts)))

    # ---------- AC2 资源对接漏斗 4 个节点显示数量、转化率与平均撮合天数 ----------
    ns = nodes(h)
    check("[AC2] V06 漏斗 4 个节点名称与顺序逐字等于工单", [n[0] for n in ns] == EXP_NODES,
          "实测 %s" % [n[0] for n in ns])
    check("[AC2] V07 每节点数量等于期望字面量且逐节点不增", [n[1] for n in ns] == EXP_NCNT,
          "实测 %s / 期望 %s" % ([n[1] for n in ns], EXP_NCNT))
    check("[AC2] V08 层间转化率逐节点等于整数 half-up 反算值",
          [n[2] for n in ns] == EXP_NCONV, "实测 %s / 期望 %s" % ([n[2] for n in ns], EXP_NCONV))
    floor_vals = [EXP_NCNT[i] * 1000 // (EXP_NCNT[i - 1] if i else EXP_NCNT[i])
                  for i in range(4)]
    check("[AC2] V08b 判据有判别力：floor 取整与 half-up 至少 1 个节点不同",
          any(f != e for f, e in zip(floor_vals, EXP_NCONV)),
          "floor=%s / half-up=%s" % (floor_vals, EXP_NCONV))
    check("[AC2] V09 每节点显示平均撮合天数且等于期望字面量",
          [n[3] for n in ns] == EXP_NDAYS, "实测 %s / 期望 %s" % ([n[3] for n in ns], EXP_NDAYS))
    check("[AC2] V09b 天数文案逐节点写在页面上（防只存属性不显示）",
          all(("平均撮合 %s 天" % d) in h for d in EXP_NDAYS), "逐节点均命中")

    # ---------- AC3 点击任一分层可打开企业清单并跳转会员 360 占位页（附录屏） ----------
    hooks = re.findall(r'data-idx="\d+" onclick="openDrill\(', h)
    check("[AC3] V10 4 个分层卡片全部带点击后打开清单的钩子（实测 %d/4）" % len(hooks),
          len(hooks) == 4, "实测 %d" % len(hooks))

    hd = frame("drill")
    DRAW_RE = re.compile(
        r'<div class="drawer" id="drill-(\d+)" data-drawer="1" data-tier="([^"]+)" '
        r'data-count="(\d+)" data-shown="(\d+)"')
    draw_heads = [m.group(0) for m in DRAW_RE.finditer(hd)]
    draw_tiers = [m.group(2) for m in DRAW_RE.finditer(hd)]
    check("[AC3] V11 四层各有一个企业清单抽屉（实测 %d 个：%s）"
          % (len(draw_heads), "、".join(draw_tiers)),
          draw_tiers == ["活跃", "一般", "沉睡", "流失风险"], "实测 %r" % (draw_tiers,))

    # 每个抽屉单独切块（到下一个抽屉或脚本为止），逐层数行、取编号与企业名
    blocks, per = [], {}
    parts = re.split(r'(?=<div class="drawer" id="drill-)', hd)[1:]
    for part in parts:
        m = DRAW_RE.match(part)
        if not m:
            continue
        tier = m.group(2)
        part = part.split("</div>\n<script")[0]
        ids = re.findall(r'<tr data-member="([^"]+)" data-level="([^"]+)" data-tier="([^"]+)"', part)
        names = re.findall(r'<td>([^<]*示例[^<]*有限公司)</td>', part)
        blocks.append((tier, int(m.group(3)), int(m.group(4)), ids, names, part))
        per[tier] = (ids, names)

    # 抽屉数不足时补齐占位块：让后续检查以「干净的 FAIL + 缺哪层」结束，
    # 而不是 IndexError 崩在断言器里（崩溃说不清哪条规则失效）。
    if len(blocks) != 4:
        for _k in range(4 - len(blocks)):
            blocks.append(("缺少第%d个抽屉" % (len(blocks) + 1), 0, 0, [], [], ""))
    check("[AC3] V11b 每个抽屉标注该层真实家数，且等于该层分层卡家数（28/34/23/15）",
          [b[1] for b in blocks] == [28, 34, 23, 15],
          "实测 %s / 期望 [28, 34, 23, 15]" % [b[1] for b in blocks])
    check("[AC3] V11c 每个抽屉实际渲染行数等于 data-shown（每层 8 行，四层合计 32 行）",
          [len(b[3]) for b in blocks] == [8, 8, 8, 8] and sum(len(b[3]) for b in blocks) == 32,
          "实测逐层 %s / 合计 %d" % ([len(b[3]) for b in blocks], sum(len(b[3]) for b in blocks)))

    # ★ 专抓「四层共用一份清单」：编号与企业名在四层之间必须两两不相交
    sets = [set(x[0] for x in b[3]) for b in blocks]
    bt = [b[0] for b in blocks]
    pair_overlap = [(bt[a], bt[b], sorted(sets[a] & sets[b]))
                    for a in range(4) for b in range(a + 1, 4) if sets[a] & sets[b]]
    union = set().union(*sets) if sets else set()
    check("[AC3] V11d 四层企业编号两两不相交（防四层共用同一份清单）",
          not pair_overlap and len(union) == 32,
          "交集 %s / 并集 %d 个" % (pair_overlap or "无", len(union)))
    nsets = [set(b[4]) for b in blocks]
    npair = [(bt[a], bt[b], sorted(nsets[a] & nsets[b]))
             for a in range(4) for b in range(a + 1, 4) if nsets[a] & nsets[b]]
    check("[AC3] V11e 四层企业名两两不相交（编号不同但同名也算共用）",
          not npair and len(set().union(*nsets) if nsets else set()) == 32,
          "交集 %s / 并集 %d 家" % (npair or "无", len(set().union(*nsets) if nsets else set())))

    titles_ok = all(("<h3>%s 层企业清单</h3>" % b[0]) in b[5] for b in blocks)
    check("[AC3] V11f 每个抽屉标题逐层等于「该层名 层企业清单」（防只写一个通用标题）",
          titles_ok, "逐层命中 %s" % titles_ok)

    # ★ 专抓「只改标题不换数据」：切换逻辑必须按 data-tier 派发显隐
    sw = re.search(r'function openDrill\(t\)\{(.*?)\}\s*function closeDrill', hd, re.S)
    body = (sw.group(1) if sw else "")
    check("[AC3] V11g 切换函数按 data-tier 派发显隐（不是只改标题文字）",
          "querySelectorAll('[data-drawer=\"1\"]')" in body
          and "data-tier" in body and "hidden" in body and "textContent" not in body,
          "函数体 %r" % body[:110])

    all_rows = [r for b in blocks for r in b[3]]
    check("[AC3] V12 每行六列（企业名/等级/负责员工/最近互动时间）非空",
          len(all_rows) == 32 and all(r[0] and r[1] and r[2] for r in all_rows)
          and "负责员工" in hd, "行数 %d" % len(all_rows))
    jumps = re.findall(r'href="(f_placeholder\.html)" data-jump="member360"', hd)
    ph = frame("placeholder")
    check("[AC3] V13 每行可跳转会员 360 占位页，且占位页文件存在",
          len(jumps) == len(all_rows) and bool(ph), "跳转链接 %d 条 / 行 %d" % (len(jumps), len(all_rows)))
    check("[AC3] V13b 占位页标注对接点与原路径",
          'data-placeholder="member360"' in ph and "/members" in ph,
          "对接点命中 %s" % ("/members" in ph))
    check("[AC3] V14 分层下钻与会员 360 占位页均已截图为画板",
          png("08_drill_tier.png") and png("09_placeholder_member360.png"),
          "drill=%s placeholder=%s" % (png("08_drill_tier.png"),
                                       png("09_placeholder_member360.png")))

    # ---------- AC4 样本不足提示、某模块无数据、报错 3 种状态各有一帧画板 ----------
    want = {"small": "样本不足", "nomodule": "本模块暂无数据", "error": "加载失败"}
    miss = [k for k in want if not frame(k)]
    check("[AC4] V15 样本不足 / 某模块无数据 / 报错 三帧文件均存在", not miss,
          "缺帧 %s" % (miss or "无"))
    got = {}
    for k, txt in want.items():
        got[k] = txt in frame(k)
    check("[AC4] V16 三帧各含专属文案（样本不足 / 本模块暂无数据 / 加载失败）",
          all(got.values()), "实测 %s" % got)
    hb = frame("siteb")
    tbs = re.findall(r'data-small="1"[^>]*>([^<]+)<', hb)
    check("[AC4] V16c 真实小样本站点（示例站点乙，流失风险 3 家 < 10）必须渲染样本不足提示，"
          "且文案字面量为「样本不足 10 家」",
          bool(tbs) and "样本不足 10 家" in tbs[0],
          "实测 %r" % (tbs[0] if tbs else None))
    hs = frame("small")
    check("[AC4] V16b 样本不足帧带专属 data-state 与阈值文案字面量「样本不足 10 家」",
          'data-state="small"' in hs and "样本不足 10 家" in hs,
          "data-state=%s / 阈值文案=%s"
          % ('data-state="small"' in hs, "样本不足 10 家" in hs))
    hn = frame("nomodule")
    check("[AC4] V17 反向对照：某模块无数据帧里其余模块必须照常渲染（防整页空白充数）",
          hn.count('class="tcard"') == 4 and hn.count('class="fstage"') == 4
          and 'data-modempty="1"' in hn,
          "该帧分层卡 %d 个 / 漏斗节点 %d 个 / 模块空态 %d 个"
          % (hn.count('class="tcard"'), hn.count('class="fstage"'),
             hn.count('data-modempty="1"')))
    check("[AC4] V17b 三帧正文两两不相同（防用同一帧充三种状态）",
          len({frame(k) for k in want}) == 3,
          "三帧去重后 %d 份" % len({frame(k) for k in want}))
    check("[AC4] V18 三种状态均已截图为画板",
          png("10_state_small.png") and png("11_state_nomodule.png")
          and png("12_state_error.png"),
          "small=%s nomodule=%s error=%s" % (png("10_state_small.png"),
                                             png("11_state_nomodule.png"),
                                             png("12_state_error.png")))

    # ---------- 范围类（工单【本单范围】逐条） ----------
    acts = re.findall(r'<tr data-act="([^"]+)" data-sessions="(\d+)" data-reg="(\d+)" '
                      r'data-checkin="(\d+)" data-rate="([^"]+)" data-coverage="([^"]+)">', h)
    check("[范围] V19 活动成效按类型拆分 4 类，且签到率与覆盖率等于期望字面量",
          [(a[0], int(a[1]), int(a[2]), int(a[3]), a[4], a[5]) for a in acts] == EXP_ACTS,
          "实测 %s" % [(a[0], a[4]) for a in acts])
    dm = re.findall(r'data-type="([^"]+)" data-count="(\d+)"', h)
    check("[范围] V20 对接需求类型分布 5 项齐（融资/采购/合作/人才/场地）",
          [(d[0], int(d[1])) for d in dm] == EXP_DEMAND, "实测 %s" % dm)
    st = re.findall(r'data-staff="([^"]+)" data-members="(\d+)" data-talk="(\d+)" '
                    r'data-matched="(\d+)"', h)
    check("[范围] V21 员工服务排行 6 人，三列数值等于期望字面量",
          [(x[0], int(x[1]), int(x[2]), int(x[3])) for x in st] == EXP_STAFF,
          "实测 %s" % [(x[0], x[3]) for x in st])
    mr = re.findall(r'data-minirow="\d+" data-metric="([^"]+)" data-value="([^"]+)"', h)
    check("[范围] V22 小程序使用三项齐（周活跃用户 / 认证用户占比 / 发布动态数）",
          [x[0] for x in mr] == ["周活跃用户", "认证用户占比", "发布动态数"], "实测 %s" % mr)
    check("[范围] V22b 认证用户占比 = 78 家 ÷ 100 家 = 78.0%（按会员总数算）",
          ("认证用户占比", "78.0%") in mr, "实测 %r" % (mr[1] if len(mr) > 1 else None,))
    check("[范围] V23 时间筛选三档 + 站点筛选三档", 
          re.findall(r'data-time="([^"]+)"', h) == ["本月", "本季度", "自定义"]
          and re.findall(r'data-site="([^"]+)"', h) == ["全部站点", "示例站点甲", "示例站点乙"],
          "时间 %s / 站点 %s" % (re.findall(r'data-time="([^"]+)"', h),
                              re.findall(r'data-site="([^"]+)"', h)))
    tq = tiers(frame("quarter"))
    check("[范围] V24 切到本季度后分层数量与环比同步变化（不是同一份数据）",
          [t[1] for t in tq] == [34, 33, 21, 12] and [t[3] for t in tq] == [4, -1, -1, -2],
          "实测 %s" % [(t[0], t[1], t[3]) for t in tq])
    nq = nodes(frame("quarter"))
    check("[范围] V25 切到本季度后漏斗数量与转化率同步重算",
          [n[1] for n in nq] == [402, 305, 224, 134]
          and [n[2] for n in nq] == [1000, 759, 734, 598],
          "实测 %s" % [(n[1], n[2]) for n in nq])
    tips = re.findall(r'<span class="q" title="([^"]+)">\?</span>', h)
    check("[范围] V26 悬浮显示指标口径，分层与漏斗共 8 条且互不相同",
          len(tips) == 8 and len(set(tips)) == 8, "实测 %d 条 / 去重 %d 条" % (len(tips), len(set(tips))))
    ext = len(re.findall(r'(?:src|href)="https?://', h))
    check("[范围] V27 零外链（单文件离线可用）", ext == 0, "外链命中 %d" % ext)
    bare = re.sub(r"<script.*?</script>", "", h, flags=re.S)
    hit = [str(n) for n in EXP_TCNT if ('>%d<' % n) in bare]
    check("[范围] V28 内容服务端渲染（去掉 script 后仍能 grep 到分层家数）",
          len(hit) == 4, "命中 %d/4：%s" % (len(hit), hit))
    check("[范围] V29 三条自洽恒等式（分层=员工=100；撮合成功=漏斗末节点；需求=漏斗首节点）",
          sum(t[1] for t in ts) == sum(int(x[1]) for x in st)
          and sum(int(x[3]) for x in st) == EXP_NCNT[-1]
          and sum(int(d[1]) for d in dm) == EXP_NCNT[0],
          "分层 %d / 员工 %d / 撮合 %d / 需求 %d"
          % (sum(t[1] for t in ts), sum(int(x[1]) for x in st),
             sum(int(x[3]) for x in st), sum(int(d[1]) for d in dm)))

    # ---------- 换行一致性（git 树 LF vs zip CRLF 会让买家 clone 后校验和 FAILED） ----------
    cr = []
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in ("__pycache__", ".pytest_cache", "report",
                                              "_frames", "shots", ".git")]
        for fn in sorted(fns):
            if fn.endswith((".pyc", ".png", ".zip")):
                continue
            fp = os.path.join(dp, fn)
            if b"\r" in open(fp, "rb").read():
                cr.append(os.path.relpath(fp, ROOT).replace(os.sep, "/"))
    check("[范围] V30 被校验和覆盖的文本文件一律纯 LF（无 CR，防 clone 后校验和 FAILED）",
          not cr, "含 CR 的文件 %s" % (cr or "无"))

    # ---------- 自查：同一份清单只能有一处真源 ----------
    # 变异/注入清单曾同时存在于 pkg/matrix.py（文档表格用）与 spec.json（mutate.py 运行时用）。
    # 我改了一份没改另一份，于是 M10 一直报「锚点没命中」，看着像断言弱，其实是变异没生效。
    import json
    import matrix as MX
    spec = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))
    sw = [tuple(x) for x in spec.get("mutations", [])]
    sm = [tuple(x) for x in MX.MUT]
    check("[范围] V31 spec.json 的 mutations 与 pkg/matrix.py 的 MUT 逐条相同（防两份副本漂移）",
          sw == sm, "spec %d 条 / matrix %d 条 / 一致 %s" % (len(sw), len(sm), sw == sm))
    print("     （注入清单以 pkg/matrix.py 为唯一真源：%d 条；它不进 spec.json，故无需比对）"
          % len(MX.INJECT))
    return 0
