# -*- coding: utf-8 -*-
"""真点击复核（Playwright + 真实 Chromium）：把「可点击原型」这件事真的点一遍。

为什么必须单独跑真点击：客户退回意见的核心是「交付的静态 HTML 里点击分层没有任何反应」——
这类缺陷**结构断言抓不到**（卡片有 onclick、抽屉块也在，只是 id 对不上/没渲染进去）。
只有真在浏览器里点一下、看 DOM 可见性有没有变化，才能证明「点了真有反应」。

覆盖 5 组（与客户退回意见逐条对应）：
  E01 初始状态：四层抽屉全部关闭（所以「点了才打开」是可证的）
  E02 点「一般」→ 只打开「一般」那一层，且行数与首行会员编号等于该层数据
  E03 依次点「沉睡」「流失风险」「活跃」→ 打开的抽屉逐层不同，四层企业名两两不相交
  E04 点清单内「打开会员 360」→ 真的跳到 f_placeholder.html，且页面上有占位说明
  E05 切时间（本季度）→ 活跃层家数从 28 变 34；切站点（示例站点乙）→ 变 11 且出现样本不足提示
  E06 ?state=small / nomodule / error / loading → 各自打开对应画板，且其余视图隐藏

退出码：0=全过 / 1=有失败 / 3=本机无浏览器（SKIP，不算通过）
"""
import os
import sys
import urllib.parse

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "pkg"))
import engine as E  # noqa: E402

DOCS = os.path.join(HERE, "docs")
PASS = FAIL = 0


