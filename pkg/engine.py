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
    ("沉睡", 23, 23, "互动 1~2 次 且 活动 0 场 且 登录 1~3 次"),
    ("流失风险", 15, 17, "互动 0 次 且 登录 0 次（连续 60 天无任何互动）"),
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

# ---- 下钻企业清单：四层各一套（虚构企业，四层编号与企业名两两不相交）----
# 为什么必须四套：第一版只渲染了「活跃」层一份清单，openDrill() 只改标题文字、
# 8 行数据从不变化 —— 点「一般/沉睡/流失风险」看到的仍是活跃层的企业，
# 「点击任一分层可打开企业清单」在功能上是假的。而当时的断言 V10~V14 只查
# 「抽屉存在 + 活跃层有 8 行」，属于假绿（只验了我做的那一层）。
DRILL = {
    "活跃": [
        ("M-1001", "蓝湾示例文创有限公司", "金卡", "示例员工甲", "2026-03-01 14:20"),
        ("M-1002", "青禾示例智造有限公司", "金卡", "示例员工乙", "2026-03-01 10:05"),
        ("M-1003", "叁木示例商贸有限公司", "银卡", "示例员工甲", "2026-02-29 16:40"),
        ("M-1004", "云栖示例科技有限公司", "金卡", "示例员工丙", "2026-02-29 09:15"),
        ("M-1005", "合川示例咨询有限公司", "银卡", "示例员工丁", "2026-02-28 17:30"),
        ("M-1006", "澜山示例供应链有限公司", "银卡", "示例员工戊", "2026-02-28 11:50"),
        ("M-1007", "星野示例传媒有限公司", "普通", "示例员工己", "2026-02-27 15:05"),
        ("M-1008", "朴石示例设计有限公司", "普通", "示例员工丙", "2026-02-27 09:40"),
    ],
    "一般": [
        ("M-2001", "临溪示例物流有限公司", "银卡", "示例员工乙", "2026-02-26 16:10"),
        ("M-2002", "东隅示例教育科技有限公司", "银卡", "示例员工丁", "2026-02-26 11:25"),
        ("M-2003", "白鹭示例餐饮管理有限公司", "普通", "示例员工甲", "2026-02-25 17:05"),
        ("M-2004", "鹿鸣示例医疗器械有限公司", "银卡", "示例员工戊", "2026-02-25 10:40"),
        ("M-2005", "嵩屿示例建材有限公司", "普通", "示例员工己", "2026-02-24 15:30"),
        ("M-2006", "南屏示例服饰有限公司", "普通", "示例员工丙", "2026-02-24 09:50"),
        ("M-2007", "鹭洲示例能源服务有限公司", "银卡", "示例员工乙", "2026-02-23 14:15"),
        ("M-2008", "禾丰示例农业科技有限公司", "普通", "示例员工丁", "2026-02-23 08:45"),
    ],
    "沉睡": [
        ("M-3001", "汀州示例印刷有限公司", "普通", "示例员工丙", "2026-01-18 15:40"),
        ("M-3002", "梧川示例机械有限公司", "银卡", "示例员工甲", "2026-01-15 10:20"),
        ("M-3003", "岚谷示例旅游发展有限公司", "普通", "示例员工己", "2026-01-12 16:35"),
        ("M-3004", "松阳示例环保工程有限公司", "普通", "示例员工戊", "2026-01-09 11:05"),
        ("M-3005", "澄江示例检测服务有限公司", "银卡", "示例员工乙", "2026-01-06 14:50"),
        ("M-3006", "笔架示例软件有限公司", "普通", "示例员工丁", "2026-01-03 09:30"),
        ("M-3007", "栖霞示例园林有限公司", "普通", "示例员工丙", "2025-12-28 15:15"),
        ("M-3008", "砚池示例广告有限公司", "普通", "示例员工甲", "2025-12-22 10:55"),
    ],
    "流失风险": [
        ("M-4001", "石渠示例矿业有限公司", "普通", "示例员工己", "2025-10-11 14:30"),
        ("M-4002", "鹤鸣示例酒店管理有限公司", "普通", "示例员工戊", "2025-09-27 09:10"),
        ("M-4003", "雁荡示例茶业有限公司", "银卡", "示例员工乙", "2025-09-15 16:20"),
        ("M-4004", "菱湖示例纺织有限公司", "普通", "示例员工丁", "2025-08-30 11:40"),
        ("M-4005", "矾山示例化工有限公司", "普通", "示例员工丙", "2025-08-16 15:55"),
        ("M-4006", "柳市示例电器有限公司", "普通", "示例员工甲", "2025-07-29 10:05"),
        ("M-4007", "橘乡示例食品有限公司", "普通", "示例员工己", "2025-07-12 14:45"),
        ("M-4008", "竹海示例纸业有限公司", "普通", "示例员工戊", "2025-06-25 09:25"),
    ],
}
DRILL_TIER = "活跃"          # 首屏默认展开该层
DRILL_SHOWN = 8              # 每层示例展示条数（等于该层清单长度）


