# 格物 LATTICE · 公开层 `pub-2026-11-30`

**一句话：说一句产品需求，当场给出「原子—约束—钱—链条—批量敏感性」五层方案；报告可被人复算，责任能落到人身上。**

在线体验：<https://fnhiq23.github.io/lattice-gewu/demo/>（本站托管）

可验证性：<https://fnhiq23.github.io/lattice-gewu/health/> —— 根哈希 + 逐文件指纹，`bash verify.sh   # 或 python3 tools/step_parity.py 看 STEP 判据一致性` 自验（root 每次改动都会变，以 health.json 为准）

水印：本仓文件内嵌可追溯标记 `LATTICE-CANARY-7f3a` 与内容指纹（`PUBLIC_MANIFEST` 中的 sha256/fp）。转载、二次分发请保留 `README` 顶部标记行，这既是署名，也是溯源。

---

## 这是什么

不是「又一个生成器」。格物做的是**验证与结算层**：任何 CAD/生成器（含 Skyfall 这类研究预览、以及你自己的建模工具）产出的件，进格物后拿到的是

1. **能不能做**：DFM 规则逐条判定（通过 / 有条件 / 拦截），判不了的标「本轮不判」，不冒充 PASS；
2. **值多少钱**：从最小原子（材料, 质量, 工艺族, 公差, 件数）算到到厂价与报价，逐行可复算；
3. **谁负责**：哈希链工单 `post → claim → deliver → verify → signoff → settle`，签名信封（DSSE）可离线验证；
4. **全链条要几天**：设计 → 工装 → 试制 → 认证 → 量产 → 交付，关键路径能指出来。

## 快速跑（无依赖）

```bash
# 1) 规则判定：一个故意不合格的样例件（12 条 → 11 条不过）
python3 -c "
import json
from gewu import rules
o = json.load(open('open/example/gw-demo-001.json'))
r = rules.evaluate(o)
print('规则', len(r), '不合格', sum(1 for x in r if not x['pass']))
print([x['id'] for x in r if not x['pass']])
"

# 2) 到厂价内核：出厂 ¥1200、7.4kg、国内、1000 台
python3 -c "
from gewu import cost
c = cost.landed(unit=1200, yld=0.96, mass_kg=7.4, lane={'rate':0.9,'duty':0.0}, lead_days=3, qty=1000)
print({k: round(v,2) for k,v in c.items()})
"

# 3) 前端演示（浏览器内自算，与后端同公式）
python3 -m http.server 8000    # 打开 http://127.0.0.1:8000/demo/
```

## 目录

| 路径 | 内容 |
|---|---|
| `demo/index.html` | 单文件前端，浏览器内跑同一套公式（材料区间中值、工时按质量线性、认证天数经验值） |
| `demo/step.html` | 图纸体检：拖入 STEP 当场给区间（包围盒→件型→净重区间→到厂价区间 + 三个必答问题） |
| `packs/pcba-ccc/` | 真件验证包：3 件探针 + 60 件小批、四道门、判定器（`python3 packs/pcba-ccc/decide.py`） |
| `harvest/inbox.json` | 人工投喂队列：只收 https、拒内网、权重 0.6、页面标注未自动核验（`python3 tools/inbox_add.py ...`） |
| `harvest/` + `data/` | 公开数据投喂：超图（节点/超边/权重衰减）+ 无人区排序 + 哈希台账（`python3 harvest/run.py --force`） |
| `demo/ai.html` | AI 报价助手：浏览器内槽位解析 + 七链解释 + 假设/澄清 + 可接自有模型 |
| `meta/` | 元认知层：14 条公理、14 个模型、7 条链/任务、幻觉门、提纯台账（`python3 meta/engine.py`） |
| `demo/samples/` | 两个示例件（法兰环 120×120×18、薄板 300×200×2），任何人可下载复算 |
| `open/spec/atom-schema.md` | 13 个原子单元定义（材料/质量/工艺族/公差/件数…） |
| `open/spec/health-report.schema.json` | 判定输出格式 |
| `open/example/gw-demo-001.json` | 故意不合格样例件 |
| `gewu/cost.py` `gewu/params.py` | 到厂价内核 + 15 个常数注册表 |
| `gewu/rules.py` `gewu/canon.py` `gewu/domain.py` | DFM 规则、规范化、品类规则集 |
| `gewu/ledger.py` `gewu/attest.py` | 哈希链工单、DSSE 签名信封 |
| `gewu/vault.py` | 承诺 / Merkle / 可验不可看（承诺与明文分离） |
| `gewu/market.py` `gewu/agents.py` | 发单接单撮合、托管分期、席位 |
| `gewu/lattice.py` `gewu/gate.py` | 跨品类对账、Fab Release Gate |
| `packs/SCHEMA.md` | 品类包格式（8 工艺族 × 5 材料 ≈ 40 包的覆盖轴） |
| `A22_platform.md` `A23_market.md` | 平台层与经济体设计（数字与口径都写在里面） |
| `RADAR.md` | 借鉴来源与署名（in-toto、kicad-happy 等） |

## 明确不发布（私有层）

- 水印嵌入参数与抖动策略、证据链构造细节
- 全量 15 类原型库与 40 个品类包的 BOM 数据
- 供应链报价图谱、供方台账与议价模型
- 智能合约审计/部署配置、签核网络配置

公开层足够让你**复算并反驳**上面的每一个数字；不够让你**直接克隆**它的报价能力。这是有意的边界。

## 边界（先写清楚，免得误读）

- 前端为 L0 估算：材料价取区间中值、工时按质量线性、认证为经验值，误差 ±15% 量级，不可作为合同价；
- 本仓不承诺适航、不承诺合规结论，认证天数只是排期假设；
- 合约为演示实现，**未审计、未部署**，链上无真实资金；
- 报告是工程可制造性体检，不是设计服务，不替代持证工程师签核。

## 许可

MIT（见 `LICENSE`）。数据与品牌标识不在授权范围。
| 工业超脑内核 K1 | `brain/` · `core/` | 契约→注册表→调度→安全门→台账；OPC-UA/Modbus/REST 归一；`python3 -m core demo` + `python3 tools/core_check.py`（34 断言） |
| Agent 集群 | `agents/` | 12 席官方 + 用户自配席；A0–A4 分级、G1–G9 门、接管经济学；`python3 -m agents.runtime` + `python3 tools/agents_check.py`（33 断言） |
| 接通台/网关 | `connect/` · `tools/gateway.py` | 一个端口服务静态页并暴露 `/api/kernel/plan`、`/api/agents/validate`、`/api/agents/plan`、`/api/ledger/verify`；`python3 tools/gateway.py 8788` + `python3 tools/connect_check.py`（22 断言） |
| 全局审计 | `audit/` · `NOTICE` · `PUBLIC_PRIVATE.md` | 安全/知识产权/技术/商业四域；凭证与个人信息零命中；逐目录公开裁决；`python3 audit/scan.py` + `python3 tools/audit_check.py`（24 断言）；CI 每次 push 跑 |
