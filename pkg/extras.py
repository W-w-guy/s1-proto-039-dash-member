# -*- coding: utf-8 -*-
"""附加交付物：单文件原型 + 独立占位页 + 四帧状态画板 + 真实浏览器截图 + 交互说明 + 验收判据表。

交付形态（本条来自客户退回意见）：**能被双击打开、点了真有反应的文件**必须随包交付。
上一版把 14 帧全放在 docs/_frames/（打包时被排除），交付出去的 docs/index.html 又是
「主画板」那一帧、不带抽屉，于是点分层毫无反应。现在：
  · docs/index.html         单文件原型：9 组视图 + 四层抽屉 + 四个状态画板（?state=）
  · docs/f_placeholder.html 会员 360 占位页（独立可打开，交互说明 I2 直接指向它）
  · docs/state_*.html       四帧状态画板（与 10~13 张截图一一对应）
  · docs/_frames/           仅供截图渲染，不进 zip（不依赖它也能复核）
"""
import os

import engine as E
import matrix as MX
import page as P
from kitlib import shot as S_
from kitlib import tables as T

# 截图作业：(帧名, png, 宽, 高)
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

# 交付到 docs/ 顶层、必须进 zip 的文件：(文件名, 帧名)
DELIVER = [("index.html", "main"),
           ("f_placeholder.html", "placeholder"),
           ("state_small.html", "small"),
           ("state_nomodule.html", "nomodule"),
           ("state_error.html", "error"),
           ("state_loading.html", "loading")]


def write_extras(docs):
    out = []
    bad = E.selfcheck_views()
    if bad:
        print("[FAIL] 视图数据不自洽：%s" % bad)
        raise SystemExit(2)
    for fn, frame in DELIVER:
        p = os.path.join(docs, fn)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(P.build(frame))
        print("WROTE docs/%s %d bytes" % (fn, os.path.getsize(p)))
        out.append(p)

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
         "> 单文件 HTML，零外链，断网双击即可打开。内容由服务端渲染进 HTML，JS 只负责显隐与切换。",
         "> 会员总数：全部站点 100 家、示例站点甲 65 家、示例站点乙 35 家（虚构）；分层阈值为虚构值。", "",
         "## 〇、随包交付的可打开文件", "",
         "| 文件 | 内容 | 怎么打开 |", "| --- | --- | --- |",
         "| `index.html` | 主画板（含全部 9 组视图 + 四层下钻抽屉 + 四个状态画板） | 双击 |",
         "| `f_placeholder.html` | 会员 360 占位页（下钻清单里「打开会员 360」的落点） | 双击，或从清单点链接 |",
         "| `state_small.html` | 状态画板 · 样本不足 | 双击（等价于 `index.html?state=small`） |",
         "| `state_nomodule.html` | 状态画板 · 某模块无数据（其余模块照常渲染） | 双击（等价于 `index.html?state=nomodule`） |",
         "| `state_error.html` | 状态画板 · 报错 | 双击（等价于 `index.html?state=error`） |",
         "| `state_loading.html` | 状态画板 · 加载中 | 双击（等价于 `index.html?state=loading`） |", "",
         "`index.html` 还支持三个查询参数，便于直接定位到某一画面：", "",
         "- `?view=本季度|全部站点` —— 直接打开某组（时间 × 站点）视图；",
         "- `?open=活跃` —— 打开某一层的企业清单抽屉；",
         "- `?state=small` —— 直接显示某一帧状态画板。", "",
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
         "| I1 | 点击任一分层卡片 | 打开**该层**企业清单抽屉（四层各一份数据，切换只做显隐），列出会员编号、企业名、等级、负责员工、最近互动时间 |",
         "| I2 | 点击清单内「打开会员 360」 | 跳转会员 360 占位页 `f_placeholder.html`（随包交付，双击也可直接打开） |",
         "| I3 | 悬浮指标后的 ? | 显示该指标口径（分层阈值与漏斗节点定义） |",
         "| I4 | 切换时间范围 | 本月 / 本季度 / 自定义（自定义为 %s 至 %s）；**切换后分层、漏斗、需求、活动、员工、小程序六个模块的数据同步换成该区间的数据** |" % E.CUSTOM_RANGE,
         "| I5 | 切换站点 | 全部站点 / 示例站点甲 / 示例站点乙；**切换后数据同步重算**（会员总数 100 / 65 / 35，四层家数、漏斗、活动、员工均按该站点给出） |",
         "| I6 | 查询参数 `?state=` | 直接显示样本不足 / 某模块无数据 / 报错 / 加载中四帧之一 |", "",
         "## 三、9 组视图的数据（切换即换数据，全部写在 HTML 里）", "",
         "| 时间 | 站点 | 会员总数 | 四层家数 | 漏斗首/末节点 |", "| --- | --- | --- | --- | --- |"]
    for (rng, site) in E.VIEW_KEYS:
        ts = [t[1] for t in E.view_tiers(rng, site)]
        fn = E.view_funnel(rng, site)
        L.append("| %s | %s | %d | %s | %d / %d |"
                 % (rng, site, E.SITE_TOTAL[site], " / ".join(str(x) for x in ts),
                    fn[0][1], fn[3][1]))
    L += ["", "## 四、口径", ""]
    L += ["- **%s**：%s" % (n, r) for n, _c, _p, r in E.TIERS]
    L += ["- 环比 = 本月家数 − 上月家数（正为增加）；四层为互斥全集，家数合计 = 该站点会员总数、环比之和 0",
          "- 层间转化率 = 本节点数量 ÷ 上一节点数量，保留 1 位小数（整数 half-up，不碰 float）",
          "- 首节点「发起」以自身为分母，恒 100.0%",
          "- 平均撮合天数 = 从发起到达到该节点的自然日数均值",
          "- 自洽恒等式（每组视图各自成立，生成时逐组断言）：分层家数合计 = 员工负责会员合计 = 该站点会员总数；"
          "员工撮合成功合计 = 该组漏斗末节点；需求类型合计 = 该组漏斗首节点", ""]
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
        L.append("| %s | `%s` |" % (name, rel))
    L += ["", "## 五、真点击复核（任何人都能跑）", "",
          "```bash",
          "python tools/verify.py          # 结构与内容断言（不依赖浏览器）",
          "python tools/e2e_click.py       # 真实浏览器点击：点分层真的打开清单、点链接真的到占位页、",
          "                                # 切时间/站点数据真的变、?state= 真的切到对应画板",
          "```", "",
          "`e2e_click.py` 需要本机有 Playwright 或 Chromium/Edge；没有时它会明确报 SKIP 而不是假装通过。", ""]
    return L
