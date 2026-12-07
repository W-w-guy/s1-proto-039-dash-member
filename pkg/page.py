# -*- coding: utf-8 -*-
"""页面渲染：单文件可点击原型（内容服务端渲染，JS 只做显隐与切换）。

本版针对客户退回意见重写，三条意见逐一对应：
  ① [blocker] 点击分层无反应 —— 原来交付的 docs/index.html 是「主画板」帧，
     抽屉块（drawer）压根没渲染进去，openDrill() 要操作的 [data-drawer] 不存在。
     现在 index.html 自带四层抽屉，每层清单都服务端渲染进 DOM（预检不跑 JS 也能读到），
     每行带「打开会员 360」链接指向同目录 f_placeholder.html（该文件随包交付）。
  ② [blocker] 三种状态没有可打开的画板 —— 原来 .state/.modempty 等类只写在 <style> 里、
     正文一处没用。现在 index.html 内联四个状态画板，可用 ?state=small|nomodule|error|loading
     切换；同时各出一帧独立文件 state_small.html 等，与截图一一对应。
  ③ [major] 切换时间/站点数据不变 —— 现在 9 组（时间 × 站点）数据全部渲染进 DOM，
     切换只做显隐，所以「切换后数据同步重算」在静态单文件里也成立；
     每组的五条自洽由 engine.selfcheck_views() 在每次生成时校验。
"""
import engine as E
from kitlib import html as H

TIERS = [t[0] for t in E.TIERS]
STATES = [("small", "样本不足"), ("nomodule", "某模块无数据"),
          ("error", "报错"), ("loading", "加载中")]

