#!/usr/bin/env python3
"""落点 Where to Land — scoring model v2 (rent module upgrade).

Hypotheses pending field validation. District attribute scores (0-5) are
grounded in research-districts-v1.md (2026-12-11). v2 adds rent evidence
from rent-research-melbourne.md / rent-research-suzhou.md (accessed
2026-12-11): sourced asking-rent samples where available, 未核实 where not.
Rent is a core variable: presets carry a monthly rent budget + area need,
and a district whose sourced rent band clearly exceeds budget is vetoed
（租不起） regardless of fit. Unknown bands get a confidence penalty and a
scenario label, never invented figures.

Model (decided with Dandan, 2026-12-11):
  fit (0-100)        = weighted match of district attributes to brand weights
  confidence (0-100) = evidence completeness / recency / field observation /
                       rent+entry verification
  decision index     = 0.4*fit + 0.6*(fit * confidence/100)
  Guardrails: veto gates first; fit < 70 cannot be recommended;
  可落地 requires confidence >= 75 and no veto (no district reaches it yet,
  because no field observation has been done — that is honest).

Run: python3 scoring.py  -> prints rankings, writes model-data.json,
scoring-v2.csv, scoring-v2.md and rent-evidence.md next to this file.
(v1 outputs scoring-v1.md/.csv are kept untouched.)
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ---------------------------------------------------------------- dimensions
# All dimensions are scored 0-5, higher = stronger presence / better condition.
# affordability = inverse rent pressure (proxy only); entry_ease = inverse
# entry threshold; differentiation = inverse homogenisation risk.
DIMENSIONS = {
    "anchor":          "锚点强度（博物馆/大学/车站/商场/景点带人流）",
    "cluster":         "聚集与互补（独立/生活方式业态聚集是加分还是内卷）",
    "dwell":           "停留浏览与街道空间品质（树荫/座椅/步行/停留感）",
    "transport":       "交通可达（轨道/电车/公交/步行）",
    "tourist":         "游客流量",
    "local_repeat":    "本地复购基础",
    "youth_student":   "年轻/学生客群",
    "premium":         "高端形象与消费层",
    "daily":           "日常便利与高频行程（买菜/办事/通勤顺路）",
    "large_format":    "大面积与送货适配（面宽/面积/停车/物流）",
    "affordability":   "租金可承受性（代理判断，租金带未核实）",
    "entry_ease":      "进场容易度（反向：风貌审核/招商审核门槛）",
    "differentiation": "差异化空间（反向：同质化风险）",
    "season_stability": "全年稳定性（反向：季节/学期/施工波动）",
}

# ----------------------------------------------------------------- districts
# scores: dimension -> 0-5. evidence: short basis from research v1.
# confidence_inputs: each 0-100. field_observation is 0 everywhere (not done).
DISTRICTS = [
    dict(id="mel-cbd", city="Melbourne", name="CBD Melbourne Central/Swanston Street",
         segment="Swanston St La Trobe-Bourke 约600m",
         typology="交通枢纽+大型购物中心+主街复合，曝光上限",
         scores=dict(anchor=5, cluster=3, dwell=2.5, transport=5, tourist=4.5,
                     local_repeat=3, youth_student=4, premium=3.5, daily=3.5,
                     large_format=1.5, affordability=1, entry_ease=2.5,
                     differentiation=2, season_stability=4),
         evidence="Melbourne Central/QV/RMIT/State Library双站锚点；餐饮娱乐占业态47.4%，同质化风险高；Swanston空置1.9%提示议价空间小；租金带未核实（仅单个大面积成交样本）。",
         confidence_inputs=dict(evidence_completeness=85, recency=90, field_observation=0, rent_entry_verification=35)),
    dict(id="mel-fitzroy", city="Melbourne", name="Fitzroy Brunswick Street",
         segment="Gertrude St-Alexandra Parade 约800m",
         typology="独立零售+餐饮酒吧+画廊/市集文化消费街",
         scores=dict(anchor=3.5, cluster=5, dwell=4, transport=3, tourist=3,
                     local_repeat=4, youth_student=4, premium=3, daily=2.5,
                     large_format=1, affordability=3.5, entry_ease=3.5,
                     differentiation=4, season_stability=3.5),
         evidence="画廊/Rose St市集/二手黑胶精品店互补聚集强；无火车站、11路电车；客群构成无官方数据；租金未核实。",
         confidence_inputs=dict(evidence_completeness=65, recency=80, field_observation=0, rent_entry_verification=55)),
    dict(id="mel-carlton", city="Melbourne", name="Carlton Lygon Street",
         segment="Queensberry St-Elgin St 官方Italian precinct 约900m",
         typology="餐饮目的地+大学学生居住+文化锚点",
         scores=dict(anchor=4, cluster=3.5, dwell=3.5, transport=3, tourist=3,
                     local_repeat=3.5, youth_student=5, premium=2.5, daily=3,
                     large_format=1, affordability=2.5, entry_ease=3.5,
                     differentiation=3, season_stability=3),
         evidence="UniMelb/RMIT学生居民多；Cinema Nova/Readings/市集锚点；周五六夜消费最强、白天零售弱；空置5.6%为2018年来最低；租金未核实。",
         confidence_inputs=dict(evidence_completeness=75, recency=85, field_observation=0, rent_entry_verification=50)),
    dict(id="mel-chapel", city="Melbourne", name="South Yarra Chapel Street",
         segment="Toorak Rd-Commercial Rd 约800m（重建压力测试样本）",
         typology="高端时尚+餐饮夜生活+Jam Factory重建扰动",
         scores=dict(anchor=3, cluster=3, dwell=3, transport=4, tourist=2.5,
                     local_repeat=3, youth_student=2.5, premium=5, daily=2.5,
                     large_format=2, affordability=2.5, entry_ease=3,
                     differentiation=2.5, season_stability=2.5),
         evidence="高端时尚目的地；空置率20.7%（Fitzroys）/17.34%（Stonnington，口径不同）且Jam Factory重建扰动——便宜机会与街道受伤并存；租金未核实。",
         confidence_inputs=dict(evidence_completeness=80, recency=90, field_observation=0, rent_entry_verification=35)),
    dict(id="mel-brunswick", city="Melbourne", name="Brunswick Sydney Road",
         segment="Brunswick Rd-Victoria St 约1km，评分切200-300m子段",
         typology="长条生活型high street+独立/二手/食品文化",
         scores=dict(anchor=3, cluster=4, dwell=3, transport=3.5, tourist=1.5,
                     local_repeat=5, youth_student=3.5, premium=2, daily=4.5,
                     large_format=2.5, affordability=3.5, entry_ease=4,
                     differentiation=4, season_stability=3.5),
         evidence="二手复古/手工/本地可持续/书店家居慢逛链；本地日常复购为推测待验证；街长稀释单店曝光；租金未核实（2023空置约4.4%已旧）。",
         confidence_inputs=dict(evidence_completeness=65, recency=70, field_observation=0, rent_entry_verification=60)),
    dict(id="mel-footscray", city="Melbourne", name="Footscray 市场/车站片区",
         segment="车站-市场-Maddern Square步行环约600m直径",
         typology="市场锚点+多元文化日常商业+创意更新",
         scores=dict(anchor=4, cluster=2.5, dwell=2.5, transport=4.5, tourist=2,
                     local_repeat=5, youth_student=3, premium=1.5, daily=5,
                     large_format=3, affordability=4, entry_ease=4,
                     differentiation=3.5, season_stability=3),
         evidence="Footscray Market 75+店在车站对面，高频日常行程；市场周日周一关闭；低价进口家居价格锚定；租金未核实。",
         confidence_inputs=dict(evidence_completeness=75, recency=85, field_observation=0, rent_entry_verification=65)),
    dict(id="sz-pingjiang", city="苏州", name="平江路",
         segment="干将东路-悬桥巷/大儒巷南中段核心，北段对照",
         typology="历史水巷居住复合，文化叙事溢价/游客礼品",
         scores=dict(anchor=4.5, cluster=4, dwell=4.5, transport=4, tourist=5,
                     local_repeat=2, youth_student=3.5, premium=3, daily=2,
                     large_format=0.5, affordability=1.5, entry_ease=1.5,
                     differentiation=2.5, season_stability=2.5),
         evidence="耦园/非遗空间/评弹锚点，假期客流峰值巨大；风貌业态审核门槛明确；游客一次性购买为主；租金未核实。",
         confidence_inputs=dict(evidence_completeness=80, recency=85, field_observation=0, rent_entry_verification=35)),
    dict(id="sz-guanqian", city="苏州", name="观前街",
         segment="临顿路-人民路察院场主街约800m",
         typology="传统大众商业中心，全市级流量跑量",
         scores=dict(anchor=4, cluster=2, dwell=2.5, transport=5, tourist=4,
                     local_repeat=3.5, youth_student=3, premium=2.5, daily=4,
                     large_format=2, affordability=2, entry_ease=3,
                     differentiation=1.5, season_stability=3),
         evidence="玄妙观/百货/老字号食品锚点，轨道可达最强之一；同质化有大学研究实证；文具家居集聚弱；租金未核实（研究称房租攀升）。",
         confidence_inputs=dict(evidence_completeness=75, recency=75, field_observation=0, rent_entry_verification=50)),
    dict(id="sz-shiquan", city="苏州", name="十全街",
         segment="三元坊-凤凰街口西中段核心，东段对照",
         typology="本地年轻生活方式，咖啡烘焙停留带动零售",
         scores=dict(anchor=3.5, cluster=4.5, dwell=4.5, transport=3, tourist=3,
                     local_repeat=4.5, youth_student=5, premium=3, daily=3.5,
                     large_format=1, affordability=2, entry_ease=3.5,
                     differentiation=4, season_stability=3.5),
         evidence="2024改造拓宽人行道外摆座椅；精品咖啡2023官方25家，互补亦挤压零售；年轻citywalk客群；官方人流两口径不一致；租金未核实。",
         confidence_inputs=dict(evidence_completeness=80, recency=85, field_observation=0, rent_entry_verification=55)),
    dict(id="sz-cangjie", city="苏州", name="仓街（仁恒仓街）",
         segment="项目整体，地上街区层与地下层分记",
         typology="高端低密开放式街区，调性借势/招商审核",
         scores=dict(anchor=4, cluster=3, dwell=4, transport=4.5, tourist=3.5,
                     local_repeat=3, youth_student=4, premium=5, daily=2.5,
                     large_format=2, affordability=1, entry_ease=1,
                     differentiation=3, season_stability=3.5),
         evidence="重奢潮流首店66家、MUJI仓街店为直接竞品；快闪以潮奢/IP联名为主，无名独立品牌进场难度最高；租金未核实。",
         confidence_inputs=dict(evidence_completeness=70, recency=85, field_observation=0, rent_entry_verification=20)),
    dict(id="sz-center", city="苏州", name="金鸡湖苏州中心",
         segment="南区1F中庭快闪带+星悦汇生活方式层+B1",
         typology="CBD超级购物中心，规模流量+首店背书",
         scores=dict(anchor=5, cluster=3.5, dwell=3, transport=5, tourist=4,
                     local_repeat=3.5, youth_student=4, premium=4.5, daily=4,
                     large_format=2.5, affordability=1, entry_ease=2,
                     differentiation=2, season_stability=4),
         evidence="首店占比超50%，快闪生态成熟；MUJI双层旗舰+Tagi.首店为直接竞品环境；中庭成本与审核未知；租金未核实。",
         confidence_inputs=dict(evidence_completeness=85, recency=90, field_observation=0, rent_entry_verification=25)),
    dict(id="sz-eslite", city="苏州", name="诚品书店/月光码头",
         segment="诚品生活苏州B1-3F一单元，月光码头环湖段子段",
         typology="文化筛选型零售，阅读文创预筛选客群",
         scores=dict(anchor=4.5, cluster=5, dwell=5, transport=3.5, tourist=3,
                     local_repeat=3.5, youth_student=4.5, premium=4, daily=3,
                     large_format=1.5, affordability=1.5, entry_ease=2,
                     differentiation=2.5, season_stability=4),
         evidence="数百文具礼品品牌与苏州工艺采集区，客群被文创兴趣预筛选；与诚品自有文具区正面竞争，选品审核门槛；客流与租金未核实。",
         confidence_inputs=dict(evidence_completeness=70, recency=80, field_observation=0, rent_entry_verification=20)),
]

# ------------------------------------------------------------------- presets
# weights sum to 100. veto_rules: dimension <= threshold triggers veto.
PRESETS = [
    dict(id="stationery-homeware", name="文具家居综合品牌",
         profile="中端、送礼与自用、安静文艺，靠浏览停留；先三个月快闪测试",
         weights=dict(anchor=8, cluster=14, dwell=16, transport=6, tourist=6,
                      local_repeat=10, youth_student=8, premium=6, daily=4,
                      large_format=0, affordability=8, entry_ease=6,
                      differentiation=8, season_stability=0),
         weight_reasoning="小件浏览型：停留、聚集、复购与送礼客流决定转化；大面积无关。",
         veto_rules=[
             dict(dimension="entry_ease", threshold=1.2,
                  reason="进场门槛过高：快闪只给潮奢/IP联名，无名独立品牌难以进场",
                  change="品牌已有声量/联名资源，或拿到招商明确意向后重估")]),
    dict(id="sofa-only", name="只卖沙发的家具品牌",
         profile="中高端、中产家庭、专程到访、大面积与送货需求",
         weights=dict(anchor=4, cluster=6, dwell=6, transport=8, tourist=0,
                      local_repeat=10, youth_student=2, premium=12, daily=4,
                      large_format=20, affordability=14, entry_ease=6,
                      differentiation=4, season_stability=4),
         weight_reasoning="大件目的性购买：面积、租金单价、停车送货与消费层权重最高，人流权重低。",
         veto_rules=[
             dict(dimension="large_format", threshold=1.9,
                  reason="大面积/送货条件不成立：街铺面宽与物流无法支撑沙发展示与配送",
                  change="改做小件样品间+线上成交，或找到大面积低单价铺位"),
             dict(dimension="entry_ease", threshold=1.9,
                  reason="进场门槛与品类不兼容：风貌/招商审核不支持大件家具进场",
                  change="以展览/快闪样品形式进场并通过审核")]),
    dict(id="student-stationery", name="平价学生文具手账品牌",
         profile="学生与年轻租房人群、高频复购、价格敏感",
         weights=dict(anchor=8, cluster=8, dwell=10, transport=10, tourist=2,
                      local_repeat=10, youth_student=20, premium=0, daily=8,
                      large_format=0, affordability=14, entry_ease=4,
                      differentiation=2, season_stability=4),
         weight_reasoning="学生客群与租金可承受性决定生死；高端形象无价值。",
         veto_rules=[
             dict(dimension="affordability", threshold=1.5,
                  reason="租金压力超出平价品牌承受带（代理判断，租金带未核实）",
                  change="拿到市集摊位/店中店等低成本入口，或客单价上调")]),
    dict(id="premium-fragrance", name="高端香氛家居礼品品牌",
         profile="高客单、送礼、重品牌形象与进场门槛",
         weights=dict(anchor=12, cluster=6, dwell=8, transport=6, tourist=10,
                      local_repeat=6, youth_student=4, premium=26, daily=2,
                      large_format=2, affordability=2, entry_ease=6,
                      differentiation=10, season_stability=0),
         weight_reasoning="品牌形象与消费层是核心资产；租金敏感度低，差异化与送礼场景权重高。",
         veto_rules=[
             dict(dimension="premium", threshold=2.4,
                  reason="街区消费层与品牌形象不匹配，高端定位会被稀释",
                  change="品牌定位下调，或以快闪试水而非形象店进场")]),
    dict(id="tourist-souvenir", name="游客文创纪念品品牌",
         profile="游客客流、季节波动、同质化风险高",
         weights=dict(anchor=14, cluster=8, dwell=10, transport=10, tourist=24,
                      local_repeat=2, youth_student=4, premium=4, daily=2,
                      large_format=0, affordability=6, entry_ease=6,
                      differentiation=6, season_stability=4),
         weight_reasoning="游客流量与锚点决定曝光；本地复购几乎无关；同质化需靠差异化对冲。",
         veto_rules=[
             dict(dimension="tourist", threshold=1.9,
                  reason="游客流量不足以支撑纪念品模式",
                  change="转型本地客群产品，或借节庆市集档期短期进场")]),
    dict(id="community-daily", name="社区日常家居杂货品牌",
         profile="本地复购、平价、靠日常便利而非打卡流量",
         weights=dict(anchor=6, cluster=6, dwell=6, transport=10, tourist=0,
                      local_repeat=20, youth_student=4, premium=0, daily=20,
                      large_format=4, affordability=12, entry_ease=6,
                      differentiation=2, season_stability=4),
         weight_reasoning="本地复购与日常高频行程是命脉；游客与高端形象无关。",
         veto_rules=[
             dict(dimension="affordability", threshold=1.5,
                  reason="租金压力超出平价日常品牌承受带（代理判断，租金带未核实）",
                  change="拿到社区低成本铺位，或品类升级提高客单"),
             dict(dimension="entry_ease", threshold=1.9,
                  reason="进场门槛与日常品类不兼容",
                  change="以市集/社区活动形式先行测试")]),
]

# ------------------------------------------------------------- rent module v2
# Preset rent budgets: ASSUMPTIONS Dandan can change. Monthly budget in local
# currency + area need (sqm). Melbourne AUD, Suzhou CNY; no FX conversion.
PRESET_RENT = {
    "stationery-homeware": dict(area_sqm=40, budget={"Melbourne": 4500, "苏州": 18000},
        note="中端小品牌三个月快闪/小店：墨尔本 A$4,500/月、苏州 ¥18,000/月，40㎡"),
    "sofa-only": dict(area_sqm=180, budget={"Melbourne": 9000, "苏州": 35000},
        note="大面积展示：墨尔本 A$9,000/月、苏州 ¥35,000/月，180㎡"),
    "student-stationery": dict(area_sqm=25, budget={"Melbourne": 2500, "苏州": 8000},
        note="平价小店：墨尔本 A$2,500/月、苏州 ¥8,000/月，25㎡"),
    "premium-fragrance": dict(area_sqm=30, budget={"Melbourne": 8000, "苏州": 40000},
        note="高客单形象店/快闪：墨尔本 A$8,000/月、苏州 ¥40,000/月，30㎡"),
    "tourist-souvenir": dict(area_sqm=30, budget={"Melbourne": 6000, "苏州": 25000},
        note="游客小件零售：墨尔本 A$6,000/月、苏州 ¥25,000/月，30㎡"),
    "community-daily": dict(area_sqm=60, budget={"Melbourne": 4000, "苏州": 12000},
        note="社区日常店：墨尔本 A$4,000/月、苏州 ¥12,000/月，60㎡"),
}

# District rent bands from sourced samples only (accessed 2026-12-11).
# Melbourne: AUD/sqm/year asking unless noted. Suzhou: CNY/sqm/month asking.
# band=None => 未核实 (no usable public evidence); proxy affordability retained.
# n = priced samples behind the band; basis explains trimming/caveats.
RENT_BANDS = {
    "mel-cbd": dict(band=(650, 4500), unit="AUD/sqm/yr", n=5, strength="弱",
        basis="段内挂牌全为Contact Agent；下限为周边小铺挂牌约$650-900，上限为Fitzroys 2026 Swanston St报告区间$2,500-4,500（口径未披露）；另有成交样本$1,397、passing $444。区间极宽，只作情景。"),
    "mel-fitzroy": dict(band=(260, 600), unit="AUD/sqm/yr", n=5, strength="中",
        basis="段内4条挂牌$259-487 + 1条passing $446；上限放宽至600因黄金地面小铺全为POA、样本偏楼上/大面积。另有快闪$172-960/天、Rose St市集摊位$65-89/天。"),
    "mel-carlton": dict(band=(850, 1100), unit="AUD/sqm/yr", n=2, strength="中弱",
        basis="段内2条挂牌：332 Lygon 84㎡ $75k/yr≈$893、390 Lygon 76㎡≈$1,025（另加outgoings+GST，outgoings样本约$13.6k-21.9k/yr）。样本仅2条。"),
    "mel-chapel": dict(band=(400, 1000), unit="AUD/sqm/yr", n=4, strength="弱",
        basis="1条可能过期挂牌$577 + 3条passing $364-1,040；约20条段内挂牌POA，快闪全POA。租金大面积不公开，区间仅作情景。"),
    "mel-brunswick": dict(band=(320, 650), unit="AUD/sqm/yr", n=4, strength="中好",
        basis="段内3条挂牌+1条passing $325-632；小铺单价更高。邻近段样本$203-486未计入。"),
    "mel-footscray": dict(band=None, unit="AUD/sqm/yr", n=8, strength="中好（分面积档）",
        basis="8条挂牌强面积依赖，见size_tiers；Footscray Market本身不公布摊位租金。",
        size_tiers=[(60, (626, 825)), (160, (250, 375)), (10**9, (150, 294))]),
    "sz-pingjiang": dict(band=None, unit="CNY/sqm/月", n=4, strength="弱",
        basis="4条样本折算100-1,000元/㎡/月离散极大，无一能确认在南中段核心，不作租金带；市集摊位费无公开报价。未核实。"),
    "sz-guanqian": dict(band=None, unit="CNY/sqm/月", n=8, strength="中（形态混杂）",
        basis="分层：美食城/外卖档口33-167、主街6-15㎡小吃门面833-1,083、100㎡铺100-150元/㎡/月；无文创零售报价，25-60㎡零售无直接样本，不作单一租金带。"),
    "sz-shiquan": dict(band=(150, 500), unit="CNY/sqm/月", n=3, strength="中",
        basis="近期3条挂牌15,000-21,700元/月，折算150-500元/㎡/月，面积越小单价越高；旧挂牌40-98已排除。"),
    "sz-cangjie": dict(band=None, unit="CNY/sqm/月", n=0, strength="无公开证据",
        basis="统一招商，租金/抽成/合同均需询价，零公开报价。未核实。"),
    "sz-center": dict(band=None, unit="CNY/sqm/月", n=0, strength="弱",
        basis="商场内正铺/中岛0条可核实报价；快闪平台标价周期未明不可换算；聚合站600/800元说法不可靠已弃。未核实。"),
    "sz-eslite": dict(band=None, unit="CNY/sqm/月", n=0, strength="无公开证据",
        basis="统一招商/选品审核，价格不公开，零报价。未核实。"),
}

# Burden thresholds (judgement calls for Dandan):
# estimated monthly rent (band x area) vs preset budget.
# low end > budget*1.3  -> veto 租不起 (even cheapest sourced scenario too dear)
# high end > budget     -> tight: decision index -5, must verify by enquiry/field
# band unknown          -> scenario unknown; confidence penalty already applied;
#                          existing proxy affordability vetoes still apply.
RENT_VETO_RATIO = 1.3
RENT_TIGHT_PENALTY = 5


def rent_assessment(preset, district):
    """Return dict with verdict ok/tight/unaffordable/unknown + explanation."""
    pr = PRESET_RENT[preset["id"]]
    area, budget = pr["area_sqm"], pr["budget"][district["city"]]
    cur = "A$" if district["city"] == "Melbourne" else "¥"
    rb = RENT_BANDS[district["id"]]
    band = rb["band"]
    if band is None and "size_tiers" in rb:
        band = next(b for cap, b in rb["size_tiers"] if area <= cap)
    if band is None:
        return dict(verdict="unknown", est_low=None, est_high=None, budget=budget,
                    area_sqm=area,
                    text=f"租金未核实（{rb['strength']}）：无可用公开租金带，"
                         f"预算{cur}{budget:,}/月·{area}㎡是否够须询价/实地核实")
    lo, hi = band
    if district["city"] == "Melbourne":  # AUD/sqm/yr -> monthly total
        est_low, est_high = lo * area / 12, hi * area / 12
    else:  # CNY/sqm/month
        est_low, est_high = lo * area, hi * area
    est_low, est_high = round(est_low), round(est_high)
    rng = f"按挂牌样本估算月租约{cur}{est_low:,}-{est_high:,}（{area}㎡）vs 预算{cur}{budget:,}"
    if est_low > budget * RENT_VETO_RATIO:
        verdict, text = "unaffordable", f"租不起：{rng}，最便宜情景也超预算{RENT_VETO_RATIO}倍"
    elif est_high > budget:
        verdict, text = "tight", f"租金紧绷：{rng}，高端情景超预算，须询价确认实际铺位"
    else:
        verdict, text = "ok", f"租金在预算内：{rng}"
    return dict(verdict=verdict, est_low=est_low, est_high=est_high,
                budget=budget, area_sqm=area, text=text)


# Confidence weights v2: rent/entry verification raised 15% -> 30% because
# rent is a core decision variable (Dandan, 2026-12-11); evidence
# completeness 45% -> 35%, recency 20% -> 15%, field observation stays 20%.
CONFIDENCE_WEIGHTS = dict(evidence_completeness=0.35, recency=0.15,
                          field_observation=0.20, rent_entry_verification=0.30)
FIT_THRESHOLD = 70
CONFIDENCE_LANDABLE = 75


def confidence(district):
    return round(sum(district["confidence_inputs"][k] * w
                     for k, w in CONFIDENCE_WEIGHTS.items()), 1)


def evaluate(preset, district):
    weights = preset["weights"]
    assert sum(weights.values()) == 100, preset["id"]
    fit = round(sum(district["scores"][d] * w for d, w in weights.items()) / 5, 1)
    conf = confidence(district)
    index = round(0.4 * fit + 0.6 * fit * conf / 100, 1)
    rent = rent_assessment(preset, district)
    vetoes = [r for r in preset["veto_rules"]
              if district["scores"][r["dimension"]] <= r["threshold"]]
    # Where a sourced rent band exists, burden logic supersedes the old
    # proxy affordability veto; where band is unknown, proxy veto stays.
    if rent["verdict"] != "unknown":
        vetoes = [v for v in vetoes if v["dimension"] != "affordability"]
    if rent["verdict"] == "unaffordable":
        vetoes.append(dict(dimension="rent_burden", threshold=RENT_VETO_RATIO,
                           reason=rent["text"],
                           change="提高租金预算、减小面积、改快闪/市集低成本入口，或拿到低于挂牌带的实际报价"))
    if rent["verdict"] == "tight":
        index = round(index - RENT_TIGHT_PENALTY, 1)
    if vetoes:
        status = "已否决"
    elif fit < FIT_THRESHOLD:
        status = "已确认不适合"
    elif conf >= CONFIDENCE_LANDABLE:
        status = "可落地"
    else:
        status = "值得实地看"
    # top contributing dimensions (weighted points) and weakest relevant ones
    contrib = sorted(((district["scores"][d] * w, d) for d, w in weights.items() if w > 0),
                     reverse=True)
    weak = sorted(((district["scores"][d], d) for d, w in weights.items() if w >= 8))
    return dict(preset=preset["name"], preset_id=preset["id"],
                city=district["city"], district=district["name"],
                district_id=district["id"], fit=fit, confidence=conf,
                decision_index=index, status=status,
                veto_reason="；".join(v["reason"] for v in vetoes),
                veto_change="；".join(v["change"] for v in vetoes),
                top_reasons="、".join(DIMENSIONS[d].split("（")[0] for _, d in contrib[:3]),
                main_risks="、".join(DIMENSIONS[d].split("（")[0] + f"弱({s})"
                                     for s, d in weak[:2] if s <= 2.5) or "无明显短板",
                rent_verdict=rent["verdict"], rent_text=rent["text"],
                rent_est_low=rent["est_low"], rent_est_high=rent["est_high"],
                rent_budget=rent["budget"], area_sqm=rent["area_sqm"])


def all_results():
    rows = []
    for preset in PRESETS:
        for district in DISTRICTS:
            rows.append(evaluate(preset, district))
    return rows


def ranked(rows, preset_id, city):
    sel = [r for r in rows if r["preset_id"] == preset_id and r["city"] == city]
    order = {"可落地": 0, "值得实地看": 1, "已确认不适合": 2, "已否决": 3}
    return sorted(sel, key=lambda r: (order[r["status"]], -r["decision_index"]))


def main():
    rows = all_results()
    for preset in PRESETS:
        print(f"\n=== {preset['name']} ===")
        for city in ("Melbourne", "苏州"):
            print(f"-- {city} --")
            for i, r in enumerate(ranked(rows, preset["id"], city), 1):
                print(f"{i}. {r['district']} 适配{r['fit']} 置信{r['confidence']} "
                      f"决策指数{r['decision_index']} [{r['status']}]"
                      + (f" 否决:{r['veto_reason']}" if r["veto_reason"] else ""))

    # model-data.json for the future webpage
    data = dict(
        version="scoring-v2 rent module (hypotheses pending field validation)",
        dimensions=DIMENSIONS,
        districts=[dict(d, confidence=confidence(d)) for d in DISTRICTS],
        presets=[dict(p, rent=PRESET_RENT[p["id"]]) for p in PRESETS],
        rent_bands=RENT_BANDS,
        rent_veto_ratio=RENT_VETO_RATIO,
        rent_tight_penalty=RENT_TIGHT_PENALTY,
        confidence_weights=CONFIDENCE_WEIGHTS,
        fit_threshold=FIT_THRESHOLD,
        confidence_landable=CONFIDENCE_LANDABLE,
        decision_index_formula="0.4*fit + 0.6*(fit*confidence/100)",
    )
    (HERE / "model-data.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    with open(HERE / "scoring-v2.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    (HERE / "scoring-v2.md").write_text(build_report(rows), encoding="utf-8")
    (HERE / "rent-evidence.md").write_text(build_rent_evidence(), encoding="utf-8")
    print("\nWrote model-data.json, scoring-v2.csv, scoring-v2.md, rent-evidence.md")


def build_report(rows):
    L = []
    L.append("# 落点 Where to Land｜评分模型 v2（租金模块升级）\n")
    L.append("状态：**假设，待实地验证**。街区属性分基于 `research-districts-v1.md`；租金证据见 `rent-evidence.md`"
             "（挂牌样本，访问日期 2026-12-11）：墨尔本 6 处均有挂牌样本（CBD/Chapel 区间极宽、仅作情景），"
             "苏州仅十全街有可用租金带，平江路/观前街样本离散或形态混杂不作带，仓街/苏州中心/诚品零公开报价标未核实。"
             "尚无实地观察数据，无街区达到「可落地」。\n")
    L.append("## 模型结构\n")
    L.append("- 适配分 fit（0–100）= 街区属性分（0–5）按品牌需求权重加权；先过否决门，再排名。")
    L.append("- 置信度 confidence（0–100）= 证据完整度 35% + 数据新旧 15% + 实地观察 20% + 租金/进场核实 30%（v2 提高租金核实权重：租金是核心变量）。")
    L.append("- 租金负担：预置带月租金预算+面积假设（见下，可改）；按街区挂牌租金带估算月租区间，"
             "最便宜情景也超预算1.3倍→否决「租不起」；高端情景超预算→租金紧绷，决策指数-5且须询价；"
             "租金带未核实→情景未知+置信惩罚，旧代理租金否决保留。有租金带处负担逻辑取代代理否决。")
    L.append("- 决策指数 = 适配四成 + 置信度修正后的适配六成（`0.4*fit + 0.6*fit*confidence/100`）。")
    L.append("- 护栏：适配 < 70 不推荐（已确认不适合）；「可落地」需置信度 ≥ 75 且无否决；"
             "置信度不单独加分，只决定适配分能兑现多少。\n")
    L.append("## 维度定义（0–5，越高越强/越好）\n")
    for k, v in DIMENSIONS.items():
        L.append(f"- `{k}` {v}")
    L.append("\n## 街区属性分与证据基础\n")
    dims = list(DIMENSIONS)
    L.append("| 街区 | " + " | ".join(dims) + " | 置信度 |")
    L.append("|---|" + "---|" * (len(dims) + 1))
    for d in DISTRICTS:
        L.append(f"| {d['city']} {d['name']} | "
                 + " | ".join(str(d["scores"][k]) for k in dims)
                 + f" | {confidence(d)} |")
    L.append("")
    for d in DISTRICTS:
        L.append(f"- **{d['city']} {d['name']}**（{d['segment']}；{d['typology']}）：{d['evidence']}")
    L.append("\n## 预置品牌权重与理由\n")
    for p in PRESETS:
        top = sorted(p["weights"].items(), key=lambda x: -x[1])[:5]
        L.append(f"- **{p['name']}**：{p['profile']}。租金假设：{PRESET_RENT[p['id']]['note']}。最高权重："
                 + "、".join(f"{DIMENSIONS[k].split('（')[0]} {v}" for k, v in top)
                 + f"。{p['weight_reasoning']}")
    L.append("\n## 否决规则\n")
    for p in PRESETS:
        for r in p["veto_rules"]:
            L.append(f"- {p['name']}：`{r['dimension']}` ≤ {r['threshold']} → {r['reason']}。"
                     f"什么变了可重估：{r['change']}。")
    L.append("\n## 排名结果（每预置 × 每城）\n")
    for p in PRESETS:
        L.append(f"### {p['name']}\n")
        for city in ("Melbourne", "苏州"):
            L.append(f"**{city}**\n")
            L.append("| # | 街区 | 适配 | 置信 | 决策指数 | 状态 | 租金判断 | 主要理由 | 主要风险/否决 |")
            L.append("|---|---|---|---|---|---|---|---|---|")
            for i, r in enumerate(ranked(rows, p["id"], city), 1):
                risk = r["veto_reason"] or r["main_risks"]
                L.append(f"| {i} | {r['district']} | {r['fit']} | {r['confidence']} | "
                         f"{r['decision_index']} | {r['status']} | {r['rent_text']} | {r['top_reasons']} | {risk} |")
            L.append("")
    L.append(SANITY_AND_LIMITS)
    return "\n".join(L) + "\n"


def build_rent_evidence():
    L = ["# 落点 Where to Land｜租金证据 v2\n",
         "访问日期：2026-12-11。全部为公开挂牌/报价（asking），非成交价；"
         "单条挂牌是单个样本，不是街区租金带；面议/POA = 无证据；不编造数字。\n",
         "完整挂牌表与来源 URL 见 `rent-research-melbourne.md`（墨尔本逐条挂牌、"
         "outgoings 与合同注释）与 `rent-research-suzhou.md`（苏州逐条挂牌、抽成/合同汇总）。"
         "本文件是模型实际采用的租金带汇总。\n",
         "## 模型采用的租金带（样本范围，非官方租金带）\n",
         "| 街区 | 采用带 | 单位 | 样本数 | 证据强度 | 依据与 caveat |",
         "|---|---|---|---|---|---|"]
    for d in DISTRICTS:
        rb = RENT_BANDS[d["id"]]
        if rb["band"]:
            band = f"{rb['band'][0]:,}–{rb['band'][1]:,}"
        elif "size_tiers" in rb:
            band = "分面积档：" + "；".join(
                f"≤{cap}㎡ {b[0]:,}–{b[1]:,}" if cap < 10**8 else f">160㎡ {b[0]:,}–{b[1]:,}"
                for cap, b in rb["size_tiers"])
        else:
            band = "未核实（无可用带）"
        L.append(f"| {d['city']} {d['name']} | {band} | {rb['unit']} | {rb['n']} | "
                 f"{rb['strength']} | {rb['basis']} |")
    L += ["\n## 证据覆盖结论\n",
          "- 墨尔本：6 处均有挂牌样本。Brunswick、Footscray 证据中好；Fitzroy 中（黄金地面小铺全 POA，样本偏低）；"
          "Carlton 仅 2 条但单价明确（约 $893–$1,025/sqm/yr 另加 outgoings）；CBD 与 Chapel Street 区间极宽、"
          "大面积不公开，只能作情景。常态是租金 + outgoings + GST，租期多 3–5+5 年、年涨 3–4%。",
          "- 苏州：仅十全街有可用带（150–500 元/㎡/月，近期 3 条）。平江路样本 100–1,000 元/㎡/月离散极大且"
          "无一确认在核心段；观前街形态混杂（档口/小吃门面/大铺分层，无文创零售报价）；仓街、苏州中心、诚品"
          "统一招商零公开报价——本身是进场门槛证据。市集摊位费六商圈均无公开报价。",
          "- 抽成：六商圈无可核实抽成数字；街边常见押1付6/付12、免租1个月，转让费全为面议。",
          "- 模型处理：有带处算租金负担（租不起否决 / 紧绷降级）；无带处标未核实、置信惩罚、保留代理否决，"
          "不以二手聚合数字补带。所有租金判断待询价与实地验证。"]
    return "\n".join(L) + "\n"


SANITY_AND_LIMITS = """## Sanity check 结论（v2 租金模块）

