# 管理驾驶舱「会员与对接」分页原型：活跃分层、活动成效与对接漏斗（全部虚构）

本包为「管理驾驶舱 · 会员与对接分页」交付物：单文件可点击原型（docs/index.html，零外链、断网可开、内容服务端渲染）+ 独立可打开的会员 360 占位页 + 四帧独立状态画板 + 10 帧真实浏览器截图 + 交互说明 + 验收判据表。9 组（时间 × 站点）数据全部写在 HTML 里，切换时间/站点即换数据；点任一分层打开该层企业清单（四层各一份、编号与企业名两两不相交）；点清单里的「打开会员 360」跳占位页；?state= 可切到样本不足 / 某模块无数据 / 报错 / 加载中四帧。占位符与占比用整数 half-up 到 0.1%（不碰 float）。全部数据为**虚构**。

## 一条命令复跑

```
python tools/gen.py             # 重新生成 docs/ 下全部交付物
python tools/verify.py          # 逐条断言 AC（52 条），任何一条失败即非零退出
python -m pytest tests -q       # 用例逐条比对 CSV 期望值
python tools/mutate.py          # 变异测试：改坏引擎 15 处，每处都必须让 verify 变红
python tools/build_docs.py      # 由实跑结果重生成 README / DATA_PROVENANCE / ACCEPTANCE
python tools/make_zip.py        # 打包 + SHA256SUMS
```

## 环境依赖

- Python 3.11+（仅标准库；无第三方依赖）
- 重新生成截图需要本机有 Chromium/Edge（Windows 自带 Edge 即可）；无浏览器时截图步骤明确报 UNAVAILABLE，不会用绘图冒充

## 目录

| 路径 | 内容 |
| --- | --- |
| `pkg/engine.py` | 业务规则引擎 + 示例定义 + 情形编号 |
| `pkg/render.py` | 逐例 Markdown 渲染 |
| `docs/index.html` | 单文件可点击原型：9 组（时间 × 站点）视图 + 四层下钻抽屉 + 四个状态画板（?state= 切换） |
| `docs/f_placeholder.html` | 会员 360 占位页（下钻清单里「打开会员 360」的落点，双击可开） |
| `docs/state_small.html` | 状态画板 · 样本不足（用真实小样本站点渲染） |
| `docs/state_nomodule.html` | 状态画板 · 某模块无数据（其余五模块照常渲染） |
| `docs/state_error.html` | 状态画板 · 报错 |
| `docs/state_loading.html` | 状态画板 · 加载中 |
| `docs/shots/` | 10 帧真实浏览器截图（与上述画板一一对应） |
| `docs/INTERACTION.md` | 6 个交互点 + 9 组视图数据表 + 分层阈值与漏斗口径 |
| `docs/VERIFICATION_MATRIX.md` | 验收判据表 + 13 处注入清单 + 15 处变异清单 + 真点击复核命令 |
| `docs/metrics_expected.csv` | 21 项指标期望值 |
| `docs/metrics.md` | 逐模块说明 + 三条自洽恒等式 |
| `docs/coverage.csv` | 5 类指标模块覆盖对照 |
| `tools/e2e_click.py` | 真点击复核（Playwright 真浏览器，17 条） |
| `tools/inject.py` | 缺陷注入器（13 处） |
| `tests/` | pytest 用例 |
| `tools/verify.py` | AC 断言器（52 条，非零退出可接 CI） |
| `tools/mutate.py` | 变异测试（15 处） |
| `tools/pii_scan.py` | PII 扫描（手机 / 邮箱 / 身份证 / 银行卡） |
| `report/` | 本次双平台实跑日志（仓库内提供，不随 zip 分发、不参与校验和） |

## 口径说明

- 活跃分层 4 层：活跃 / 一般 / 沉睡 / 流失风险，按近 30 天互动次数、活动参与场次、小程序登录次数三项综合判定
- 四层为互斥全集：家数合计 100 家，环比之和为 0
- 层间转化率 = 本节点数量 ÷ 上一节点数量，保留 1 位小数（整数 half-up，不用 float、不用 round()）
- 首节点「发起」以自身为分母，恒 100.0%
- 平均撮合天数 = 从发起到达到该节点的自然日数均值
- 样本少于 10 家时提示「样本不足 10 家，环比仅供参考」
- 三条自洽恒等式：分层家数合计 = 员工负责会员合计 = 100；员工撮合成功合计 = 漏斗末节点 52；需求类型合计 = 漏斗首节点 156
- 某模块无数据时只让该模块显示空态，其余模块照常渲染（不是整页空白）

## 复跑的两种模式

- 严格模式：CLAWHUNT_REQUIRE_BROWSER=1 python tools/verify.py 缺截图即判 FAIL（交付方自验用）
- 买家模式：python tools/verify.py 缺截图记 FAIL（截图是本单 AC3/AC4 的证据）
- 变异测试：python tools/mutate.py 自动设 AGENT_SKIP_SHOTS=1 并摘掉 REQUIRE_BROWSER，避免两者互毒化