CSS = """
*{box-sizing:border-box}body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
background:#f5f6f8;color:#1f2329}
.top{background:#fff;border-bottom:1px solid #e5e6eb;padding:12px 20px;display:flex;
gap:16px;align-items:center;flex-wrap:wrap;position:sticky;top:0;z-index:20}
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
body.drawer-open .view .wrap{padding-right:620px}
.drawer{position:fixed;right:0;top:0;bottom:0;width:600px;background:#fff;
box-shadow:-4px 0 16px rgba(0,0,0,.12);padding:16px 18px;overflow:auto;z-index:30}
.drawer h3{margin:0 0 4px;font-size:16px}
.drawer .close{float:right;color:#8a8f99;cursor:pointer}
.link{color:#0052d9;text-decoration:none;cursor:pointer}
.view[hidden]{display:none}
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


def _topbar(rng=None, site=None):
    rng = rng or E.RANGES[0]
    site = site or E.SITES[0]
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
    L.append('<span class="hint">自定义区间：%s 至 %s</span>' % E.CUSTOM_RANGE)
    L.append('<span class="hint">当前视图随切换实时变化；每个视图的数据都直接写在 HTML 里。</span>')
    L.append("</div>")
    return "\n".join(L)


def _tiers(rng=None, site=None):
    rows = E.view_tiers(rng, site)
    tot = sum(t[1] for t in rows) or 1
    L = ['<div class="panel wide" data-tiers="1"><h3>会员活跃分层</h3>',
         '<div class="tiers">']
    for i, (nm, cur, prev, diff, rule) in enumerate(rows):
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
    small = min(t[1] for t in rows) < E.SMALL_SAMPLE
    if small:
        L.append('<div class="banner" data-small="1" style="margin-top:12px">样本不足 %d 家，'
                 '环比仅供参考（阈值：任一分层少于 %d 家即提示）。</div>'
                 % (E.SMALL_SAMPLE, E.SMALL_SAMPLE))
    L.append('<div class="hint">点击任一分层打开该层企业清单；分层阈值按近 30 天互动次数、'
             '活动参与场次与小程序登录次数三项综合判定（阈值均为虚构值）。合计 %d 家。</div>'
             % tot)
    L.append("</div>")
    return "\n".join(L)


def _funnel(rng=None, site=None):
    rows = E.view_funnel(rng, site)
    top = rows[0][1] or 1
    L = ['<div class="panel" data-funnel="1" data-nodes="%d"><h3>资源对接漏斗</h3>' % len(rows)]
    for i, (nm, n, cv, dw) in enumerate(rows):
        L.append('<div class="fstage" data-node="%s" data-count="%d" data-conv="%d" data-days="%s">'
                 '<span class="nm">%s</span><span class="cnt">%d</span>'
                 '<span class="cv">%s</span><span class="dw">平均撮合 %s 天</span>'
                 '<span class="bar" style="width:%d%%"></span>%s</div>'
                 % (H.esc(nm), n, E.conv_dp1(n, rows[i - 1][1] if i else n), dw,
                    H.esc(nm), n, H.esc(cv), H.esc(dw),
                    max(2, n * 100 // top), _q(E.FUNNEL[i][3])))
    L.append('<div class="hint">发起 → 员工审核通过 → 对方确认 → 撮合成功；转化率 = 本节点 ÷ '
             '上一节点，保留 1 位小数；首节点以自身为分母，恒 100.0%。</div></div>')
    return "\n".join(L)


def _demand(rng=None, site=None):
    rows = E.view_demand(rng, site)
    tot = sum(n for _, n in rows) or 1
    L = ['<div class="panel" data-demand="1"><h3>对接需求类型分布</h3><div class="bars">']
    for nm, n in rows:
        L.append('<div class="brow" data-type="%s" data-count="%d">'
                 '<span class="bn">%s</span><span class="bb" style="width:%dpx"></span>'
                 '<span class="bv">%d（%s）</span></div>'
                 % (H.esc(nm), n, H.esc(nm), max(4, n * 5), n, E.fmt_dp1(E.pct_dp1(n, tot))))
    L.append('</div><div class="hint">合计 %d 条，等于漏斗首节点「发起」数量。</div></div>' % tot)
    return "\n".join(L)


def _activity(rng=None, site=None):
    L = ['<div class="panel wide" data-activity="1"><h3>活动成效</h3>']
    s, reg, chk, rate = E.view_act_totals(rng, site)
    L.append('<div class="hint" data-acttotal="1" style="margin-bottom:8px">合计 %d 场 · '
             '报名 %d 人次 · 签到 %d 人次 · 签到率 %s</div>' % (s, reg, chk, rate))
    L.append('<table><thead><tr><th>活动类型</th><th class="num">场次</th>'
             '<th class="num">报名人次</th><th class="num">签到人次</th>'
             '<th class="num">签到率</th><th class="num">会员参与覆盖率</th></tr></thead><tbody>')
    for nm, sc, rg, ck, r, cov in E.view_acts(rng, site):
        L.append('<tr data-act="%s" data-sessions="%d" data-reg="%d" data-checkin="%d" '
                 'data-rate="%s" data-coverage="%s"><td>%s</td><td class="num">%d</td>'
                 '<td class="num">%d</td><td class="num">%d</td><td class="num">%s</td>'
                 '<td class="num">%s</td></tr>'
                 % (H.esc(nm), sc, rg, ck, r, cov, H.esc(nm), sc, rg, ck, H.esc(r), H.esc(cov)))
    L.append('</tbody></table><div class="hint">签到率 = 签到人次 ÷ 报名人次；'
             '覆盖率 = 参与该类型活动的会员企业数 ÷ 会员总数。</div></div>')
    return "\n".join(L)


def _staff(rng=None, site=None):
    rows = E.view_staff(rng, site)
    # ★ 面板标记不能叫 data-staff：行上也是 data-staff="姓名"，两个同名属性会
    #   让「数员工行数」的断言多算一个（曾数出 7 人而实际 6 人）。
    L = ['<div class="panel wide" data-block="staff"><h3>员工服务排行</h3>']
    L.append('<table><thead><tr><th>排名</th><th>负责员工</th><th class="num">负责会员数</th>'
             '<th class="num">本月互动次数</th><th class="num">撮合成功数</th></tr></thead><tbody>')
    for i, r in enumerate(rows):
        L.append('<tr data-staff="%s" data-members="%d" data-talk="%d" data-matched="%d">'
                 '<td>%d</td><td>%s</td><td class="num">%d</td><td class="num">%d</td>'
                 '<td class="num">%d</td></tr>'
                 % (H.esc(r["name"]), r["members"], r["talk"], r["matched"], i + 1,
                    H.esc(r["name"]), r["members"], r["talk"], r["matched"]))
    L.append('</tbody></table><div class="hint">按撮合成功数降序；负责会员数合计 %d 家，'
             '撮合成功数合计 %d 次（等于漏斗末节点）。</div></div>'
             % (sum(r["members"] for r in rows), sum(r["matched"] for r in rows)))
    return "\n".join(L)


def _mini(rng=None, site=None, empty=False):
    L = ['<div class="panel" data-mini="%d"><h3>小程序使用</h3>' % (0 if empty else 1)]
    if empty:
        L.append('<div class="modempty" data-modempty="1">本模块暂无数据<br>'
                 '<span class="hint">小程序埋点数据尚未回传（虚构）；其余模块不受影响。</span></div>')
        L.append("</div>")
        return "\n".join(L)
    L.append('<table><thead><tr><th>指标</th><th class="num">数值</th><th>口径</th></tr></thead><tbody>')
    for i, (nm, val, note) in enumerate(E.view_mini(rng, site)):
        L.append('<tr data-minirow="%d" data-metric="%s" data-value="%s">'
                 '<td>%s</td><td class="num">%s</td><td class="hint">%s</td></tr>'
                 % (i, H.esc(nm), H.esc(val), H.esc(nm), H.esc(val), H.esc(note)))
    L.append("</tbody></table></div>")
    return "\n".join(L)


def _drawer(rng, site):
    """某一视图的四层企业清单，全部服务端渲染；默认全部隐藏，点卡片才显隐。"""
    vo = E.view_no(rng, site)
    counts = {t[0]: t[1] for t in E.view_tiers(rng, site)}
    L = []
    for ti, tier in enumerate(TIERS):
        rows = E.drill_for(rng, site, tier)
        L.append('<div class="drawer" id="drill-%d-%d" data-drawer="1" data-vs="%s|%s" '
                 'data-tier="%s" data-count="%d" data-shown="%d" hidden>'
                 % (vo, ti, H.esc(rng), H.esc(site), H.esc(tier), counts.get(tier, 0), len(rows)))
        L.append('<span class="close" onclick="closeDrill()">✕</span>')
        L.append('<h3>%s 层企业清单</h3>' % H.esc(tier))
        L.append('<div class="hint">本层共 %d 家（虚构）；按最近互动时间倒序示例展示前 %d 家。'
                 '点击「打开会员 360」跳转占位页。</div>' % (counts.get(tier, 0), len(rows)))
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
        L.append('</div>')
    return "\n".join(L)


def _view_section(rng, site, default=False, empty_mini=False, open_tier=None):
    L = ['<section class="view" data-vs="%s|%s"%s>' % (H.esc(rng), H.esc(site),
                                                       "" if default else " hidden")]
    L.append('<div class="wrap"><div class="grid">')
    L.append(_tiers(rng, site))
    L.append(_funnel(rng, site))
    L.append(_demand(rng, site))
    L.append(_mini(rng, site, empty=empty_mini))
    L.append(_activity(rng, site))
    L.append(_staff(rng, site))
    L.append('</div></div>')
    L.append(_drawer(rng, site))
    L.append('</section>')
    return "\n".join(L)


def _statebox(name):
    if name == "small":
        t = "样本不足 %d 家，环比仅供参考" % E.SMALL_SAMPLE
        d = ("当前筛选条件下任一分层少于 %d 家（示例站点乙的「流失风险」为 %d 家），"
             "环比与覆盖率波动较大。" % (E.SMALL_SAMPLE, E.view_tiers(site="示例站点乙")[3][1]))
        ic = "⚠️"
    elif name == "nomodule":
        t = "本模块暂无数据（小程序使用）"
        d = "小程序埋点数据尚未回传（虚构）；分层、漏斗、活动、员工四个模块照常渲染。"
        ic = "🗂"
    elif name == "error":
        t = "加载失败"
        d = "驾驶舱数据加载失败：接口返回 500（虚构）。请稍后重试或联系管理员。"
        ic = "⛔"
    else:
        t = "加载中"
        d = "正在计算分层、漏斗与活动成效…"
        ic = "⏳"
    L = ['<div class="panel" data-state="%s">' % H.esc(name)]
    L.append('<div class="state"><div class="big">%s</div><div class="t">%s</div>'
             '<div class="hint">%s</div>' % (ic, H.esc(t), H.esc(d)))
    if name == "error":
        L.append('<div style="margin-top:14px"><span class="seg">'
                 '<span class="on" data-retry="1">重试</span></span></div>')
    if name == "small":
        L.append('<div style="margin-top:14px" class="hint">阈值：任一分层少于 %d 家即提示。'
                 '</div>' % E.SMALL_SAMPLE)
    # ★ 两个 </div>：一个关 .state，一个关 .panel。少写一个会让后三个状态画板
    #   嵌进第一个里面，表现为「只有 small 能显示、其余三帧高度为 0」——
    #   这是 e2e_click 报 E06 三条 FAIL 的真实原因（结构断言当时看不出来）。
    L.append('</div></div>')
    return "\n".join(L)


def _script():
    return """
