# -*- coding: utf-8 -*-
"""页面渲染：内容一律由 Python 服务端渲染进 HTML（不靠 JS 填充）。

硬约束：JS 只做交互（切页签、开关下钻），分层家数、环比、漏斗数量与转化率、
活动签到率、员工排行、小程序指标必须在不执行 JS 时就能 grep 到——否则断网双击
打开是空白，截图截到的也只是 JS 偶然跑通的结果。
"""
import engine as E
from kitlib import html as H

CSS = """
*{box-sizing:border-box}body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
background:#f5f6f8;color:#1f2329}
.top{background:#fff;border-bottom:1px solid #e5e6eb;padding:12px 20px;display:flex;
gap:16px;align-items:center;flex-wrap:wrap}
.top h1{margin:0;font-size:17px}.tag{color:#8a8f99;font-size:12px}
.seg{display:inline-flex;border:1px solid #d9dbe0;border-radius:4px;overflow:hidden}
.seg span{padding:6px 14px;font-size:13px;border-right:1px solid #d9dbe0;background:#fff;cursor:pointer}
.seg span:last-child{border-right:0}
.seg span.on{background:#0052d9;color:#fff;font-weight:600}
.wrap{padding:16px 20px;max-width:1240px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.panel{background:#fff;border:1px solid #e5e6eb;border-radius:6px;padding:14px 16px}
.panel.wide{grid-column:1 / -1}
.panel h3{margin:0 0 12px;font-size:15px}
.hint{color:#8a8f99;font-size:12px}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{border:1px solid #e5e6eb;padding:7px 9px;text-align:left;vertical-align:middle}
th{background:#f7f8fa;font-weight:600;white-space:nowrap}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
tr.hi td{background:#e8f3ff}
.tcard{border:1px solid #e5e6eb;border-radius:6px;padding:12px 14px;cursor:pointer;background:#fafbfc}
.tcard:hover{border-color:#0052d9;background:#f2f7ff}
.tcard .nm{font-weight:700;font-size:15px;margin-bottom:4px}
.tcard .n{font-size:26px;font-weight:700;color:#0052d9;font-variant-numeric:tabular-nums}
.tcard .n small{font-size:12px;color:#8a8f99;font-weight:400;margin-left:4px}
.tcard .mom{font-size:12px;margin-top:4px}
.up{color:#0e7a4f}.down{color:#d54941}.flat{color:#8a8f99}
.tcard .rl{font-size:11px;color:#8a8f99;margin-top:6px;line-height:1.5}
.tiers{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.fstage{display:flex;align-items:center;gap:12px;margin-bottom:6px;background:#e8f3ff;
border:1px solid #b8d4ff;border-radius:4px;padding:8px 12px;min-height:42px}
.fstage .nm{width:110px;font-weight:600;flex:none}
.fstage .cnt{width:70px;text-align:right;font-size:16px;font-weight:700;color:#0052d9;flex:none}
.fstage .cv{width:86px;text-align:right;flex:none}
.fstage .dw{width:132px;text-align:right;color:#646a73;flex:none;font-size:12px}
.fstage .bar{flex:1;height:10px;background:#0052d9;border-radius:5px;opacity:.5;min-width:2px}
.fstage .q{width:18px;height:18px;border-radius:50%;background:#fff;border:1px solid #b8d4ff;
color:#0052d9;font-size:12px;line-height:16px;text-align:center;flex:none;cursor:help}
.bars{display:flex;flex-direction:column;gap:8px}
.brow{display:flex;align-items:center;gap:10px;font-size:13px}
.brow .bn{width:60px;color:#646a73;flex:none}
.brow .bb{height:16px;background:#7b9ff5;border-radius:3px}
.brow .bv{color:#1f2329;font-variant-numeric:tabular-nums}
.drawer[hidden]{display:none}
.drawer{position:fixed;right:0;top:0;bottom:0;width:560px;background:#fff;
box-shadow:-4px 0 16px rgba(0,0,0,.12);padding:16px 18px;overflow:auto}
.drawer h3{margin:0 0 4px;font-size:16px}
.drawer .close{float:right;color:#8a8f99;cursor:pointer}
.link{color:#0052d9;text-decoration:none;cursor:pointer}
.state{background:#fff;border:1px dashed #d9dbe0;border-radius:6px;padding:40px 20px;text-align:center}
.state .big{font-size:30px;margin-bottom:8px}
.state .t{font-size:16px;font-weight:600;margin-bottom:6px}
.modempty{padding:34px 16px;text-align:center;border:1px dashed #d9dbe0;border-radius:6px;color:#646a73}
.ph{padding:40px;text-align:center;border:2px dashed #d9dbe0;border-radius:8px;color:#646a73}
.banner{background:#fff1e9;border:1px solid #ed7b2f;color:#b2551f;border-radius:4px;
padding:8px 12px;margin-bottom:12px;font-size:13px}
"""


