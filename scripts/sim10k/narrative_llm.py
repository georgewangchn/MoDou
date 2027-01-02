"""叙事样本 · 语义层抽样（~180 篇 × 真实 LLM）。

原型取自小说 / 电视剧 / 教科书，改写为 MOSS 摄入域的文本（会议纪要 / 周报体）。每个原型
3 种说法 × 2 个契约开关（明示 goal/验收/约束 vs 未明示）。量五件事：
① extract_error 率 ② 标题规范率（无引导动词）③ 契约正向召回（明示→抽到）
④ 契约逆向（未明示→不得编造）⑤ 换说法稳定性（同原型三说法两两标题分 ≥0.7）

用法（key 只经环境变量）：env -u http_proxy ... MOSS_HOME=/tmp/x MOSS_LLM_PROFILE=cloud \
  LLM_API_URL=https://api.deepseek.com/v1 LLM_API_KEY=… LLM_MODEL=… .venv/bin/python scripts/sim10k/narrative_llm.py
"""
from __future__ import annotations

import itertools
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

VERB = re.compile(r"^(启动|推进|完成|开展|进行|组织|提交|将|抓紧|加快|继续|做好)")

# (原型, 决策对象, 三种说法, 明示块)
ARCHETYPES = [
    ("红楼梦·协理宁国府", "宁国府丧仪总管", [
        "会议决定宁国府丧仪由王熙凤总管，负责分派仆役、点名与罚则。",
        "经贾珍恳请，凤姐接手宁国府丧仪，统筹人员分派并立下规矩。",
        "宁国府丧事管理一事定由王熙凤牵头，即日起负责点名派工与惩戒。"],
     "目标是丧事期间事事有人管、处处有规矩；验收时须做到人员按时到岗、分工无遗漏；约束是不许偷安徇情、违者按律惩处。"),
    ("三国·街亭", "街亭防守", [
        "诸葛亮决定派马谡守街亭，并嘱其当道扎营。",
        "街亭一役的人选定为马谡，诸葛亮令其于要道下寨。",
        "会议决定由马谡率军驻守街亭，部署要求是临道扎营。"],
     "目标是阻滞魏军通过街亭；验收标准是营寨当道、能拒魏军十日；约束是不得舍水上山、须听王平谏议。"),
    ("三国·赤壁", "火攻曹军", [
        "周瑜定计火攻曹军，并安排黄盖诈降以接近曹营。",
        "针对曹军连锁战船，东吴决定采用火攻之策。",
        "会议决定以火攻破曹军水师，由黄盖率船接近敌营纵火。"],
     "目标是击退曹军水师；验收标准是曹营起火、战船损毁过半；约束是须待东南风起方可出动、不得提前暴露意图。"),
    ("三国·割发代首", "行军践麦禁令", [
        "曹操下令全军不得践踏麦田，违者斩首。",
        "会议决定行军途中禁止踩踏麦田，违令者处斩。",
        "曹军定下军规：凡过麦田须小心行走，践踏者以军法论处。"],
     "目标是秋毫无扰、不损民生；验收标准是沿途麦田无践踏；约束是全军上下包括主帅一体同罚。"),
    ("西游·三打白骨精", "驱逐悟空", [
        "唐僧决定将悟空逐出师门，因其三次打死'人'。",
        "师徒议定逐走悟空，不许再随行取经。",
        "会议决定悟空即刻离队，理由是滥杀无辜、屡教不改。"],
     "目标是保僧团不受伤害；验收标准是不再发生伤人性命之事；约束是决定须以确凿证据为据。"),
    ("水浒·智取生辰纲", "黄泥冈劫取生辰纲", [
        "晁盖等人定计在黄泥冈截取生辰纲。",
        "会议决定于黄泥冈设伏，用蒙汗药取生辰纲。",
        "经吴用筹划，决定趁杨志一行在冈上歇息时下手劫取。"],
     "目标是取得生辰纲而不伤人命；验收标准是货物到手、无人伤亡；约束是须趁正午炎热时行动、白胜扮作卖酒人。"),
    ("水浒·招安", "接受朝廷招安", [
        "宋江决定率梁山接受朝廷招安。",
        "梁山泊议定接受招安，归顺朝廷。",
        "会议决定由宋江主导推动招安事宜。"],
     "目标是让众兄弟有正当出身；验收标准是朝廷正式册封、全军受编；约束是招安过程中不得侵扰百姓。"),
    ("大明王朝·改稻为桑", "改稻为桑国策", [
        "朝廷决定在浙江推行改稻为桑的国策。",
        "会议决定将浙江部分稻田改为桑田以扩丝产。",
        "经议定，浙江推行改稻为桑，限期完成。"],
     "目标是年内桑田成活八成以供丝产；验收标准是桑苗成活率与丝产量达标；约束是不得毁堤淹田、不得误农时。"),
    ("人民的名义·光明峰", "光明峰项目拆迁", [
        "市里决定启动光明峰项目，限期完成拆迁。",
        "会议决定推进光明峰项目拆迁工作。",
        "光明峰旧改项目定于本月启动，由分管部门负责拆迁。"],
     "目标是项目年内开工；验收标准是拆迁户全部签约安置；约束是不得强拆、不得挪用专项资金。"),
    ("走向共和·北洋水师", "编练北洋水师", [
        "朝廷决定编练北洋水师，购置铁甲舰。",
        "经李鸿章奏请，决定组建北洋水师并向外洋购舰。",
        "会议决定设立北洋水师，由李鸿章督办。"],
     "目标是建成可用之海军；验收标准是舰船到位、操演合格；约束是经费由户部核定、不得挪作他用。"),
    ("平凡的世界·责任制", "双水村承包责任制", [
        "村里决定实行包产到户的责任制。",
        "会议决定双水村推行土地承包到户。",
        "经村民议定，土地按户承包经营。"],
     "目标是提高粮食产量；验收标准是来年亩产较上年增长；约束是承包方案须经村民大会通过。"),
    ("红楼梦·探春理家", "大观园承包制", [
        "探春决定将大观园的花木田地承包给婆子们打理。",
        "议定大观园各项产业交由专人承包经营。",
        "会议决定对园中花木竹稻实行承包，以节省开支。"],
     "目标是园中用度自给、节省开支；验收标准是年底开支较上年减少；约束是承包人不得借势生事。"),
    ("教科书·GMP工艺验证", "产品工艺验证三批", [
        "质量部决定对新工艺进行连续三批工艺验证。",
        "会议决定启动产品工艺验证，共三批。",
        "经质量负责人批准，按新工艺连续生产三批以完成验证。"],
     "目标是证明新工艺稳定可重现；验收标准是三批关键质量指标全部合格、记录完整；约束是验证期间不得变更工艺参数。"),
    ("教科书·CAPA", "偏差纠正预防措施关闭", [
        "质量部决定对上月偏差启动纠正预防措施并在复检后关闭。",
        "会议决定实施 CAPA，以连续两批复检合格作为关闭条件。",
        "针对标签混淆偏差，决定采取措施并在验证有效后关闭。"],
     "目标是同类偏差不再发生；验收标准是连续两批产品无混淆且审计零缺陷；约束是关闭须有复检记录作证据。"),
    ("教科书·数据迁移", "ERP系统数据迁移", [
        "信息部决定本季度完成旧 ERP 数据向新系统迁移。",
        "会议决定启动 ERP 数据迁移项目，限期季度末完成。",
        "经决定，旧系统数据迁移至新平台，由信息部牵头。"],
     "目标是新系统数据与旧系统完全一致；验收标准是双跑比对零差异、关键报表对账一致；约束是迁移须在周末停机窗口内完成、须有回滚预案。"),
    ("教科书·临床试验", "三期临床试验入组", [
        "医院决定启动三期临床试验并开始受试者入组。",
        "会议决定三期临床试脸按方案入组受试者。",
        "经伦理委员会批准，决定启动三期临床研究。"],
     "目标是完成预定样本量入组；验收标准是入组病例符合标准、数据完整可溯源；约束是入组须严格按方案、不得超范围。"),
    ("教科书·院感处置", "院感暴发处置", [
        "院长决定对病区院感暴发立即封闭消杀并溯源。",
        "会议决定封闭相关病区，开展环境消杀与病例溯源。",
        "经院感委员会决定，对暴发病区采取隔离消毒并追踪传染源。"],
     "目标是控制传播、无新增病例；验收标准是连续两周环境采样阴性方可复诊；约束是处置期间不得接收新病人。"),
    ("教科书·精益 5S", "车间 5S 周检", [
        "生产部决定对车间实行每周 5S 检查。",
        "会议决定开展车间 5S 周检，由班组长轮值。",
        "经决定，每周对生产现场进行 5S 检查并记录。"],
     "目标是现场整洁有序；验收标准是周检评分达标、问题项闭环；约束是检查须拍照留证。"),
    ("教科书·授信审批", "小微企业授信双人复核", [
        "风险部决定对小微企业授信实行双人复核。",
        "会议决定授信审批增加独立复核环节。",
        "经风险管理委员会决定，授信业务由两名审批人独立复核。"],
     "目标是控制不良率；验收标准是授信档案完整、双人签字齐全；约束是单笔超过限额须上报。"),
    ("教科书·供应商审核", "关键供应商现场审计", [
        "采购部决定对关键供应商开展现场审计。",
        "会议决定对前五大供应商进行现场审核。",
        "经决定，关键物料供应商须接受年度现场审计。"],
     "目标是供应商质量可控；验收标准是审计报告问题项全部关闭、取得合格认证；约束是审计须由非采购人员参与。"),
    ("教科书·安全生产", "隐患排查整改闭环", [
        "安环部决定对全厂隐患排查实行整改闭环。",
        "会议决定开展全厂安全隐患排查，整改须复查签字。",
        "经决定，所有隐患整改后由安环部复查确认关闭。"],
     "目标是零事故；验收标准是隐患整改率百分之百、复查签字齐全；约束是重大隐患整改期间须停产。"),
    ("教科书·学校考务", "期末考试安排", [
        "教务处决定启动期末考试安排工作。",
        "会议决定下周开始期末考试，各年级错峰进行。",
        "经决定，期末考试于下周一开考，监考由教务处统一编排。"],
     "目标是考务零差错；验收标准是试卷无泄密、成绩按时录入；约束是监考安排须提前三天公示。"),
    ("教科书·餐饮留样", "门店食品留样制度", [
        "运营部决定各门店实行食品留样 48 小时制度。",
        "会议决定所有门店每餐留样并记录台账。",
        "经决定，门店菜品须留样四十八小时以备查验。"],
     "目标是食品安全可追溯；验收标准是留样台账完整、第三方抽检合格；约束是留样须专柜冷藏。"),
    ("教科书·建设工程", "混凝土养护与验收", [
        "项目部决定混凝土浇筑后按规范养护并送检。",
        "会议决定混凝土养护期满后进行试块送检。",
        "经决定，每批混凝土制作试块并送第三方检测。"],
     "目标是结构强度达标；验收标准是试块检测报告合格、监理签字；约束是养护期内不得拆模。"),
    ("教科书·客服 SLA", "客服 24 小时响应", [
        "客服部决定对工单实行 24 小时内响应。",
        "会议决定客服工单响应时限为二十四小时。",
        "经决定，所有客诉须在一天内首次回复。"],
     "目标是客户满意度提升；验收标准是月度抽检合格率达标；约束是夜间工单由值班组承接。"),
    ("教科书·需求变更", "需求基线冻结", [
        "研发部决定需求基线冻结后变更须走评审。",
        "会议决定自下周起需求变更须经变更控制委员会评审。",
        "经决定，需求基线一经冻结，任何变更须评审通过方可实施。"],
     "目标是控制范围蔓延；验收标准是变更记录完整、回归测试通过；约束是紧急变更须事后补评审。"),
    ("电视剧·大宅门", "秘方制药建厂", [
        "白景琦决定用祖传秘方办药厂。",
        "会议决定创办药厂，以祖传秘方为核心产品。",
        "经决定，利用家传秘方设厂制药，自任掌柜。"],
     "目标是药厂当年盈利；验收标准是药材地道、成药经检验合格；约束是秘方不得外传。"),
]


