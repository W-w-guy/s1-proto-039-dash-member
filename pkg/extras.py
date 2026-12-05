# -*- coding: utf-8 -*-
"""附加交付物：14 帧 HTML + 真实浏览器截图 + 交互说明 + 验收判据表。"""
import os

import engine as E
import matrix as MX
import page as P
from kitlib import shot as S_
from kitlib import tables as T

JOBS = [
    ("main",        "01_dash_member.png",        1440, 1700),
    ("quarter",     "02_range_quarter.png",      1440, 1700),
    ("custom",      "03_range_custom.png",       1440, 1700),
    ("siteb",       "04_site_b.png",             1440, 1700),
    ("drill",       "08_drill_tier.png",         1440, 1700),
    ("placeholder", "09_placeholder_member360.png", 1440, 800),
    ("small",       "10_state_small.png",        1440, 760),
    ("nomodule",    "11_state_nomodule.png",     1440, 1700),
    ("error",       "12_state_error.png",        1440, 760),
    ("loading",     "13_state_loading.png",      1440, 700),
]


def write_extras(docs):
    out = []
    idx = os.path.join(docs, "index.html")
    with open(idx, "w", encoding="utf-8", newline="\n") as f:
        f.write(P.build("main"))
    out.append(idx)

    shotdir = os.path.join(docs, "shots")
    tmpdir = os.path.join(docs, "_frames")
    os.makedirs(shotdir, exist_ok=True)
    os.makedirs(tmpdir, exist_ok=True)
    jobs = []
    for frame, png, w, h in JOBS:
        fp = os.path.join(tmpdir, "f_%s.html" % frame)
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(P.build(frame))
        jobs.append((fp, png, w, h))
    if os.environ.get("AGENT_SKIP_SHOTS") == "1":
        print("SHOTS skipped by AGENT_SKIP_SHOTS=1")
    else:
        res = S_.shoot_many(jobs, shotdir)
        print("SHOTS %d/%d 成功" % (sum(1 for _, ok, _ in res if ok), len(res)))

    out.append(T.write_text(os.path.join(docs, "INTERACTION.md"), _interaction()))
    out.append(T.write_text(os.path.join(docs, "VERIFICATION_MATRIX.md"), _matrix()))
    return out


def _interaction():
    L = ["# 交互说明（管理驾驶舱 · 会员与对接分页 DASH-MEMBER，全部虚构）", "",
         "> 单文件 HTML，零外链，断网双击即可打开。内容由服务端渲染进 HTML，JS 只负责交互。",
         "> 会员总数 100 家（虚构）；分层阈值为虚构值。", "",
         "## 一、页面结构", "",
         "| 区块 | 内容 |", "| --- | --- |",
         "| 顶部筛选 | 时间范围（%s）、站点（%s） |" % (" / ".join(E.RANGES), " / ".join(E.SITES)),
         "| 会员活跃分层 | %s 四层，每层显示家数、占比、环比与判定阈值 |"
         % " / ".join(t[0] for t in E.TIERS),
         "| 资源对接漏斗 | %s 四节点，显示数量、层间转化率与平均撮合天数 |"
         % " → ".join(f[0] for f in E.FUNNEL),
         "| 对接需求类型分布 | %s |" % " / ".join(k for k, _ in E.DEMAND_TYPES),
         "| 小程序使用 | 周活跃用户、认证用户占比、发布动态数 |",
         "| 活动成效 | 按活动类型（%s）拆分场次、报名、签到率、覆盖率 |"
         % " / ".join(a[0] for a in E.ACTIVITIES),
         "| 员工服务排行 | 负责会员数、本月互动次数、撮合成功数（按撮合成功数降序） |", "",
         "## 二、交互点", "",
         "| 编号 | 触发 | 效果 |", "| --- | --- | --- |",
         "| I1 | 点击任一分层卡片 | 打开该层企业清单抽屉，列出企业名、等级、负责员工、最近互动时间 |",
         "| I2 | 点击清单内「打开会员 360」 | 跳转会员 360 占位页 `f_placeholder.html` |",
         "| I3 | 悬浮指标后的 ? | 显示该指标口径（分层阈值与漏斗节点定义） |",
         "| I4 | 切换时间范围 | 本月 / 本季度 / 自定义（自定义显示 %s 至 %s） |" % E.CUSTOM_RANGE,
         "| I5 | 切换站点 | 全部站点 / 示例站点甲 / 示例站点乙（切换后数据同步重算） |", "",
         "## 三、口径", ""]
    L += ["- **%s**：%s" % (n, r) for n, _c, _p, r in E.TIERS]
    L += ["- 环比 = 本月家数 − 上月家数（正为增加）；四层为互斥全集，家数合计 100、环比之和 0",
          "- 层间转化率 = 本节点数量 ÷ 上一节点数量，保留 1 位小数（整数 half-up，不碰 float）",
          "- 首节点「发起」以自身为分母，恒 100.0%",
          "- 平均撮合天数 = 从发起到达到该节点的自然日数均值",
          "- 三条自洽恒等式：分层家数合计 = 员工负责会员合计 = 100；员工撮合成功合计 = 漏斗末节点 52；需求类型合计 = 漏斗首节点 156", ""]
    return L