def _q(text):
    return '<span class="q" title="%s">?</span>' % H.esc(text)


def _topbar(rng="本月", site="全部站点"):
    L = ['<div class="top"><h1>管理驾驶舱 · 会员与对接</h1>'
         '<span class="tag">DASH-MEMBER · /dashboard/member</span>']
    L.append('<span class="seg" data-seg="time">')
    for r in E.RANGES:
        L.append('<span data-time="%s"%s>%s</span>'
                 % (H.esc(r), ' class="on"' if r == rng else "", H.esc(r)))
    L.append("</span>")
    L.append('<span class="seg" data-seg="site">')
    for s in E.SITES:
        L.append('<span data-site="%s"%s>%s</span>'
                 % (H.esc(s), ' class="on"' if s == site else "", H.esc(s)))
    L.append("</span>")
    if rng == "自定义":
        L.append('<span class="hint">%s 至 %s</span>' % E.CUSTOM_RANGE)
    L.append("</div>")
    return "\n".join(L)


def _tiers(tiers=None):
    tiers = tiers or E.tier_rows()
    tot = sum(t[1] for t in tiers) or 1
    L = ['<div class="panel wide" data-tiers="1"><h3>会员活跃分层</h3>',
         '<div class="tiers">']
    for i, t in enumerate(tiers):
        nm, cur, prev, diff, rule = t
        cls = "up" if diff > 0 else ("down" if diff < 0 else "flat")
        arrow = "▲" if diff > 0 else ("▼" if diff < 0 else "—")
        L.append(
            '<div class="tcard" data-tier="%s" data-count="%d" data-prev="%d" data-diff="%d" '
            'data-idx="%d" onclick="openDrill(\'%s\')">'
            '<div class="nm">%s</div>'
            '<div class="n">%d<small>家 · 占 %.1f%%</small></div>'
            '<div class="mom %s" data-mom="1">环比 %s %+d 家（上月 %d 家）</div>'
            '<div class="rl">判定阈值：%s</div>%s</div>'
            % (H.esc(nm), cur, prev, diff, i, H.esc(nm), H.esc(nm), cur,
               cur * 100.0 / tot, cls, arrow, diff, prev, H.esc(rule), _q(rule)))
    L.append("</div>")
    small = min(t[1] for t in tiers) < E.SMALL_SAMPLE
    if small:
        L.append('<div class="banner" data-small="1" style="margin-top:12px">样本不足 %d 家，'
                 '环比仅供参考（阈值：任一分层少于 %d 家即提示）。</div>'
                 % (E.SMALL_SAMPLE, E.SMALL_SAMPLE))
    L.append('<div class="hint">点击任一分层打开该层企业清单；分层阈值按近 30 天互动次数、'
             '活动参与场次与小程序登录次数三项综合判定（阈值均为虚构值）。合计 %d 家。</div>'
             % tot)
    L.append("</div>")
    return "\n".join(L)


