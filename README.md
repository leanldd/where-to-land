# 落点 Where to Land

## 观念 / 问题 / 方法 / 结果 Concept · Problem · Method · Result

**观念 Concept** — 选址不是找「最热闹的街」，而是判断一个品牌与一条街区是否互相适配，以及这个判断有多少证据支撑。适配是第一印象，落位靠核实：没有实地观察，就没有「可落地」。
Site selection is not finding the busiest street; it is judging whether a brand and a neighbourhood fit each other, and how much evidence backs that judgement. Fit is a first impression — landing requires verification: without field observation, nothing is "ready to land".

**问题 Problem** — 小众文化品牌（文创、文具、家居、独立时尚）选址靠经验与感觉：街区匹配难以量化，租金判断没有来源，工具若只给排名不给理由与风险，等于把决定推回给感觉；编造的租金数字比没有数字更危险。
Small cultural brands choose locations by experience and feel: neighbourhood fit is hard to quantify, rent judgements lack sources, rankings without reasons and risks push the decision back to intuition, and invented rent figures are worse than none.

**方法 Method** — 品牌画像（卖什么、卖给谁、价格带、风格、租金预算、面积）与街区 14 个维度属性加权匹配得适配度；置信度由证据完整度、证据新旧、实地观察与租金/进场核实构成，未实地观察时封顶；决策指数 = 0.4×适配 + 0.6×（适配×置信/100），置信只决定适配分能兑现多少；另设否决门（进场门槛、形态不兼容、租金超预算 1.3 倍等）先否决再排名。租金带只来自真实挂牌样本并标注来源与日期，查不到就明示「需询价」；预算 ±30% 敏感性测试检验排名稳定性。首批样本为墨尔本与苏州各 6 个街区，按类型对照选取。
Brand profile matched against 14 neighbourhood dimensions for fit; confidence from evidence completeness, recency, field observation and rent/entry verification, capped until visited; decision index weights verified fit above raw fit; veto gates run before ranking. Rent bands come only from real listings with sources and dates — unknown means "enquire", never invented. First samples: six districts each in Melbourne and Suzhou, chosen by typology contrast.

**结果 Result** — 一个双语选址决策工具原型：给出街区排名、推荐理由、风险、租金判断与实地验证清单，模型与数据全部在本仓库可复算。所有分数都是待实地验证的假设，不是市场定论。展示链接：https://leanldd.github.io/where-to-land/
A bilingual site-selection decision prototype: district ranking with reasons, risks, rent verdict and a field-validation checklist, with model and data fully reproducible in this repository. All scores are hypotheses pending field validation, not market verdicts. Live demo: https://leanldd.github.io/where-to-land/

---

**帮小品牌判断一家店、一场快闪应该落在哪条街区，以及为什么。**
**Where should a small brand land its shop or pop-up — and why?**

在线演示 / Live demo: https://leanldd.github.io/where-to-land/ （中文） · https://leanldd.github.io/where-to-land/?lang=en (English)

---

## 这是什么 / What this is

落点是一个街区选址决策工具，面向文创、文具、家居和独立时尚小品牌。它不是选址数据平台，也不是 AI 聊天推荐：用户描述自己的品牌（卖什么、卖给谁、价格带、风格、租金预算与面积），工具给出街区排名、推荐理由、风险和租金判断，并生成实地验证清单——因为真正的落位决定必须去现场看。

Where to Land is a neighbourhood site-selection decision tool for small cultural-creative, stationery, homeware and independent fashion brands. It is not a location-data platform or a chatbot recommendation. You describe your brand — what you sell, to whom, at what price, in what style, with what rent budget and floor area — and the tool ranks districts with reasons, risks and a rent verdict, then generates a field-validation checklist, because a real landing decision has to be checked on the ground.

首批样本城市为墨尔本与苏州（各 6 个街区，按类型对照选取，不是按名气），方法引擎可扩展到更多城市。工具的目的不是比较两座城市，而是判断在一个城市里落在哪条街区。

