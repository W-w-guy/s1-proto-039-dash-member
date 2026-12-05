# -*- coding: utf-8 -*-
"""管理驾驶舱「会员与对接」分页（DASH-MEMBER）原型引擎（全部虚构数据）。

口径（虚构，页面与文档须逐字一致）：
  · 页面 DASH-MEMBER，路径 /dashboard/member
  · 活跃分层 4 层，判定阈值（虚构）：近 30 天互动次数、活动参与场次、小程序登录次数三项综合
      活跃     互动 ≥ 8 且 活动 ≥ 2 且 登录 ≥ 10
      一般     互动 3~7 且（活动 ≥ 1 或 登录 ≥ 4）
      沉睡     互动 1~2 且 登录 1~3
      流失风险 互动 0 且 登录 0（连续 60 天无任何互动）
  · 环比 = 本月企业数 − 上月企业数（正为增加）
  · 对接漏斗 4 节点：发起 → 员工审核通过 → 对方确认 → 撮合成功
      层间转化率 = 本节数量 ÷ 上一节数量，保留 1 位小数（整数 half-up，不碰 float）
      首节点以自身为分母，恒 100.0%
      平均撮合天数 = 从发起到达到该节点的自然日数均值（×10 存整数）
  · 样本少于 10 家时提示「样本不足 10 家，环比仅供参考」
"""
SMALL_SAMPLE = 10          # 样本不足阈值（家，虚构）

# ---- 活跃分层：名称 / 本月家数 / 上月家数 / 阈值说明 ----
TIERS = [
    ("活跃", 28, 24, "互动 ≥ 8 次 且 活动 ≥ 2 场 且 小程序登录 ≥ 10 次"),
    ("一般", 34, 36, "互动 3~7 次 且（活动 ≥ 1 场 或 登录 ≥ 4 次）"),
    ("沉睡", 23, 22, "互动 1~2 次 且 活动 0 场 且 登录 1~3 次"),
    ("流失风险", 15, 18, "互动 0 次 且 登录 0 次（连续 60 天无任何互动）"),
]

# ---- 对接漏斗 4 节点：名称 / 数量 / 平均撮合天数 ×10 / 口径 ----
FUNNEL = [
    ("发起", 156, 0, "发起 = 会员在本月首次提交对接需求"),
    ("员工审核通过", 118, 12, "员工审核通过 = 服务经理确认需求真实且要素齐全"),
    ("对方确认", 87, 24, "对方确认 = 被对接方在 5 个工作日内答复可谈"),
    ("撮合成功", 52, 86, "撮合成功 = 双方完成首次正式会面并登记结果"),
]

# ---- 对接需求类型分布（合计 = 发起 156）----
DEMAND_TYPES = [("融资", 42), ("采购", 38), ("合作", 31), ("人才", 26), ("场地", 19)]

# ---- 活动成效（按活动类型拆分）----
ACTIVITIES = [
    ("沙龙", 6, 240, 198, 28),
    ("培训", 4, 160, 141, 22),
    ("路演", 4, 128, 102, 19),
    ("私董会", 3, 96, 84, 11),
]

# ---- 员工服务排行：姓名 / 负责会员数 / 本月互动次数 / 撮合成功数 ----
STAFF = [
    ("示例员工甲", 18, 96, 14),
    ("示例员工乙", 17, 88, 12),
    ("示例员工丙", 16, 74, 10),
    ("示例员工丁", 15, 61, 8),
    ("示例员工戊", 17, 55, 5),
    ("示例员工己", 17, 48, 3),
]

# ---- 小程序使用 ----
MINI = {"wau": 412, "certified": 78, "total": 100, "posts": 63}

# ---- 时间与站点筛选 ----
RANGES = ["本月", "本季度", "自定义"]
SITES = ["全部站点", "示例站点甲", "示例站点乙"]
QUARTER = {"tiers": [("活跃", 34, 30), ("一般", 33, 34), ("沉睡", 21, 22), ("流失风险", 12, 14)],
           "funnel": [("发起", 402, 0), ("员工审核通过", 305, 12),
                      ("对方确认", 224, 24), ("撮合成功", 134, 86)]}
SITE_B = {"tiers": [("活跃", 11, 9), ("一般", 12, 13), ("沉睡", 8, 8), ("流失风险", 3, 4)],
          "funnel": [("发起", 34, 0), ("员工审核通过", 27, 12),
                     ("对方确认", 19, 24), ("撮合成功", 12, 86)]}
CUSTOM_RANGE = ("2026-02-01", "2026-02-29")

# ---- 下钻企业清单（活跃层，虚构企业）----
DRILL_TIER = "活跃"
DRILL_ROWS = [
    ("M-1001", "蓝湾示例文创有限公司", "金卡", "示例员工甲", "2026-03-01 14:20"),
    ("M-1002", "青禾示例智造有限公司", "金卡", "示例员工乙", "2026-03-01 10:05"),
    ("M-1003", "叁木示例商贸有限公司", "银卡", "示例员工甲", "2026-02-29 16:40"),
    ("M-1004", "云栖示例科技有限公司", "金卡", "示例员工丙", "2026-02-29 09:15"),
    ("M-1005", "合川示例咨询有限公司", "银卡", "示例员工丁", "2026-02-28 17:30"),
    ("M-1006", "澜山示例供应链有限公司", "银卡", "示例员工戊", "2026-02-28 11:50"),
    ("M-1007", "星野示例传媒有限公司", "普通", "示例员工己", "2026-02-27 15:05"),
    ("M-1008", "朴石示例设计有限公司", "普通", "示例员工丙", "2026-02-27 09:40"),
]