def _funnel(rows=None):
    rows = rows or E.funnel_rows()
    top = rows[0][1] or 1
    L = ['<div class="panel" data-funnel="1" data-nodes="%d"><h3>资源对接漏斗</h3>' % len(rows)]
    for i, (nm, n, cv, dw) in enumerate(rows):
        prev = rows[i - 1][1] if i else n
        L.append('<div class="fstage" data-node="%s" data-count="%d" data-conv="%d" data-days="%s">'
                 '<span class="nm">%s</span><span class="cnt">%d</span>'
                 '<span class="cv">%s</span><span class="dw">平均撮合 %s 天</span>'
                 '<span class="bar" style="width:%d%%"></span>%s</div>'
                 % (H.esc(nm), n, E.conv_dp1(n, prev), dw, H.esc(nm), n, H.esc(cv), H.esc(dw),
                    max(2, n * 100 // top), _q(E.FUNNEL[i][3])))
    L.append('<div class="hint">发起 → 员工审核通过 → 对方确认 → 撮合成功；转化率 = 本节点 ÷ '
             '上一节点，保留 1 位小数；首节点以自身为分母，恒 100.0%。</div></div>')
    return "\n".join(L)


def _demand():
    tot = sum(n for _, n in E.DEMAND_TYPES) or 1
    L = ['<div class="panel" data-demand="1"><h3>对接需求类型分布</h3><div class="bars">']
    for nm, n in E.DEMAND_TYPES:
        L.append('<div class="brow" data-type="%s" data-count="%d">'
                 '<span class="bn">%s</span><span class="bb" style="width:%dpx"></span>'
                 '<span class="bv">%d（%s）</span></div>'
                 % (H.esc(nm), n, H.esc(nm), max(4, n * 5), n, E.fmt_dp1(E.pct_dp1(n, tot))))
    L.append('</div><div class="hint">合计 %d 条，等于漏斗首节点「发起」数量。</div></div>' % tot)
    return "\n".join(L)


def _activity():
    L = ['<div class="panel wide" data-activity="1"><h3>活动成效</h3>']
    s, reg, chk, rate = E.act_totals()
    L.append('<div class="hint" data-acttotal="1" style="margin-bottom:8px">合计 %d 场 · '
             '报名 %d 人次 · 签到 %d 人次 · 签到率 %s</div>' % (s, reg, chk, rate))
    L.append('<table><thead><tr><th>活动类型</th><th class="num">场次</th>'
             '<th class="num">报名人次</th><th class="num">签到人次</th>'
             '<th class="num">签到率</th><th class="num">会员参与覆盖率</th></tr></thead><tbody>')
    for nm, sc, rg, ck, r, cov in E.act_rows():
        L.append('<tr data-act="%s" data-sessions="%d" data-reg="%d" data-checkin="%d" '
                 'data-rate="%s" data-coverage="%s"><td>%s</td><td class="num">%d</td>'
                 '<td class="num">%d</td><td class="num">%d</td><td class="num">%s</td>'
                 '<td class="num">%s</td></tr>'
                 % (H.esc(nm), sc, rg, ck, r, cov, H.esc(nm), sc, rg, ck, H.esc(r), H.esc(cov)))
    L.append('</tbody></table><div class="hint">签到率 = 签到人次 ÷ 报名人次；'
             '覆盖率 = 参与该类型活动的会员企业数 ÷ 会员总数。</div></div>')
    return "\n".join(L)


def _staff():
    L = ['<div class="panel wide" data-staff="1"><h3>员工服务排行</h3>']
    L.append('<table><thead><tr><th>排名</th><th>负责员工</th><th class="num">负责会员数</th>'
             '<th class="num">本月互动次数</th><th class="num">撮合成功数</th></tr></thead><tbody>')
    for i, r in enumerate(E.staff_rows()):
        L.append('<tr data-staff="%s" data-members="%d" data-talk="%d" data-matched="%d">'
                 '<td>%d</td><td>%s</td><td class="num">%d</td><td class="num">%d</td>'
                 '<td class="num">%d</td></tr>'
                 % (H.esc(r["name"]), r["members"], r["talk"], r["matched"], i + 1,
                    H.esc(r["name"]), r["members"], r["talk"], r["matched"]))
    L.append('</tbody></table><div class="hint">按撮合成功数降序；负责会员数合计 %d 家，'
             '撮合成功数合计 %d 次（等于漏斗末节点）。</div></div>'
             % (sum(r["members"] for r in E.staff_rows()),
                sum(r["matched"] for r in E.staff_rows())))
    return "\n".join(L)


def _mini(empty=False):
    L = ['<div class="panel" data-mini="%d"><h3>小程序使用</h3>' % (0 if empty else 1)]
    if empty:
        L.append('<div class="modempty" data-modempty="1">本模块暂无数据<br>'
                 '<span class="hint">小程序埋点数据尚未回传（虚构）；其余模块不受影响。</span></div>')
        L.append("</div>")
        return "\n".join(L)
    L.append('<table><thead><tr><th>指标</th><th class="num">数值</th><th>口径</th></tr></thead><tbody>')
    for i, (nm, val, note) in enumerate(E.mini_rows()):
        L.append('<tr data-minirow="%d" data-metric="%s" data-value="%s">'
                 '<td>%s</td><td class="num">%s</td><td class="hint">%s</td></tr>'
                 % (i, H.esc(nm), H.esc(val), H.esc(nm), H.esc(val), H.esc(note)))
    L.append("</tbody></table></div>")
    return "\n".join(L)


def _script():
    return """
function openDrill(t){var all=document.querySelectorAll('[data-drawer="1"]');
for(var i=0;i<all.length;i++){all[i].hidden=(all[i].getAttribute('data-tier')!==t);}}
function closeDrill(){var all=document.querySelectorAll('[data-drawer="1"]');
for(var i=0;i<all.length;i++){all[i].hidden=true;}}
document.addEventListener('click',function(e){
var t=e.target.closest('[data-time],[data-site]');
if(t&&t.parentElement&&t.parentElement.dataset.seg){
t.parentElement.querySelectorAll('span').forEach(function(x){x.classList.remove('on')});
t.classList.add('on');}});
"""


def _drawer():
    """四层各一套企业清单，全部**服务端渲染**进 DOM，只有首屏那一层默认展开。

    第一版只渲染了活跃层一份，openDrill() 只改标题、行数据不变 —— 点其它层
    看到的还是活跃层的企业。改成四个 [data-drawer] 块后，切换只做显隐，
    数据始终在 HTML 里（预检不跑 JS 也能读到每一层的清单）。
    """
    counts = {t[0]: t[1] for t in E.tier_rows()}
    L = []
    for k, (tier, rows) in enumerate(E.DRILL.items()):
        L.append('<div class="drawer" id="drill-%d" data-drawer="1" data-tier="%s" '
                 'data-count="%d" data-shown="%d"%s>'
                 % (k, H.esc(tier), counts.get(tier, 0), len(rows),
                    "" if tier == E.DRILL_TIER else " hidden"))
        L.append('<span class="close" onclick="closeDrill()">✕</span>')
        L.append('<h3>%s 层企业清单</h3>' % H.esc(tier))
        L.append('<div class="hint" id="drillTier-%d">本层共 %d 家（虚构）；此处按最近互动时间'
                 '倒序示例展示前 %d 家。点击企业可跳转会员 360 占位页。</div>'
                 % (k, counts.get(tier, 0), len(rows)))
        L.append('<table><thead><tr><th>会员编号</th><th>企业名称</th><th>等级</th>'
                 '<th>负责员工</th><th>最近互动时间</th><th>会员 360</th></tr></thead><tbody>')
        for mid, ent, lvl, owner, last in rows:
            L.append('<tr data-member="%s" data-level="%s" data-tier="%s"><td>%s</td>'
                     '<td>%s</td><td>%s</td><td>%s</td><td>%s</td>'
                     '<td><a class="link" href="f_placeholder.html" data-jump="member360">'
                     '打开会员 360</a></td></tr>'
                     % (H.esc(mid), H.esc(lvl), H.esc(tier), H.esc(mid), H.esc(ent),
                        H.esc(lvl), H.esc(owner), H.esc(last)))
        L.append('</tbody></table>')
        L.append('<div class="hint" style="margin-top:10px">清单按最近互动时间倒序，最多 20 条。</div>')
        L.append('</div>')
    return "\n".join(L)


def _placeholder():
    return "\n".join([
        '<div class="top"><h1>会员 360（占位页）</h1>'
        '<span class="tag">MEM-360 · /members/{id}</span></div>',
        '<div class="wrap"><div class="panel" data-placeholder="member360">',
        '<h3>该页由会员 360 系列工单实现，本原型仅提供跳转落点</h3>',
        '<div class="ph">会员 360 占位页<br><span class="hint">'
        '真实页面含企业档案、联系人、互动时间线、活动参与、对接记录与服务工单；'
        '本单（S1-PROTO-039）只负责从活跃分层下钻跳到这里。</span></div>',
        '<div class="hint" style="margin-top:12px">对接点：/members/:id（见 README）。</div>',
        '</div><div class="panel"><h3>返回</h3>'
        '<a class="link" href="f_drill.html" data-jump="back_dash">← 返回会员与对接分页</a>'
        '</div></div>'])


def _state(name):
    if name == "small":
        t = "样本不足 %d 家，环比仅供参考" % E.SMALL_SAMPLE
        d = "当前筛选条件下任一分层少于 %d 家，环比与覆盖率波动较大。" % E.SMALL_SAMPLE
        ic, attr = "⚠️", 'data-state="small"'
    elif name == "error":
        t, d = "加载失败", "驾驶舱数据加载失败：接口返回 500（虚构）。请稍后重试或联系管理员。"
        ic, attr = "⛔", 'data-state="error"'
    else:
        t, d = "加载中", "正在计算分层、漏斗与活动成效…"
        ic, attr = "⏳", 'data-state="loading"'
    L = [_topbar(), '<div class="wrap"><div class="panel" %s>' % attr]
    L.append('<div class="state"><div class="big">%s</div><div class="t">%s</div>'
             '<div class="hint">%s</div>' % (ic, H.esc(t), H.esc(d)))
    if name == "error":
        L.append('<div style="margin-top:14px"><span class="seg">'
                 '<span class="on" data-retry="1">重试</span></span></div>')
    if name == "small":
        L.append('<div style="margin-top:14px" class="hint">阈值：任一分层少于 %d 家即提示。'
                 '</div>' % E.SMALL_SAMPLE)
    L.append('</div><div class="hint">本帧为状态画板，用于交付前的状态核对。</div></div>')
    return "\n".join(L)


def _body(rng="本月", site="全部站点", empty_mini=False, drawer=False):
    L = [_topbar(rng, site), '<div class="wrap"><div class="grid">']
    tiers = funnel = None
    if site == "示例站点乙":
        tiers = [(n, c, p, c - p, rule) for (n, c, p), (_n, _c, _p, rule)
                 in zip(E.SITE_B["tiers"], E.TIERS)]
        funnel = [(n, c, E.fmt_dp1(E.conv_dp1(c, E.SITE_B["funnel"][i - 1][1] if i else c)),
                   E.fmt_x10(d)) for i, (n, c, d) in enumerate(E.SITE_B["funnel"])]
    elif rng == "本季度":
        tiers = [(n, c, p, c - p, rule) for (n, c, p), (_n, _c, _p, rule)
                 in zip(E.QUARTER["tiers"], E.TIERS)]
        funnel = [(n, c, E.fmt_dp1(E.conv_dp1(c, E.QUARTER["funnel"][i - 1][1] if i else c)),
                   E.fmt_x10(d)) for i, (n, c, d) in enumerate(E.QUARTER["funnel"])]
    L.append(_tiers(tiers))
    L.append(_funnel(funnel))
    L.append(_demand())
    L.append(_mini(empty=empty_mini))
    L.append(_activity())
    L.append(_staff())
    L.append("</div></div>")
    if drawer:
        L.append(_drawer())
    return "\n".join(L)


def build(name):
    T = "管理驾驶舱 · 会员与对接（虚构数据）"
    if name == "main":
        return H.page(T, CSS, _body(), "{}", _script())
    if name == "quarter":
        return H.page(T, CSS, _body(rng="本季度"), "{}", _script())
    if name == "custom":
        return H.page(T, CSS, _body(rng="自定义"), "{}", _script())
    if name == "siteb":
        return H.page(T, CSS, _body(site="示例站点乙"), "{}", _script())
    if name == "nomodule":
        return H.page(T, CSS, _body(empty_mini=True), "{}", _script())
    if name == "drill":
        return H.page(T, CSS, _body(drawer=True), "{}", _script())
    if name == "placeholder":
        return H.page(T, CSS, _placeholder(), "{}", _script())
    return H.page(T, CSS, _state(name), "{}", _script())