var CUR = {r: "%s", s: "%s"};
function keyOf(r, s){ return r + "|" + s; }
function applyView(){
  var k = keyOf(CUR.r, CUR.s);
  var vs = document.querySelectorAll('.view');
  for (var i = 0; i < vs.length; i++){ vs[i].hidden = (vs[i].getAttribute('data-vs') !== k); }
  var box = document.getElementById('statebox');
  if (box) { box.hidden = (location.search.indexOf('state=') < 0); }
}
function openDrill(t){
  var k = keyOf(CUR.r, CUR.s);
  var all = document.querySelectorAll('[data-drawer="1"]');
  for (var i = 0; i < all.length; i++){
    all[i].hidden = !(all[i].getAttribute('data-vs') === k
                      && all[i].getAttribute('data-tier') === t);
  }
  if (anyDrillOpen()) { document.body.classList.add('drawer-open'); }
}
function closeDrill(){
  var all = document.querySelectorAll('[data-drawer="1"]');
  for (var i = 0; i < all.length; i++){ all[i].hidden = true; }
  document.body.classList.remove('drawer-open');
}
function anyDrillOpen(){
  var all = document.querySelectorAll('[data-drawer="1"]');
  for (var i = 0; i < all.length; i++){ if (!all[i].hidden) { return true; } }
  return false;
}
function showState(v){
  var box = document.getElementById('statebox');
  if (!box) { return; }
  box.hidden = false;
  var ws = box.querySelectorAll('[data-statewrap]');
  for (var w = 0; w < ws.length; w++){
    ws[w].hidden = (ws[w].getAttribute('data-statewrap') !== v);
  }
  var cs = box.querySelectorAll('[data-state]');
  for (var j = 0; j < cs.length; j++){
    cs[j].hidden = (cs[j].getAttribute('data-state') !== v);
  }
}
function markSeg(el){
  var p = el.parentElement;
  var kids = p.querySelectorAll('span');
  for (var i = 0; i < kids.length; i++){ kids[i].classList.remove('on'); }
  el.classList.add('on');
}
document.addEventListener('click', function(e){
  if (!e.target.closest('[data-drawer]') && !e.target.closest('.tcard')
      && !e.target.closest('[data-time]') && !e.target.closest('[data-site]')){
    if (anyDrillOpen()) { closeDrill(); }
  }
  var t = e.target.closest('[data-time],[data-site]');
  if (!t || !t.parentElement || !t.parentElement.dataset.seg) { return; }
  markSeg(t);
  if (t.hasAttribute('data-time')) { CUR.r = t.getAttribute('data-time'); }
  if (t.hasAttribute('data-site')) { CUR.s = t.getAttribute('data-site'); }
  closeDrill();
  applyView();
});
(function init(){
  // ★ 帧自带的初始视图：main/quarter/custom/siteb/drill 这几帧靠它决定首屏显示哪一组。
  //   少了这一步，init 会一律按「本月|全部站点」处理，5 张截图拍出来就是同一画面
  //   （实测 01~04 与 08 的 PNG 字节完全相同，正是这个缺陷）。
  var D = window.__DATA__ || {};
  if (D.r) { CUR.r = D.r; }
  if (D.s) { CUR.s = D.s; }
  if (D.state) { showState(D.state); }
  if (D.open) { openDrill(D.open); }
  var q = location.search.replace(/^\\?/, '');
  var parts = q ? q.split('&') : [];
  for (var i = 0; i < parts.length; i++){
    var kv = parts[i].split('=');
    var k = decodeURIComponent(kv[0] || ''), v = decodeURIComponent(kv[1] || '');
    if (k === 'view' && v.indexOf('|') > 0) { var ab = v.split('|'); CUR.r = ab[0]; CUR.s = ab[1]; }
    if (k === 'open') { openDrill(v); }
    if (k === 'state') { showState(v); }
  }
  applyView();
  var ts = document.querySelectorAll('[data-time]'), ss = document.querySelectorAll('[data-site]');
  for (var a = 0; a < ts.length; a++){ ts[a].classList.toggle('on', ts[a].getAttribute('data-time') === CUR.r); }
  for (var b = 0; b < ss.length; b++){ ss[b].classList.toggle('on', ss[b].getAttribute('data-site') === CUR.s); }
  if (typeof window.__initOpen === 'string') { openDrill(window.__initOpen); }
})();
""" % (E.RANGES[0], E.SITES[0])


def _footer():
    return ('<div class="wrap"><div class="hint">可选视图：'
            + "、".join("?view=%s|%s" % (r, s) for r, s in E.VIEW_KEYS)
            + '；状态画板：?state=small｜nomodule｜error｜loading；'
              '直接打开某层清单：?open=活跃（本页同时提供独立文件 f_placeholder.html 与 '
              'state_*.html，双击即可打开）。</div></div>')


def _app(default_rng=None, default_site=None, open_tier=None, state=None,
         empty_mini=False):
    rng = default_rng or E.RANGES[0]
    site = default_site or E.SITES[0]
    L = [_topbar(rng, site)]
    for r, s in E.VIEW_KEYS:
        L.append(_view_section(r, s, default=(r == rng and s == site),
                               open_tier=open_tier, empty_mini=empty_mini))
    L.append('<section id="statebox"%s>' % ("" if state else " hidden"))
    L.append('<div class="wrap">')
    for nm, _label in STATES:
        L.append('<div data-statewrap="%s"%s>' % (nm, "" if nm == state else " hidden"))
        L.append(_statebox(nm))
        L.append('</div>')
    L.append('</div></section>')
    L.append(_footer())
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
        '<div class="hint" style="margin-top:12px">对接点：/members/:id（见 README）。'
        '本文件是独立可打开的单文件，断网双击即可。</div>',
        '</div><div class="panel"><h3>返回</h3>'
        '<a class="link" href="index.html" data-jump="back_dash">← 返回会员与对接分页</a>'
        '</div></div>'])


def _state_page(name):
    return "\n".join(['<div class="top"><h1>管理驾驶舱 · 状态画板</h1>'
                      '<span class="tag">DASH-MEMBER · %s</span></div>' % H.esc(name),
                      '<div class="wrap">', _statebox(name),
                      '<div class="panel"><a class="link" href="index.html">← 返回主画板</a>'
                      '　<a class="link" href="index.html?state=%s">在主画板里以 ?state=%s 打开</a>'
                      '</div></div>' % (H.esc(name), H.esc(name))])


def build(name):
    """name: main / quarter / custom / sitea / siteb / drill / placeholder / 状态名。

    ★ meta 必须随页面写进 window.__DATA__：否则 init 一律按「本月|全部站点」渲染，
      quarter / custom / siteb / drill 四帧拍出来与 main 一模一样（实测 PNG 字节相同）。
    """
    import json as _json
    T = "管理驾驶舱 · 会员与对接（虚构数据）"

    def _p(body, meta=None, script=None):
        return H.page(T, CSS, body, _json.dumps(meta or {}, ensure_ascii=False),
                      _script() if script is None else script)

    M0 = {"r": E.RANGES[0], "s": E.SITES[0]}
    if name == "main":
        return _p(_app(), M0)
    if name == "quarter":
        return _p(_app(default_rng="本季度"), {"r": "本季度", "s": E.SITES[0]})
    if name == "custom":
        return _p(_app(default_rng="自定义"), {"r": "自定义", "s": E.SITES[0]})
    if name == "siteb":
        return _p(_app(default_site="示例站点乙"), {"r": E.RANGES[0], "s": "示例站点乙"})
    if name == "sitea":
        return _p(_app(default_site="示例站点甲"), {"r": E.RANGES[0], "s": "示例站点甲"})
    if name == "drill":
        return _p(_app(open_tier="一般"), dict(M0, open="一般"))
    if name == "placeholder":
        return _p(_placeholder(), {}, "")
    if name == "small":
        # 样本不足：用真实的小样本站点（示例站点乙，流失风险 4 家 < 阈值 10）整页渲染，
        # 这样「样本不足提示」与「其余模块照常出数」两件事在同一帧里都可核。
        return _p(_app(default_site="示例站点乙"), {"r": E.RANGES[0], "s": "示例站点乙"})
    if name == "nomodule":
        # 某模块无数据：其余五个模块照常渲染，只有「小程序使用」显示空态。
        return _p(_app(empty_mini=True), M0)
    if name in [s[0] for s in STATES]:
        return _p(_app(), {"state": name})
    raise SystemExit("[FAIL] 未知帧名：%r" % (name,))