The first sample cities are Melbourne and Suzhou, six districts each, chosen by typology contrast rather than fame. The method engine is designed to extend to more cities. The tool does not compare the two cities; it decides where within a city a brand should land.

## 方法 / Method

- **适配度 Fit (0–100)**：街区 14 个维度属性（锚点、聚集、停留浏览、交通、游客流量、本地复购、年轻客群、高端形象、日常便利、大面积适配、租金可承受性、进场容易度、差异化空间、全年稳定性）与品牌权重的加权匹配。
- **置信度 Confidence (0–100)**：证据完整度 35% + 证据新旧 15% + 实地观察 20% + 租金/进场核实 30%。没有实地观察之前，置信度封顶，任何街区都拿不到「可落地」。
- **决策指数 Decision index = 0.4 × 适配 + 0.6 × (适配 × 置信 / 100)**：适配只是第一印象，真实落位靠核实，所以置信权重更高；置信度本身不加分，只决定适配分能兑现多少。
- **否决门 Veto gates**：进场门槛过高、形态不兼容、租金负担超预算 1.3 倍（租不起）、大面积/送货不可能——先否决，再排名。适配低于 70 不推荐。
- **租金模块 Rent module**：街区租金带只来自真实挂牌样本并标注来源与日期；查不到公开报价的街区（如统一招商的商场）明示「需询价」，不编数字。预算敏感性测试（±30%）显示双城榜首全部稳定。

所有分数都是待实地验证的假设，不是市场定论。All scores are hypotheses pending field validation, not market verdicts.

## 仓库内容 / Repository contents

| 文件 | 说明 |
|---|---|
| `index.html` | 工具本体，单文件静态页面，中英双语 |
| `PROJECT.md` | 项目简报：定位、流程、视觉系统、设计决策 |
| `research-districts-v1.md` / `districts-v1.csv` | 12+2 个街区的类型对照研究（97 个来源） |
| `scoring.py` / `model-data.json` | 评分模型 v2 与全部数据，可运行复算 |
| `scoring-v2.md` / `scoring-v2.csv` | 6 预置 × 12 街区 = 72 组结果 |
| `rent-evidence.md` 及双城租金研究 | 挂牌租金样本、租金带与未核实缺口 |
| `sensitivity.py` | 租金预算 ±30% 敏感性测试 |

运行模型 / Run the model: `python3 scoring.py`（重新生成结果文件）· `python3 sensitivity.py`

## 设计 / Design

视觉来自街道与交通标识：沥青夜色、标线黄、电车绿、砖红、混凝土灰；地图即界面，排名如线路站点，街区详情如街道剖面；落点测绘钉是贯穿全站的签名元素。中英双语，英式拼写，零售形态词表按本地设计（快闪店/商场中岛/街边店 vs pop-up / mall kiosk / high street）。

The visual identity comes from streets and transport signage: asphalt night, road-marking yellow, tram green, brick red, concrete grey. The map is the interface, the ranking reads like a route with stops, district detail like a street section, and the survey pin is the signature element throughout. Bilingual EN/中文， British spelling, locally designed retail vocabulary.

## 署名与分工 / Attribution

由 Dandan Lu 主导：问题定义、街区类型对照框架、品牌画像输入逻辑、评分与置信度模型、租金模块、视觉方向与全部产品决策；研究与数据整理、模型实现与网页代码为 AI 辅助完成，逐项可追溯到本仓库文件。

Led by Dandan Lu: problem definition, district typology framework, brand-profile input logic, scoring and confidence model, rent module, visual direction and all product decisions. Research, data compilation, model implementation and web code were AI-assisted and are traceable file by file in this repository.

背景 / Background: Master of Information Systems, University of Melbourne; MSc Landscape Architecture, Politecnico di Milano (110/110). 研究城市与运营品牌，是这个工具的出发点。Researching cities and operating brands is where this tool comes from.
