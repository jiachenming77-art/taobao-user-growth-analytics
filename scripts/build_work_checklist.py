from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "taobao_user_growth_project_work_checklist.docx"


BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
LIGHT_BLUE = "E8EEF5"
LIGHT_GRAY = "F2F4F7"
PALE_YELLOW = "FFF7D6"


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=100, start=120, bottom=100, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in {"top": top, "start": start, "bottom": bottom, "end": end}.items():
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def set_table_widths(table, widths):
    table.autofit = False
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:type"), "dxa")
    tbl_w.set(qn("w:w"), str(sum(widths)))

    grid = tbl.tblGrid
    if grid is None:
        grid = OxmlElement("w:tblGrid")
        tbl.insert(0, grid)
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)

    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            cell.width = Inches(widths[idx] / 1440)
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:type"), "dxa")
            tc_w.set(qn("w:w"), str(widths[idx]))
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_font(run, name="Calibri", size=11, color=None, bold=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:ascii"), name)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), name)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    if bold is not None:
        run.bold = bold


def add_title(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run("淘宝用户增长与转化分析项目工作清单")
    set_font(run, size=22, color=BLUE, bold=True)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run("基于阿里天池淘宝用户行为公开数据 | Portfolio Project Execution Checklist")
    set_font(run, size=10, color=RGBColor(89, 89, 89))


def add_callout(doc, title, body, fill=PALE_YELLOW):
    table = doc.add_table(rows=1, cols=1)
    set_table_widths(table, [9360])
    cell = table.cell(0, 0)
    set_cell_shading(cell, fill)
    p = cell.paragraphs[0]
    r = p.add_run(title)
    set_font(r, size=11, color=DARK_BLUE, bold=True)
    p.add_run("\n")
    r = p.add_run(body)
    set_font(r, size=10)
    doc.add_paragraph()


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.style = f"Heading {level}"
    run = p.add_run(text)
    if level == 1:
        set_font(run, size=16, color=BLUE, bold=True)
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(8)
    elif level == 2:
        set_font(run, size=13, color=BLUE, bold=True)
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(6)
    else:
        set_font(run, size=12, color=DARK_BLUE, bold=True)
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Inches(0.375)
    p.paragraph_format.first_line_indent = Inches(-0.188)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.25
    r = p.add_run(text)
    set_font(r, size=10.5)


def add_checklist_table(doc, rows):
    table = doc.add_table(rows=1, cols=5)
    widths = [620, 2140, 3100, 2000, 1500]
    set_table_widths(table, widths)
    headers = ["状态", "任务", "具体要做什么", "产出物", "面试能说什么"]
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        set_cell_shading(cell, LIGHT_BLUE)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        set_font(r, size=9.5, color=DARK_BLUE, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(value)
            set_font(r, size=9.5)
    doc.add_paragraph()


def add_kv_table(doc, rows):
    table = doc.add_table(rows=0, cols=2)
    set_table_widths(table, [2500, 6860])
    for key, value in rows:
        cells = table.add_row().cells
        set_cell_shading(cells[0], LIGHT_GRAY)
        r = cells[0].paragraphs[0].add_run(key)
        set_font(r, size=10, color=DARK_BLUE, bold=True)
        r = cells[1].paragraphs[0].add_run(value)
        set_font(r, size=10)
    doc.add_paragraph()


def add_timeline_table(doc):
    rows = [
        ("第 1 天", "建项目结构、下载/放置数据、确认字段、写数据字典", "项目能跑起来，知道每个字段含义"),
        ("第 2 天", "数据清洗、时间字段转换、抽样策略、基础质量检查", "清洗脚本、质量检查表"),
        ("第 3 天", "SQL 完成整体行为指标、漏斗、时段趋势", "核心 SQL 文件和结果表"),
        ("第 4 天", "Notebook 完成用户分层、类目转化、路径分析", "分析 Notebook、图表"),
        ("第 5 天", "购买倾向模型、候选运营用户表、模型评估", "模型 Notebook、运营名单 CSV"),
        ("第 6 天", "README、项目故事线、面试话术、GitHub 整理", "可展示作品集"),
    ]
    table = doc.add_table(rows=1, cols=4)
    set_table_widths(table, [1100, 3600, 3160, 1500])
    headers = ["时间", "重点工作", "完成标准", "状态"]
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        set_cell_shading(cell, LIGHT_BLUE)
        r = cell.paragraphs[0].add_run(h)
        set_font(r, size=9.5, color=DARK_BLUE, bold=True)
    for day, work, done, status in [(a, b, c, "□ 未开始") for a, b, c in rows]:
        cells = table.add_row().cells
        for i, value in enumerate([day, work, done, status]):
            r = cells[i].paragraphs[0].add_run(value)
            set_font(r, size=9.5)
    doc.add_paragraph()


def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.25

    add_title(doc)
    add_callout(
        doc,
        "项目定位",
        "这个项目不是单纯画图，而是模拟电商增长分析师的真实工作：围绕浏览、收藏、加购、购买四类行为，发现转化流失点，识别高潜未购买用户，并输出可执行的运营策略。",
    )

    add_heading(doc, "1. 项目总览")
    add_kv_table(
        doc,
        [
            ("项目英文名", "Taobao User Conversion Funnel & High-Intent User Operation Analytics"),
            ("项目中文名", "淘宝用户行为转化漏斗与高潜用户运营分析"),
            ("数据来源", "阿里天池公开数据：淘宝用户行为数据集 UserBehavior.csv"),
            ("核心问题", "用户从浏览到购买在哪里流失？哪些人最值得运营？哪些时段、类目、路径更容易转化？"),
            ("最终产出", "SQL 查询、Python Notebook、关键图表、运营用户名单、README、面试讲解稿"),
            ("技术栈", "Python, Pandas/Polars, DuckDB/SQL, Jupyter Notebook, Matplotlib/Seaborn, GitHub"),
        ],
    )

    add_heading(doc, "2. 项目目录清单")
    add_bullet(doc, "data/raw：原始数据。大文件不提交 GitHub，只在 README 写下载方式。")
    add_bullet(doc, "data/processed：清洗后的样本数据、聚合结果、模型候选名单。")
    add_bullet(doc, "sql：核心 SQL，包括基础指标、漏斗、分层、时段分析。")
    add_bullet(doc, "notebooks：可复现分析过程，从探索到建模分阶段完成。")
    add_bullet(doc, "reports/figures：README 和面试展示会用到的图表。")
    add_bullet(doc, "docs：项目工作清单、数据字典、面试问答稿。")

    add_heading(doc, "3. 六天执行节奏")
    add_timeline_table(doc)

    add_heading(doc, "4. 分阶段工作清单")
    add_heading(doc, "阶段 A：项目搭建与数据理解", 2)
    add_checklist_table(
        doc,
        [
            ("□", "创建项目结构", "建立 data、sql、notebooks、reports、docs、src 文件夹，并写 .gitignore。", "标准项目骨架", "我按真实项目结构组织代码和结果，方便复现。"),
            ("□", "放置原始数据", "将 UserBehavior.csv 放入 data/raw，不上传 GitHub。", "本地原始数据", "我知道大数据文件不能直接提交仓库。"),
            ("□", "字段理解", "确认 user_id、item_id、category_id、behavior_type、timestamp 的含义。", "数据字典", "我先理解业务字段，再开始分析。"),
            ("□", "抽样策略", "数据太大时，用 DuckDB 读取全量或抽样 10%-20% 做本地分析。", "抽样说明", "我能处理大文件，不会盲目用 pandas 全量读爆内存。"),
        ],
    )

    add_heading(doc, "阶段 B：数据清洗与质量检查", 2)
    add_checklist_table(
        doc,
        [
            ("□", "时间转换", "把 Unix timestamp 转为 datetime，并提取日期、小时、星期。", "clean_events 表", "我把原始日志转成可分析的时间维度。"),
            ("□", "行为值检查", "检查 behavior_type 是否只包含 pv、fav、cart、buy。", "质量检查结果", "我会先验证数据可信度。"),
            ("□", "重复与缺失", "检查缺失值、重复记录、异常时间范围。", "data_quality.md", "我不会直接拿脏数据下结论。"),
            ("□", "构建分析宽表", "按用户、商品、类目、日期聚合行为次数。", "user_features / item_features", "我能把日志数据加工成分析特征。"),
        ],
    )

    add_heading(doc, "阶段 C：核心业务分析", 2)
    add_checklist_table(
        doc,
        [
            ("□", "基础指标", "计算 PV、UV、购买用户数、购买次数、人均行为次数。", "overview_metrics.csv", "我建立了电商用户行为的基础指标盘。"),
            ("□", "转化漏斗", "计算浏览到收藏、加购、购买的转化率，找最大流失点。", "funnel_chart.png", "我能用漏斗定位增长问题。"),
            ("□", "时段分析", "按小时和日期看流量、购买、转化率变化。", "hourly_trend.png", "我发现运营不能只看流量，还要看转化效率。"),
            ("□", "类目分析", "找高流量低转化、高转化低流量类目。", "category_matrix.csv", "我能给类目运营提出优先级。"),
        ],
    )

    add_heading(doc, "阶段 D：用户分层与运营策略", 2)
    add_checklist_table(
        doc,
        [
            ("□", "用户行为特征", "统计每个用户的 pv、fav、cart、buy、活跃天数、最近活跃时间。", "user_features.csv", "我会把用户行为转成可解释特征。"),
            ("□", "用户分群", "划分高价值用户、高潜用户、犹豫用户、低活跃用户。", "user_segments.csv", "我能把分析结果转成运营人群。"),
            ("□", "高潜名单", "筛选加购/收藏多但未购买的用户。", "operation_candidates.csv", "我能输出业务团队可以直接使用的名单。"),
            ("□", "策略建议", "为不同用户群设计召回、促购、复购策略。", "strategy_summary.md", "我能从数据走到业务动作。"),
        ],
    )

    add_heading(doc, "阶段 E：购买倾向预测", 2)
    add_checklist_table(
        doc,
        [
            ("□", "定义标签", "用前几天行为预测后一天是否购买，避免用未来数据作弊。", "model_dataset.csv", "我理解时间切分和标签泄漏风险。"),
            ("□", "特征工程", "构造浏览次数、加购次数、收藏次数、活跃小时、最近行为间隔等特征。", "feature_table", "我能做有业务含义的特征。"),
            ("□", "训练模型", "使用逻辑回归或随机森林预测购买概率。", "model_notebook.ipynb", "模型服务于运营排序，不是为了炫技。"),
            ("□", "评估模型", "输出 AUC、Precision、Recall、Top Decile Lift。", "model_metrics.csv", "我会用业务可解释指标评估模型。"),
        ],
    )

    add_heading(doc, "阶段 F：作品集整理与面试准备", 2)
    add_checklist_table(
        doc,
        [
            ("□", "README", "写清背景、问题、方法、结论、图表、运行方式。", "README.md", "面试官不用跑代码也能看懂项目价值。"),
            ("□", "图表整理", "保留 5-7 张最有说服力的图。", "reports/figures", "我知道展示要突出洞察，不堆图。"),
            ("□", "面试话术", "准备 2 分钟项目介绍和 8 个常见追问。", "interview_qa.md", "我能把项目讲成人话。"),
            ("□", "GitHub", "提交代码、排除大文件、整理仓库首页。", "GitHub repo", "我的项目可复现、结构清楚。"),
        ],
    )

    add_heading(doc, "5. 面试讲法预设")
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.25
    r = p.add_run(
        "这个项目我会这样介绍：我基于阿里天池公开的淘宝用户行为日志，围绕浏览、收藏、加购、购买四类行为，搭建了一个用户转化分析项目。"
        "我先做数据清洗和质量检查，然后用 SQL/Python 构建基础指标和转化漏斗，进一步分析不同时段、类目和用户群的转化差异。"
        "最后我识别出高潜未购买用户，并尝试用购买倾向模型对运营优先级进行排序。这个项目的重点不是单纯做可视化，而是把数据分析结果转化为电商增长运营可以执行的动作。"
    )
    set_font(r, size=10.5)

    add_heading(doc, "6. 必须避免的坑")
    add_bullet(doc, "不要说这是当前淘宝最新业务数据。它是公开历史数据，只能用于方法展示。")
    add_bullet(doc, "不要承诺 GMV、利润、优惠券 ROI，因为原始数据没有价格字段。")
    add_bullet(doc, "不要把原始大 CSV 提交到 GitHub，否则仓库容易卡住或推送失败。")
    add_bullet(doc, "不要只画图不下结论。每张图后面都要回答：发现了什么、为什么重要、建议做什么。")
    add_bullet(doc, "不要让模型显得玄乎。购买预测的重点是运营排序和人群优先级，不是追求复杂算法。")

    add_heading(doc, "7. 完成标准")
    add_checklist_table(
        doc,
        [
            ("□", "项目能复现", "别人按 README 可以理解数据来源、运行顺序和主要结果。", "README + notebooks", "体现工程化和交付意识。"),
            ("□", "结论可信", "每个结论都有 SQL/Notebook/图表支撑。", "analysis outputs", "体现证据意识。"),
            ("□", "业务闭环", "从问题、指标、分析、策略到候选名单完整闭环。", "final summary", "体现拿来就能用。"),
            ("□", "能讲清楚", "准备项目背景、方法、结果、限制和改进方向。", "interview_qa.md", "体现面试表达能力。"),
        ],
    )

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("Taobao User Growth Analytics | Work Checklist")
    set_font(run, size=9, color=RGBColor(117, 117, 117))

    doc.save(OUT)


if __name__ == "__main__":
    build()