def drill_rows(tier=None):
    """某层的企业清单；缺省返回默认层（首屏）。"""
    return DRILL[tier or DRILL_TIER]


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


# ===========================================================================
# 多视图数据：时间范围 × 站点 共 9 组，每组内部自洽
# ---------------------------------------------------------------------------
# 客户退回意见 #3：切换时间/站点时只给选中项加 on 类、数据不变，而交互说明
# 承诺「切换后数据同步重算」，截图里数据又确实不同 —— 交付文件与说明对不上。
# 因此这里把 9 组数据全部定义出来，页面把 9 组都渲染进 DOM、切换只做显隐，
# 使「切换即换数据」在不跑 JS 重算的前提下也成立（预检只读 HTML 也能读到）。
#
# 每组必须满足的五条自洽（build 时用 assert 校验，见 selfcheck_views）：
#   ① 四层家数合计 = 该站点会员总数（全部站点 100 / 甲 65 / 乙 35）
#   ② 四层环比之和 = 0
#   ③ 漏斗逐节点不增，且末节点 = 员工撮合成功合计
#   ④ 需求类型合计 = 漏斗首节点
#   ⑤ 员工负责会员合计 = 该站点会员总数
# ===========================================================================
SITE_TOTAL = {"全部站点": 100, "示例站点甲": 65, "示例站点乙": 35}
VIEW_KEYS = [(r, s) for r in RANGES for s in SITES]

_DEMAND_W = [42, 38, 31, 26, 19]
_STAFF_MEM_W = [18, 17, 16, 15, 17, 17]
_STAFF_MATCH_W = [14, 12, 10, 8, 5, 3]

VIEWS = {
    ("本月", "全部站点"): dict(
        tiers=[(28, 24), (34, 36), (23, 23), (15, 17)], funnel=[156, 118, 87, 52],
        acts=[(6, 240, 198, 28), (4, 160, 141, 22), (4, 128, 102, 19), (3, 96, 84, 11)],
        mini=(412, 78, 100, 63)),
    ("本季度", "全部站点"): dict(
        tiers=[(34, 30), (33, 34), (21, 22), (12, 14)], funnel=[402, 305, 224, 134],
        acts=[(15, 620, 512, 28), (10, 410, 362, 22), (9, 330, 266, 19), (7, 240, 210, 11)],
        mini=(428, 80, 100, 121)),
    ("自定义", "全部站点"): dict(
        tiers=[(31, 26), (32, 35), (22, 22), (15, 17)], funnel=[168, 126, 93, 57],
        acts=[(6, 240, 198, 28), (5, 180, 158, 22), (4, 128, 102, 19), (3, 96, 84, 11)],
        mini=(415, 79, 100, 67)),
    ("本月", "示例站点甲"): dict(
        tiers=[(17, 15), (22, 23), (14, 13), (12, 14)], funnel=[101, 76, 56, 33],
        acts=[(4, 160, 132, 19), (3, 120, 106, 15), (3, 96, 77, 13), (2, 64, 56, 7)],
        mini=(268, 51, 65, 41)),
    ("本季度", "示例站点甲"): dict(
        tiers=[(21, 19), (21, 22), (13, 14), (10, 10)], funnel=[256, 193, 141, 86],
        acts=[(10, 410, 338, 19), (7, 290, 256, 15), (6, 220, 176, 13), (5, 170, 148, 7)],
        mini=(278, 53, 65, 79)),
    ("自定义", "示例站点甲"): dict(
        tiers=[(19, 16), (20, 22), (14, 13), (12, 14)], funnel=[109, 82, 60, 37],
        acts=[(4, 160, 132, 19), (4, 140, 124, 15), (3, 96, 77, 13), (2, 64, 56, 7)],
        mini=(270, 52, 65, 44)),
    ("本月", "示例站点乙"): dict(
        tiers=[(11, 9), (12, 13), (8, 8), (4, 5)], funnel=[34, 27, 19, 12],
        acts=[(2, 80, 66, 9), (1, 40, 36, 5), (1, 32, 26, 4), (1, 32, 28, 2)],
        mini=(144, 27, 35, 22)),
    ("本季度", "示例站点乙"): dict(
        tiers=[(13, 11), (13, 13), (6, 7), (3, 4)], funnel=[76, 58, 41, 22],
        acts=[(4, 180, 148, 9), (3, 120, 108, 5), (2, 72, 58, 4), (2, 64, 56, 2)],
        mini=(150, 28, 35, 31)),
    ("自定义", "示例站点乙"): dict(
        tiers=[(12, 10), (12, 13), (8, 8), (3, 4)], funnel=[38, 29, 21, 13],
        acts=[(2, 80, 66, 9), (2, 72, 62, 5), (1, 32, 26, 4), (1, 32, 28, 2)],
        mini=(146, 27, 35, 24)),
}