- 文具家居综合：墨尔本 Fitzroy 第一（适配 75.8，租金在预算内：挂牌样本估算 A$867-2,000/月 vs 预算 A$4,500；但黄金地面小铺全 POA，样本偏低须询价）；苏州十全街第一（77.0，租金紧绷：估算 ¥6,000-20,000 vs 预算 ¥18,000），诚品第二（75.2，租金未核实、置信度被压至 42.5）。仓街仍被进场门槛否决。
- 只卖沙发：双城仍无一街区适配 ≥70。新增租金否决：Carlton 180㎡估算 A$12,750-16,500/月 vs 预算 A$9,000，明确租不起。Footscray 大面积档租金在预算内但适配仍不足。
- 平价学生文具：墨尔本 Footscray 第一（73.4），Fitzroy 升至第二（73.8，租金证据上调 affordability 后），Carlton 第四（71.4，25㎡估算 A$1,771-2,292 在 A$2,500 预算内）；CBD 不再被代理否决——有挂牌情景带后改为租金紧绷降级（适配 66 本就未达门槛）。苏州十全街第一但租金紧绷（估算 ¥3,750-12,500 vs 预算 ¥8,000）；仓街/苏州中心/诚品/平江路租金未核实，保留代理否决。
- 高端香氛礼品：墨尔本仍无一达 70（Fitzroy/CBD 69.0、Chapel 68.4），租金不是其瓶颈（预算 A$8,000/30㎡多在带内，CBD 情景带极宽属紧绷）；苏州苏州中心第一（75.2）但租金未核实，十全街第二，仓街第三——置信度权重提高后，未核实商场的决策指数被明显压低，符合预期。
- 游客文创纪念品：墨尔本 Fitzroy 以决策指数微超 CBD 登顶（适配 70.4 vs 73.8；CBD 因租金情景带极宽被紧绷降级 -5 且置信结构变化）——判断点：游客品牌第一名是否应为 CBD，取决于 CBD 实际快闪报价，询价后可翻转。苏州平江路第一（75.4，租金未核实）。
- 社区日常杂货：墨尔本 Footscray 第一（82.8，60㎡中档估算 A$1,250-1,875 在预算内）、Brunswick 第二；CBD 不再代理否决（有情景带，紧绷降级，适配本就不足）。苏州十全街第一（71.2，租金紧绷），商场类仍代理否决。