def conv_dp1(cur, prev):
    """层间转化率，单位 0.1%，整数 half-up（不碰 float）。"""
    if prev <= 0:
        return 1000 if cur > 0 else 0
    return (int(cur) * 1000 + int(prev) // 2) // int(prev)


def pct_dp1(num, den):
    """比例，单位 0.1%，整数 half-up。"""
    if den <= 0:
        return 0
    return (int(num) * 1000 + int(den) // 2) // int(den)


def fmt_dp1(v):
    return "%d.%d%%" % (v // 10, v % 10)


def fmt_x10(v):
    return "%d.%d" % (v // 10, v % 10)


def tier_rows():
    """[(层名, 本月, 上月, 环比, 阈值说明)]"""
    return [(n, cur, prev, cur - prev, rule) for n, cur, prev, rule in TIERS]


def tier_conv():
    """每层占会员总数比例（0.1% 整数）。"""
    tot = sum(t[1] for t in TIERS) or 1
    return [pct_dp1(t[1], tot) for t in TIERS]


def funnel_rows():
    """[(节点, 数量, 转化率串, 平均撮合天数串)]"""
    out = []
    for i, (nm, n, d10, _rule) in enumerate(FUNNEL):
        prev = FUNNEL[i - 1][1] if i else n
        out.append((nm, n, fmt_dp1(conv_dp1(n, prev)), fmt_x10(d10)))
    return out


def funnel_conv():
    return [conv_dp1(FUNNEL[i][1], FUNNEL[i - 1][1] if i else FUNNEL[i][1])
            for i in range(len(FUNNEL))]


def act_rows():
    """[(类型, 场次, 报名, 签到, 签到率串, 会员参与覆盖率串)]"""
    return [(n, s, reg, chk, fmt_dp1(pct_dp1(chk, reg)), fmt_dp1(cov * 10))
            for n, s, reg, chk, cov in ACTIVITIES]


def act_totals():
    s = sum(a[1] for a in ACTIVITIES)
    reg = sum(a[2] for a in ACTIVITIES)
    chk = sum(a[3] for a in ACTIVITIES)
    return s, reg, chk, fmt_dp1(pct_dp1(chk, reg))


def staff_rows():
    return [dict(name=n, members=m, talk=t, matched=k) for n, m, t, k in STAFF]


def mini_rows():
    cer = pct_dp1(MINI["certified"], MINI["total"])
    return [("周活跃用户", "%d 人" % MINI["wau"], "近 7 天至少登录 1 次"),
            ("认证用户占比", fmt_dp1(cer), "%d / %d 家已认证" % (MINI["certified"], MINI["total"])),
            ("发布动态数", "%d 条" % MINI["posts"], "本月会员发布的动态总数")]


def balanced():
    """自洽校验：分层合计 = 员工负责会员合计 = 100。"""
    return (sum(t[1] for t in TIERS), sum(s[1] for s in STAFF),
            sum(t[2] for t in TIERS))


def drill_rows():
    return DRILL_ROWS


def small_sample(cnts=None):
    return min(cnts or [t[1] for t in TIERS]) < SMALL_SAMPLE


# ---- 逐行期望表（tools/gen.py 用）----
COLUMNS = ["case_id", "scope", "item", "count", "ratio_pct", "days", "note"]


def build_cases():
    rows = []
    for i, (n, cur, prev, diff, rule) in enumerate(tier_rows()):
        rows.append(dict(case_id="T%d" % (i + 1), scope="活跃分层", item=n, count=cur,
                         ratio_pct=fmt_dp1(pct_dp1(cur, sum(t[1] for t in TIERS))),
                         days="", note="环比 %+d；%s" % (diff, rule)))
    for i, (n, cur, cv, d) in enumerate(funnel_rows()):
        rows.append(dict(case_id="F%d" % (i + 1), scope="对接漏斗", item=n, count=cur,
                         ratio_pct=cv, days=d, note=FUNNEL[i][3]))
    for i, (n, s, reg, chk, rate, cov) in enumerate(act_rows()):
        rows.append(dict(case_id="A%d" % (i + 1), scope="活动成效", item=n, count=s,
                         ratio_pct=rate, days="", note="报名 %d 人次，签到 %d 人次，覆盖率 %s"
                         % (reg, chk, cov)))
    for i, r in enumerate(staff_rows()):
        rows.append(dict(case_id="S%d" % (i + 1), scope="员工服务排行", item=r["name"],
                         count=r["members"], ratio_pct="", days="",
                         note="本月互动 %d 次，撮合成功 %d 次" % (r["talk"], r["matched"])))
    for i, (n, v, note) in enumerate(mini_rows()):
        rows.append(dict(case_id="M%d" % (i + 1), scope="小程序使用", item=n, count="",
                         ratio_pct=v if "%" in v else "", days="", note="%s（原始值 %s）" % (note, v)))
    return rows


CASES = build_cases()
CATS = [("K1", "活跃分层"), ("K2", "对接漏斗"), ("K3", "活动成效"),
        ("K4", "员工服务排行"), ("K5", "小程序使用")]


def case_id(c):
    return c["case_id"]


def cats_of(c):
    return {"活跃分层": ["K1"], "对接漏斗": ["K2"], "活动成效": ["K3"],
            "员工服务排行": ["K4"], "小程序使用": ["K5"]}[c["scope"]]


def row_of(c):
    return c