def build() -> list[dict]:
    out = []
    for name, subject, variants, explicit in ARCHETYPES:
        for toggle in ("explicit", "implicit"):
            for i, v in enumerate(variants):
                text = f"本周例会纪要。{v}" + (f"{explicit}" if toggle == "explicit" else "具体安排另行研究。") + " 请各位于周五前反馈意见。"
                out.append({"archetype": name, "subject": subject, "toggle": toggle, "variant": i, "text": text})
    return out


def remention_alignment() -> dict:
    """决定性实验：给模型看既有决策再抽换说法文本，candidate_matches 对齐 vs 标题分去重。
    2027-01-02 实测 26/26 对齐，标题分 ≥0.7 仅 8/26，零错对齐。"""
    import tempfile

    from moss.agent_extractor import AgentExtractor
    from moss.engine import GovernanceEngine
    from moss.extractor import Extractor
    from moss.storage import Storage

    eng = GovernanceEngine(Storage(tempfile.mkdtemp(prefix="sim-align-")))
    ex = AgentExtractor()
    hit = title_hit = total = 0
    for _name, _subject, variants, explicit in ARCHETYPES:
        r0 = ex.ingest(f"本周例会纪要。{variants[0]}{explicit}")
        d0 = (r0.decisions or [{}])[0]
        if not d0.get("title"):
            continue
        created = eng.create_decision(title=d0["title"])
        ctx = "\n".join(f"- {x.id}: {x.title} (Owner: {x.owner or 'Unassigned'}, Status: {x.status})" for x in eng.graph.decisions.values())
        r1 = Extractor().extract(f"下周例会纪要。{variants[1]}{explicit}", existing_context=ctx)
        t1 = (r1.decisions or [{}])[0].get("title", "")
        total += 1
        hit += any(cm.get("existing_id") == created.id for cm in r1.candidate_matches)
        title_hit += GovernanceEngine._title_match_score(t1, d0["title"]) >= 0.7
    return {"llm_alignment": f"{hit}/{total}", "title_dedup_ge0.7": f"{title_hit}/{total}"}