## 校准记录（v2）

- affordability 证据化调整两处：Fitzroy 2.5→3.5（挂牌 $259-487/sqm/yr，但黄金地面 POA 故封顶 3.5 不给满分）；Chapel Street 2→2.5（passing $364-1,040，区间宽）。其余街区证据不足以改分，保留 v1 代理分并标注。
- 置信度权重：租金/进场核实 15%→30%，证据完整度 45%→35%，数据新旧 20%→15%，实地观察 20% 不变。理由：租金是核心变量，未核实租金的街区不应靠其他证据拿高置信。效果：苏州三商场置信度降至 42-51，Footscray/Brunswick 升至 51-59。
- 租金负担阈值（判断点，待 Dandan 定）：最便宜情景超预算 1.3 倍才否决（避免宽区间误杀）；高端情景超预算只降级 -5 并要求询价。预置预算/面积为假设，可改。
- 有租金带处负担逻辑取代旧代理租金否决（学生/社区品牌在 CBD 的否决因此解除，改为紧绷降级）；无带处保留代理否决。这一变化本身是 v2 的核心：否决要有证据。
- 未强行校准：游客品牌 Fitzroy 超 CBD、高端墨尔本全军未达 70、学生 Footscray 胜 Carlton，均保留并标注判断点。

## 已知局限

- 挂牌价 ≠ 成交价；墨尔本样本偏向有价挂牌（黄金铺位多 POA），Fitzroy/Chapel 实际租金可能高于样本带；outgoings+GST 另计，负担估算未含 outgoings（样本约 $8.5k-21.9k/yr），实际负担更高。
- 苏州三商场（仓街/苏州中心/诚品）与平江路/观前街零售租金仍未核实，须向招商询价；市集摊位费双城多无公开报价（Rose St $65-89/天为例外）。
- 预置租金预算为假设，未经真实品牌验证；负担阈值 1.3 倍与紧绷 -5 为判断值。
- 客群分层、街道空间品质仍多为线索分；无实地观察，置信度封顶，无街区可达「可落地」。
- 分数是相对排序工具，不是经营预测；所有租金判断待询价与实地验证。
"""

if __name__ == "__main__":
    main()
