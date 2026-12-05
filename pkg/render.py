# -*- coding: utf-8 -*-
"""逐行 Markdown 渲染：每个指标项一小节（分层 / 漏斗 / 活动 / 员工 / 小程序）。"""
import engine as E
from kitlib import tables as T


def md_head():
    tot = sum(t[1] for t in E.TIERS)
    L = ["# 管理驾驶舱「会员与对接」分页 · 指标期望表（全部虚构）", "",
         "> 页面 DASH-MEMBER，路径 `/dashboard/member`。会员总数 %d 家（虚构）。" % tot, "",
         "## 一、活跃分层判定阈值（虚构值）", ""]
    L += T.grid(["分层", "本月家数", "上月家数", "环比", "判定阈值"],
                [[n, c, p, "%+d" % (c - p), r] for n, c, p, r in E.TIERS])
    L += ["", "合计 **%d 家**；上月合计 **%d 家**（分层为互斥全集，环比之和为 0）。"
          % (tot, sum(t[2] for t in E.TIERS)), "",
          "## 二、资源对接漏斗", ""]
    L += T.grid(["节点", "数量", "层间转化率", "平均撮合天数"],
                [[n, c, cv, d] for n, c, cv, d in E.funnel_rows()])
    L += ["", "首节点以自身为分母，恒 100.0%；转化率 = 本节点 ÷ 上一节点，整数 half-up 到 0.1%。", "",
          "## 三、对接需求类型分布", ""]
    tot_d = sum(n for _, n in E.DEMAND_TYPES)
    L += T.grid(["类型", "条数", "占比"],
                [[k, v, E.fmt_dp1(E.pct_dp1(v, tot_d))] for k, v in E.DEMAND_TYPES])
    L += ["", "合计 **%d 条**，等于漏斗首节点「发起」的数量。" % tot_d, "",
          "## 四、活动成效（按活动类型拆分）", ""]
    L += T.grid(["类型", "场次", "报名人次", "签到人次", "签到率", "会员参与覆盖率"],
                [[n, s, reg, chk, r, cov] for n, s, reg, chk, r, cov in E.act_rows()])
    s, reg, chk, rate = E.act_totals()
    L += ["", "合计 **%d 场** · 报名 **%d 人次** · 签到 **%d 人次** · 签到率 **%s**"
          % (s, reg, chk, rate), "",
          "## 五、员工服务排行", ""]
    L += T.grid(["员工", "负责会员数", "本月互动次数", "撮合成功数"],
                [[r["name"], r["members"], r["talk"], r["matched"]] for r in E.staff_rows()])
    L += ["", "负责会员数合计 **%d 家**（等于会员总数）；撮合成功数合计 **%d 次**"
          "（等于漏斗末节点）。" % (sum(r["members"] for r in E.staff_rows()),
                                sum(r["matched"] for r in E.staff_rows())), "",
          "## 六、小程序使用", ""]
    L += T.grid(["指标", "数值", "口径"], [[n, v, note] for n, v, note in E.mini_rows()])
    L += ["", "## 七、自洽校验（三条恒等式）", "",
          "| 恒等式 | 左 | 右 |", "| --- | --- | --- |",
          "| 分层家数合计 = 会员总数 | %d | 100 |" % tot,
          "| 员工负责会员合计 = 会员总数 | %d | 100 |" % sum(r["members"] for r in E.staff_rows()),
          "| 员工撮合成功合计 = 漏斗末节点 | %d | %d |"
          % (sum(r["matched"] for r in E.staff_rows()), E.FUNNEL[-1][1]),
          "| 需求类型合计 = 漏斗首节点 | %d | %d |" % (tot_d, E.FUNNEL[0][1]), ""]
    return L


def md_section(c):
    return ["## %s %s" % (c["case_id"], c["item"]), "",
            "- 所属模块：**%s**" % c["scope"],
            "- 数量：**%s**" % (c["count"] if c["count"] != "" else "—"),
            "- 比例：**%s**" % (c["ratio_pct"] or "—"),
            "- 天数：**%s**" % (c["days"] or "—"),
            "- 说明：%s" % c["note"], ""]