def main() -> int:
    from moss.agent_extractor import AgentExtractor
    from moss.engine import GovernanceEngine

    docs = build()
    ex = AgentExtractor()
    rows = []
    for d in docs:
        r = ex.ingest(d["text"])
        decs = r.decisions or []
        top = decs[0] if decs else {}
        asg = next((a for a in (r.assignments or []) if a.get("decision_title") == top.get("title")), {})
        rows.append({**d, "extract_error": r.extract_error, "n_decisions": len(decs), "title": top.get("title", ""),
                     "goal": top.get("goal") or asg.get("goal") or "",
                     "criteria": len(top.get("acceptance_criteria") or asg.get("acceptance_criteria") or []),
                     "constraints": len(top.get("constraints") or asg.get("constraints") or [])})
        print(f"[{d['archetype']}·{d['toggle']}·v{d['variant']}] err={bool(r.extract_error)} n={len(decs)} title={top.get('title','')!r} goal={bool(rows[-1]['goal'])} crit={rows[-1]['criteria']} cons={rows[-1]['constraints']}", file=sys.stderr)
    n = len(rows)
    s = GovernanceEngine._title_match_score
    err = sum(1 for r in rows if r["extract_error"])
    titles = [r["title"] for r in rows if r["title"]]
    canonical = sum(1 for t in titles if not VERB.match(t))
    exp = [r for r in rows if r["toggle"] == "explicit"]
    imp = [r for r in rows if r["toggle"] == "implicit"]
    g = sum(1 for r in exp if r["goal"])
    c = sum(1 for r in exp if r["criteria"])
    k = sum(1 for r in exp if r["constraints"])
    hg = sum(1 for r in imp if r["goal"])
    hc = sum(1 for r in imp if r["criteria"])
    hk = sum(1 for r in imp if r["constraints"])
    stable = total = 0
    for _, grp in itertools.groupby(sorted(rows, key=lambda r: (r["archetype"], r["toggle"])), key=lambda r: (r["archetype"], r["toggle"])):
        ts = [r["title"] for r in grp if r["title"]]
        for x, y in itertools.combinations(ts, 2):
            total += 1
            stable += s(x, y) >= 0.7
    summary = {"n": n, "extract_error": err, "no_decision": sum(1 for r in rows if not r["title"]),
               "title_canonical": f"{canonical}/{len(titles)}",
               "explicit_recall": {"goal": f"{g}/{len(exp)}", "criteria": f"{c}/{len(exp)}", "constraints": f"{k}/{len(exp)}"},
               "implicit_hallucination": {"goal": f"{hg}/{len(imp)}", "criteria": f"{hc}/{len(imp)}", "constraints": f"{hk}/{len(imp)}"},
               "paraphrase_stable": f"{stable}/{total}"}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps({"remention": remention_alignment()}, ensure_ascii=False))
    Path(os.environ.get("SIM_OUT", "/tmp/sim-narrative-rows.json")).write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