def rec(ok, name, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print("[PASS] %s  %s" % (name, detail))
    else:
        FAIL += 1
        print("[FAIL] %s  %s" % (name, detail))


def url(fn="index.html", **q):
    base = "file:///" + os.path.join(DOCS, fn).replace("\\", "/")
    if q:
        base += "?" + "&".join("%s=%s" % (k, urllib.parse.quote(str(v))) for k, v in q.items())
    return base


def main():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        print("[SKIP] 本机无 Playwright（%s），真点击复核未执行" % type(e).__name__)
        print("SUMMARY 0/0 PASS | SKIP 所有真点击断言")
        return 3
    try:
        pw = sync_playwright().start()
        br = pw.chromium.launch()
    except Exception as e:
        print("[SKIP] 无法启动 Chromium（%s），真点击复核未执行" % str(e)[:120])
        print("SUMMARY 0/0 PASS | SKIP 所有真点击断言")
        return 3

    pg = br.new_page(viewport={"width": 1440, "height": 1000})
    default = "本月|全部站点"
    vno = E.view_no("本月", "全部站点")

    # ---------- E01 初始全部关闭 ----------
    pg.goto(url())
    vis = [pg.is_visible("#drill-%d-%d" % (vno, i)) for i in range(4)]
    rec(not any(vis), "[AC3] E01 初始打开时四层抽屉全部关闭（点击才打开，故「点了有反应」可证）",
        "实测可见性 %s" % vis)

    # ---------- E02 点「一般」 ----------
    pg.click('[data-vs="%s"] .tcard[data-tier="一般"]' % default)
    vis = [pg.is_visible("#drill-%d-%d" % (vno, i)) for i in range(4)]
    rows = pg.eval_on_selector_all(
        '#drill-%d-1 tbody tr' % vno, "els => els.map(e => e.getAttribute('data-member'))")
    want = [r[0] for r in E.drill_for(tier="一般")]
    rec(vis == [False, True, False, False],
        "[AC3] E02 点「一般」后只有「一般」抽屉打开（实测 %s）" % vis, "可见性 %s" % vis)
    rec(rows == want,
        "[AC3] E02b 打开的抽屉里就是「一般」层的数据（%d 行，首行 %s）" % (len(rows), rows[0] if rows else None),
        "实测 %s" % (rows[:3],))

    # ---------- E03 逐层点过去，四层数据两两不相交 ----------
    seen = {}
    for t in ("沉睡", "流失风险", "活跃"):
        pg.click('[data-vs="%s"] .tcard[data-tier="%s"]' % (default, t))
        idx = [x[0] for x in E.TIERS].index(t)
        okv = pg.is_visible("#drill-%d-%d" % (vno, idx))
        ids = pg.eval_on_selector_all(
            '#drill-%d-%d tbody tr' % (vno, idx), "els => els.map(e => e.getAttribute('data-member'))")
        seen[t] = ids
        rec(okv and ids == [r[0] for r in E.drill_for(tier=t)],
            "[AC3] E03 点「%s」打开的是该层自己的清单（%d 行）" % (t, len(ids)), "可见=%s" % okv)
    seen["一般"] = want
    sets = {k: set(v) for k, v in seen.items()}
    pair = [(a, b) for a in seen for b in seen if a < b and sets[a] & sets[b]]
    rec(not pair and sum(len(v) for v in sets.values()) == 32,
        "[AC3] E03b 四次点击拿到的四层清单两两不相交、合计 32 行（防四层共用一份数据）",
        "交集 %s / 合计 %d" % (pair or "无", sum(len(v) for v in sets.values())))

    # ---------- E04 点「打开会员 360」真的跳转 ----------
    pg.click('#drill-%d-0 tbody tr:first-child a[data-jump="member360"]' % vno)
    pg.wait_for_load_state("load")
    rec(pg.url.endswith("f_placeholder.html"),
        "[AC3] E04 点清单里的「打开会员 360」真的跳到占位页", "当前 URL 末段 %s" % pg.url.split("/")[-1])
    rec("会员 360 占位页" in pg.content() and 'data-placeholder="member360"' in pg.content(),
        "[AC3] E04b 占位页真的有占位说明与对接点", "对接点 /members 命中 %s"
        % ("/members" in pg.content()))

    # ---------- E05 切时间 / 站点，数据真的变 ----------
    pg.goto(url())
    before = pg.get_attribute('[data-vs="%s"] .tcard[data-tier="活跃"]' % default, "data-count")
    pg.click('[data-time="本季度"]')
    q = pg.get_attribute('[data-vs="本季度|全部站点"] .tcard[data-tier="活跃"]', "data-count")
    vis_q = pg.is_visible('[data-vs="本季度|全部站点"]')
    rec(before == "28" and q == "34" and vis_q,
        "[范围] E05 切到「本季度」后活跃层家数 28 → 34，且该视图可见（数据真的换了）",
        "切前 %s / 切后 %s / 视图可见 %s" % (before, q, vis_q))
    pg.click('[data-site="示例站点乙"]')
    q2 = pg.get_attribute('[data-vs="本季度|示例站点乙"] .tcard[data-tier="活跃"]', "data-count")
    q2b = pg.get_attribute('[data-vs="本季度|示例站点乙"] .tcard[data-tier="流失风险"]', "data-count")
    banner = pg.is_visible('[data-vs="本季度|示例站点乙"] [data-small="1"]')
    rec(q2 == "13" and q2b == "3" and banner,
        "[范围] E05b 再切到「示例站点乙」→ 活跃 13、流失风险 3（<10）并出现样本不足提示",
        "活跃 %s / 流失风险 %s / 样本不足提示 %s" % (q2, q2b, banner))
    # 反向对照：切回本月全部站点，必须回到 28（不是一次性把三组数据堆在页面上）
    pg.click('[data-time="本月"]')
    pg.click('[data-site="全部站点"]')
    back = pg.get_attribute('[data-vs="%s"] .tcard[data-tier="活跃"]' % default, "data-count")
    rec(back == "28", "[范围] E05c 切回「本月 / 全部站点」→ 活跃层回到 28（切换是双向的）",
        "切回后 %s" % back)

    # ---------- E06 四帧状态画板 ----------
    want = {"small": "样本不足", "nomodule": "本模块暂无数据",
            "error": "加载失败", "loading": "加载中"}
    for k, txt in want.items():
        pg.goto(url(state=k))
        visbox = pg.is_visible("#statebox")
        visone = pg.is_visible('[data-state="%s"]' % k)
        body = pg.content()
        rec(visbox and visone and txt in body,
            "[AC4] E06 ?state=%s 打开对应状态画板（%s）" % (k, txt),
            "statebox 可见=%s / 该帧可见=%s" % (visbox, visone))
    pg.goto(url())
    rec(not pg.is_visible("#statebox"),
        "[AC4] E06b 反向对照：不带 ?state= 时状态画板不出现（防整页被状态框盖住）",
        "可见=%s" % pg.is_visible("#statebox"))

    br.close()
    pw.stop()
    print("\nSUMMARY %d/%d PASS" % (PASS, PASS + FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