def _split(total, weights):
    """按权重把整数 total 拆成若干整数，最大余数法；和恒等于 total（不碰 float）。"""
    total = int(total)
    sw = sum(weights)
    raw = [total * w for w in weights]
    base = [x // sw for x in raw]
    rem = total - sum(base)
    order = sorted(range(len(weights)), key=lambda i: (-(raw[i] % sw), i))
    for i in order[:rem]:
        base[i] += 1
    return base


def view_of(rng=None, site=None):
    return VIEWS[(rng or RANGES[0], site or SITES[0])]


def view_no(rng=None, site=None):
    return VIEW_KEYS.index((rng or RANGES[0], site or SITES[0]))


def view_tiers(rng=None, site=None):
    """[(层名, 本月, 上月, 环比, 阈值说明)]"""
    v = view_of(rng, site)
    return [(TIERS[i][0], c, p, c - p, TIERS[i][3])
            for i, (c, p) in enumerate(v["tiers"])]


def view_funnel(rng=None, site=None):
    """[(节点, 数量, 转化率串, 平均撮合天数串)]"""
    v = view_of(rng, site)
    nums = v["funnel"]
    out = []
    for i, (nm, _n, d10, _rule) in enumerate(FUNNEL):
        prev = nums[i - 1] if i else nums[i]
        out.append((nm, nums[i], fmt_dp1(conv_dp1(nums[i], prev)), fmt_x10(d10)))
    return out


def view_demand(rng=None, site=None):
    v = view_of(rng, site)
    nums = _split(v["funnel"][0], _DEMAND_W)
    return [(DEMAND_TYPES[i][0], nums[i]) for i in range(len(DEMAND_TYPES))]


def view_staff(rng=None, site=None):
    v = view_of(rng, site)
    mem = _split(SITE_TOTAL[site or SITES[0]], _STAFF_MEM_W)
    mat = _split(v["funnel"][3], _STAFF_MATCH_W)
    rows = [dict(name=STAFF[i][0], members=mem[i], talk=mem[i] * 5 + (6 - i) * 2,
                 matched=mat[i]) for i in range(len(STAFF))]
    rows.sort(key=lambda r: (-r["matched"], -r["talk"]))
    return rows


def view_acts(rng=None, site=None):
    v = view_of(rng, site)
    return [(ACTIVITIES[i][0], a[0], a[1], a[2], fmt_dp1(pct_dp1(a[2], a[1])),
             fmt_dp1(a[3] * 10)) for i, a in enumerate(v["acts"])]


def view_act_totals(rng=None, site=None):
    rs = view_acts(rng, site)
    s = sum(r[1] for r in rs)
    reg = sum(r[2] for r in rs)
    chk = sum(r[3] for r in rs)
    return s, reg, chk, fmt_dp1(pct_dp1(chk, reg))


def view_mini(rng=None, site=None):
    v = view_of(rng, site)
    wau, cer, tot, posts = v["mini"]
    return [("周活跃用户", "%d 人" % wau, "近 7 天至少登录 1 次"),
            ("认证用户占比", fmt_dp1(pct_dp1(cer, tot)),
             "%d / %d 家已认证" % (cer, tot)),
            ("发布动态数", "%d 条" % posts, "本月会员发布的动态总数")]


# ---- 下钻清单：按（时间, 站点, 层）生成，同一视图内四层编号与企业名两两不相交 ----
_AREA = ["蓝湾", "青禾", "叁木", "云栖", "合川", "澜山", "星野", "朴石",
         "临溪", "东隅", "白鹭", "鹿鸣", "嵩屿", "南屏", "鹭洲", "禾丰",
         "汀州", "梧川", "岚谷", "松阳", "澄江", "笔架", "栖霞", "砚池",
         "石渠", "鹤鸣", "雁荡", "菱湖", "矾山", "柳市", "橘乡", "竹海",
         "清源", "望江", "梧桐", "翡翠", "锦屏", "紫金", "银杏", "丹霞",
         "碧云", "瑞雪", "长风", "静水", "天目", "齐云", "雪窦", "仙都"]
_IND = ["文创", "智造", "商贸", "科技", "咨询", "供应链", "传媒", "设计",
        "物流", "教育", "餐饮", "医疗", "建材", "服饰", "能源", "农业",
        "印刷", "机械", "旅游", "环保", "检测", "软件", "园林", "广告"]
_LEVELS = ["金卡", "银卡", "普通"]
_DATES = ["2026-03-%02d %02d:%02d" % (d, h, m)
          for d, h, m in [(1, 14, 20), (1, 10, 5), (2, 16, 40), (2, 9, 15),
                          (3, 17, 30), (3, 11, 50), (4, 15, 5), (4, 9, 40)]]


def drill_for(rng=None, site=None, tier=None):
    """某视图某层的企业清单（最多 8 行；该层不足 8 家时按真实家数给）。"""
    ti = [t[0] for t in TIERS].index(tier or TIERS[0][0])
    vi = view_no(rng, site)
    cnt = view_tiers(rng, site)[ti][1]
    n = min(DRILL_SHOWN, cnt)
    out = []
    for i in range(n):
        k = ti * 8 + i
        out.append(("M-%d%02d%02d" % (ti + 1, vi + 1, i + 1),
                    _AREA[k % len(_AREA)] + "示例" + _IND[(ti * 5 + i) % len(_IND)] + "有限公司",
                    _LEVELS[(i + ti) % 3], STAFF[(i + ti) % len(STAFF)][0],
                    _DATES[i % len(_DATES)]))
    return out


def drill_all(rng=None, site=None):
    return {t[0]: drill_for(rng, site, t[0]) for t in TIERS}


def selfcheck_views():
    """九组数据逐组校验五条自洽；返回问题清单（空=全部通过）。"""
    bad = []
    for (rng, site), v in VIEWS.items():
        tot = SITE_TOTAL[site]
        tc = [c for c, _p in v["tiers"]]
        tp = [p for _c, p in v["tiers"]]
        fn = v["funnel"]
        dem = [n for _k, n in view_demand(rng, site)]
        st = view_staff(rng, site)
        if sum(tc) != tot:
            bad.append("%s/%s 分层合计 %d ≠ %d" % (rng, site, sum(tc), tot))
        if sum(tc) - sum(tp) != 0:
            bad.append("%s/%s 环比之和 %d ≠ 0" % (rng, site, sum(tc) - sum(tp)))
        if any(fn[i] > fn[i - 1] for i in range(1, 4)):
            bad.append("%s/%s 漏斗非单调 %s" % (rng, site, fn))
        if sum(dem) != fn[0]:
            bad.append("%s/%s 需求合计 %d ≠ 首节点 %d" % (rng, site, sum(dem), fn[0]))
        if sum(s["members"] for s in st) != tot:
            bad.append("%s/%s 员工负责合计 ≠ %d" % (rng, site, tot))
        if sum(s["matched"] for s in st) != fn[3]:
            bad.append("%s/%s 员工撮合合计 %d ≠ 末节点 %d"
                       % (rng, site, sum(s["matched"] for s in st), fn[3]))
        for t in [x[0] for x in TIERS]:
            rows = drill_for(rng, site, t)
            if len(set(x[0] for x in rows)) != len(rows) or len(set(x[1] for x in rows)) != len(rows):
                bad.append("%s/%s/%s 下钻清单有重复编号或企业名" % (rng, site, t))
    return bad