def _matrix():
    L = ["# 验收判据表（VERIFICATION_MATRIX）", "",
         "> 断言编号与 `python tools/verify.py` 的输出逐行对应；任何一条失败即非零退出。", "",
         "## 一、AC 判据", "",
         "| AC | 断言 | 判据 | 判定方式 |", "| --- | --- | --- | --- |"]
    for ac, ids, rule, how in MX.RULE:
        L.append("| %s | %s | %s | %s |" % (ac, " / ".join(ids), rule, how))
    L += ["", "## 二、范围类判据（工单【本单范围】逐条）", "",
          "| AC | 断言 | 判据 | 判定方式 |", "| --- | --- | --- | --- |"]
    for ac, ids, rule, how in MX.STRUCT_RULE:
        L.append("| %s | %s | %s | %s |" % (ac, " / ".join(ids), rule, how))
    L += ["", "## 三、缺陷注入清单（%d 处）" % len(MX.INJECT), "",
          "> 每处都必须让 `python tools/verify.py` 变红。任一未被抓到即判该判据失效，与交付件缺陷同等严重。", "",
          "| 编号 | AC | 注入内容 | 落点 |", "| --- | --- | --- | --- |"]
    for iid, ac, desc, rel, _old, _new in MX.INJECT:
        L.append("| %s | %s | %s | `%s` |" % (iid, ac, desc, rel))
    L += ["", "## 四、变异清单（%d 处）" % len(MX.MUT), "",
          "| 编号 | 注入内容 | 落点 |", "| --- | --- | --- |"]
    for name, rel, _old, _new in MX.MUT:
        L.append("| %s | %s | `%s` |" % (name.split(" ", 1)[0], name.split(" ", 1)[1], rel))
    L += ["", "## 五、不通过怎么办", "",
          "| 情形 | 处置 |", "| --- | --- |",
          "| 任一断言 FAIL | 判交付件缺陷，整改后整轮重跑 |",
          "| 任一变异 / 注入未被抓到 | 判该判据失效（不是「变异无效」），补强断言或改锚点后重跑 |",
          "| 截图缺失 | 判证据不全，重跑 `python tools/gen.py` 生成 |",
          "| 页面与 CSV 不一致 | 判自洽性缺陷，以 `verify.py` 实测输出为准 |", "",
          "## 六、可独立验收 vs 须集成后验收", "",
          "| 项 | 类型 |", "| --- | --- |",
          "| 四层分层、家数、环比、阈值说明 | 可独立验收（纯静态产物） |",
          "| 漏斗四节点数量、转化率、平均撮合天数 | 可独立验收 |",
          "| 活动成效、需求类型分布、员工排行、小程序使用 | 可独立验收 |",
          "| 分层下钻与会员 360 占位页跳转 | 可独立验收（占位页本身由会员 360 系列实现） |",
          "| 样本不足 / 某模块无数据 / 报错三种状态 | 可独立验收 |",
          "| 接入真实数据源后的实时数值 | **须集成后验收**（本单只交原型） |", ""]
    return L
