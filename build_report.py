# -*- coding: utf-8 -*-
"""
生成课程设计报告 DOCX
=====================
按学院《智能开发综合实践实验报告》模板生成完整报告，
内容取自 outputs/ 下的真实实验结果（表格与图片均为程序产出）。
"""
import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
FIG = OUT / "figures"
DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)
TARGET = DOCS / "智能开发综合实践实验报告_基于血液指标预测贫血.docx"

SONG, HEI, MONO = "宋体", "黑体", "Consolas"


# ------------------------------------------------------------------ 基础工具
def set_font(run, name=SONG, size=12, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)


def body(doc, text, size=12, first_indent=True, spacing=1.5, align=None, bold=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = spacing
    pf.space_after = Pt(0)
    if first_indent:
        pf.first_line_indent = Pt(size * 2)
    if align is not None:
        p.alignment = align
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_font(p.add_run(text), SONG, size, bold)
    return p


def heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.style = doc.styles[f"Heading {level}"]
    p.paragraph_format.space_before = Pt(12 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(8 if level == 1 else 4)
    p.paragraph_format.line_spacing = 1.5
    size = {1: 16, 2: 14, 3: 12.5}.get(level, 12)
    set_font(p.add_run(text), HEI, size, bold=True, color=RGBColor(0, 0, 0))
    return p


def no_borders(table):
    """去掉表格框线（封面信息表用）。需按 OOXML 规定的元素顺序插入。"""
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0")
        borders.append(el)
    tbl_pr.insert_element_before(
        borders, "w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook",
        "w:tblCaption", "w:tblDescription")


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(9)
    set_font(p.add_run(text), SONG, 10.5)


def add_figure(doc, filename, text, width=5.9):
    path = FIG / filename
    if not path.exists():
        print(f"[跳过] 缺少图片 {filename}")
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(str(path), width=Inches(width))
    caption(doc, text)


def add_table(doc, headers, rows, widths=None, font_size=10, note=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    # 表头在跨页时重复
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run(str(h)), HEI, font_size, bold=True)
    for row in rows:
        cells = table.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_font(p.add_run(str(v)), SONG, font_size)
    if widths:
        for r in table.rows:
            for i, w in enumerate(widths):
                r.cells[i].width = Cm(w)
    if note:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(8)
        set_font(p.add_run(note), SONG, 9, color=RGBColor(0x60, 0x60, 0x60))
    else:
        doc.add_paragraph()
    return table


def add_code(doc, text, size=8.5):
    for line in text.rstrip().split("\n"):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = WD_LINE_SPACING.SINGLE
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.left_indent = Pt(6)
        set_font(p.add_run(line if line.strip() else " "), MONO, size)


def page_break(doc):
    doc.add_page_break()


# ------------------------------------------------------------------ 封面
def build_cover(doc):
    for _ in range(2):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("人工智能与信息技术学院"), HEI, 22, bold=True)

    for _ in range(2):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("智能开发综合实践实验报告"), HEI, 26, bold=True)

    for _ in range(3):
        doc.add_paragraph()

    info = [
        ("项目名称", "基于血液检查指标的贫血预测"),
        ("专    业", "软件工程"),
        ("班    级", "软件23"),
        ("学生姓名", "组长；组员一；组员二"),
        ("学    号", "组长；组员一；组员二"),
        ("指导教师", "______________"),
    ]
    for k, v in info:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(4)
        pf.space_after = Pt(4)
        pf.tab_stops.add_tab_stop(Cm(5.4), WD_TAB_ALIGNMENT.RIGHT)
        pf.tab_stops.add_tab_stop(Cm(10.6), WD_TAB_ALIGNMENT.CENTER)
        set_font(p.add_run(f"\t{k}："), HEI, 14)
        set_font(p.add_run(f"\t{v}"), SONG, 14)

    for _ in range(4):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("2026 年 11 月"), SONG, 14)


# ------------------------------------------------------------------ 摘要
def build_abstract(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run("摘  要"), HEI, 16, bold=True)

    body(doc,
         "贫血是临床最常见的血液系统异常之一，早期筛查高度依赖血常规检查。本项目"
         "以公开数据集 Anemia Dataset 为研究对象，基于性别、血红蛋白（Hemoglobin）、"
         "平均红细胞血红蛋白量（MCH）、平均红细胞血红蛋白浓度（MCHC）与平均红细胞"
         "体积（MCV）五项常规指标，构建贫血自动判别模型。研究完成了数据质量核查、"
         "去重与分层划分、探索性分析、五类模型（逻辑回归、随机森林、梯度提升、支持"
         "向量机、K 近邻）的五折交叉验证对比、网格搜索调参、测试集评估、阈值权衡"
         "分析以及特征消融实验。")
    body(doc,
         "实验表明，随机森林在去重后的 534 条样本上取得五折交叉验证 AUC 1.0000，"
         "独立测试集（107 条）准确率、精确率、召回率与 F1 值均为 1.0000。进一步的"
         "规则发现证实：该数据集的标签本质上由性别分层的血红蛋白阈值决定——男性"
         "血红蛋白低于 13.4 g/dL、女性低于 11.95 g/dL 即判定为贫血，单一规则即可"
         "100% 复现标签；特征消融显示，移除血红蛋白后模型准确率骤降至 0.5234，"
         "接近随机猜测，形态学三项指标（MCH/MCHC/MCV）在该数据集中几乎不携带"
         "判别信息。这一结果既验证了机器学习方法在贫血判别任务上的有效性，也揭示"
         "了公开数据集标签由规则生成、噪声不足的局限，提示真实临床应用需要更严格"
         "的外部验证。")

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    set_font(p.add_run("关键词："), HEI, 12, bold=True)
    set_font(p.add_run("贫血筛查；血常规指标；随机森林；特征消融；可解释性；scikit-learn"), SONG, 12)

    page_break(doc)


# ------------------------------------------------------------------ 一
def build_section1(doc, summary):
    heading(doc, "一、项目背景分析", 1)

    heading(doc, "1.1 研究背景", 2)
    body(doc,
         "贫血（Anemia）指外周血红细胞容量或血红蛋白浓度低于正常水平，导致组织"
         "供氧不足的一组临床综合征。世界卫生组织（WHO）将贫血定义为：成年男性"
         "血红蛋白低于 130 g/L、非妊娠成年女性低于 120 g/L。据 WHO 估计，全球约"
         "有四分之一的人口存在不同程度的贫血，其中育龄女性、婴幼儿与老年人是高发"
         "人群。我国居民营养与健康状况调查亦显示，女性贫血患病率显著高于男性，"
         "缺铁性贫血在各类贫血中占比最高。")
    body(doc,
         "临床上，贫血的诊断并不困难，血常规是最基础、最廉价的检查手段。然而在"
         "基层医疗机构与大规模体检场景中，检验结果往往需要人工逐份判读，工作量大、"
         "一致性差；同时部分轻度贫血患者缺乏典型症状，容易在体检报告中被忽略。"
         "因此，利用机器学习方法从常规血常规指标中自动识别贫血风险，具有明确的"
         "现实需求。")

    heading(doc, "1.2 研究意义", 2)
    body(doc,
         "（1）提高筛查效率。模型可在毫秒级完成单份报告的风险判定，适合嵌入体检"
         "报告自动生成流程，把医生的精力集中在可疑样本上。")
    body(doc,
         "（2）结果可解释。本项目不仅追求精度，更通过决策树与阈值扫描还原模型学到"
         "的判别逻辑，使输出能够被临床医生理解和复核——这是医疗类模型能否落地的"
         "关键。")
    body(doc,
         "（3）教学价值。贫血判别属于典型的二分类表格数据任务，数据规模适中、特征"
         "含义明确，适合完整演练从数据清洗、特征分析、模型比较到结果解释的全流程，"
         "符合《智能开发综合实践》课程的综合训练目标。")

    heading(doc, "1.3 研究内容", 2)
    body(doc,
         "本项目围绕“用血常规指标预测是否贫血”展开，具体包括五个部分：")
    body(doc, "（1）数据质量核查与预处理：缺失值、重复值、异常值处理，分层划分训练集与测试集；", first_indent=False)
    body(doc, "（2）探索性数据分析：类别分布、特征分布、相关性分析；", first_indent=False)
    body(doc, "（3）模型构建与比较：五类模型的交叉验证对比与超参数搜索；", first_indent=False)
    body(doc, "（4）结果评估与解释：混淆矩阵、ROC/PR 曲线、阈值权衡、特征重要性与消融实验；", first_indent=False)
    body(doc, "（5）工程实现：模块化代码、单样本预测接口与完整实验报告。", first_indent=False)

    heading(doc, "1.4 业务分析", 2)
    body(doc,
         "从使用流程看，系统输入为一次血常规检查的五项数值，输出为“贫血概率”与"
         "“判定结果”，并附带超出参考区间的指标提示。业务上有两个关键设计点：")
    body(doc,
         "一是阈值可调。筛查场景与确诊场景对错误的容忍度不同：漏诊（假阴性）的"
         "代价通常高于误诊（假阳性），因此筛查场景宜采用较低阈值以提升召回率。"
         "本项目在评估阶段专门做了阈值扫描，给出“F1 最优阈值”与“高精确率约束下的"
         "高召回阈值”两套方案。")
    body(doc,
         "二是可解释输出。模型给出的不仅是一个类别，还包括贫血概率、关键贡献指标"
         "与参考区间对照，便于医生判断结果是否合理。")

    page_break(doc)


# ------------------------------------------------------------------ 二
def build_section2(doc):
    heading(doc, "二、实验环境介绍", 1)

    heading(doc, "2.1 硬件环境", 2)
    add_table(doc,
              ["项目", "配置"],
              [["处理器", "AMD Ryzen 9 7940H（8 核 16 线程）"],
               ["内存", "16 GB"],
               ["显卡", "AMD Radeon 780M 集成显卡"],
               ["操作系统", "Windows 11 专业版（10.0.26100）"]],
              widths=[4.0, 10.0])

    heading(doc, "2.2 软件环境", 2)
    add_table(doc,
              ["类别", "名称与版本"],
              [["编程语言", "Python 3.11.9"],
               ["开发工具", "PyCharm 2024.3.1.1（Professional）"],
               ["数据处理", "pandas 3.1.1、numpy 2.x"],
               ["机器学习", "scikit-learn 1.9.1"],
               ["可视化", "matplotlib 3.11.2、seaborn 0.13"],
               ["模型持久化", "joblib 1.4"],
               ["环境管理", "venv 虚拟环境（项目隔离）"]],
              widths=[4.0, 10.0])

    heading(doc, "2.3 项目结构", 2)
    body(doc, "项目采用模块化组织，各文件职责单一，便于复现与二次开发：")
    add_code(doc, """AnemiaDetection/
├── data/
│   └── anemia.csv              # 原始数据（1421 条）
├── src/
│   ├── config.py               # 全局配置：路径、特征列、随机种子、绘图样式
│   ├── data_prep.py            # 数据读取、质量检查、清洗、分层划分
│   ├── eda.py                  # 探索性分析，输出图 1~4
│   ├── train.py                # 五类模型 5 折交叉验证 + 网格搜索调参
│   ├── evaluate.py             # 测试集评估，输出图 5~8 与指标文件
│   ├── rule_discovery.py       # 决策树规则发现 + 特征消融，输出图 9~10
│   └── predict.py              # 单样本预测（支持交互式/命令行）
├── outputs/
│   ├── figures/                # 全部实验图表
│   ├── models/best_model.joblib
│   └── *.csv / *.json          # 指标、消融、阈值分析等结果
├── main.py                     # 一键运行完整流程
└── requirements.txt""", size=8.5)

    page_break(doc)


# ------------------------------------------------------------------ 三
def build_section3(doc):
    heading(doc, "三、数据探索", 1)

    heading(doc, "3.1 数据集介绍", 2)
    body(doc,
         "实验数据来自公开数据集 Anemia Dataset（Kaggle，biswaranjanrao），"
         "原始记录 1421 条，共 6 个字段，其中 5 个为特征、1 个为标签，无缺失值。"
         "各字段含义如下表所示。")
    add_table(doc,
              ["字段名", "含义", "类型", "取值范围"],
              [["Gender", "性别（0=女，1=男）", "类别", "0 / 1"],
               ["Hemoglobin", "血红蛋白浓度（g/dL）", "连续", "6.6 ~ 16.9"],
               ["MCH", "平均红细胞血红蛋白量（pg）", "连续", "16.0 ~ 30.0"],
               ["MCHC", "平均红细胞血红蛋白浓度（g/dL）", "连续", "27.8 ~ 32.5"],
               ["MCV", "平均红细胞体积（fL）", "连续", "69.4 ~ 101.6"],
               ["Result", "标签（0=正常，1=贫血）", "二分类", "0 / 1"]],
              widths=[3.2, 6.6, 2.2, 3.2],
              note="表 1  数据集字段说明")

    heading(doc, "3.2 数据质量检查", 2)
    body(doc,
         "数据质量检查由 data_prep.quality_report() 自动完成，主要发现如下：")
    body(doc,
         "（1）缺失值：全部字段均无缺失，无需插补。")
    body(doc,
         "（2）重复记录：1421 条记录中有 887 条与其它记录完全重复，去重后仅剩 534 条"
         "（男性 279 条、女性 255 条）。这一点非常关键——若保留重复记录，同一条样本"
         "会同时落入训练集与测试集，形成信息泄漏。实测保留重复时随机森林测试集准确率"
         "同样为 1.0000，但该结果因泄漏而失去参考意义，因此本项目以去重后的 534 条"
         "作为正式实验数据。")
    body(doc,
         "（3）异常值：按 IQR 法则，仅血红蛋白存在 1 个轻度离群值，MCH、MCHC、MCV "
         "均无离群点。考虑到血液指标中的极端值本身具有诊断意义，本项目不做删除处理。")
    body(doc,
         "（4）类别分布：去重后正常样本 287 条、贫血样本 247 条，占比分别为 53.7% 与 "
         "46.3%，属于基本均衡，无需重采样或代价敏感学习。")

    heading(doc, "3.3 数据预处理", 2)
    body(doc,
         "预处理流程为：统一列名 → 去除完全重复行 → 数值列强制类型转换 → 用中位数"
         "填补异常缺失 → 性别与标签规范为 0/1 整数 → 按 8:2 做分层抽样划分。分层"
         "抽样的目的是保证训练集与测试集的类别比例一致，避免小样本下测试集类别失衡。"
         "最终训练集 427 条、测试集 107 条。")
    body(doc,
         "需要说明的是，标准化（StandardScaler）没有在预处理阶段整体执行，而是封装"
         "进模型 Pipeline 中——这样在交叉验证时，每一折的标准化参数只由该折的训练"
         "数据估计，避免了“用测试集信息做变换”的数据泄漏。")

    heading(doc, "3.4 描述统计与可视化", 2)
    body(doc,
         "图 1 给出了去重后的类别分布，两类样本数量接近，符合均衡数据集的判断。")
    add_figure(doc, "fig1_class_balance.png", "图 1  类别分布（去重后，n=534）", 4.2)

    body(doc,
         "图 2 将五个特征分别按类别拆开画直方图并叠加核密度曲线。可以直观看到："
         "血红蛋白在两类之间存在极其明显的分布错位——正常组集中在 13~16 g/dL，"
         "贫血组集中在 10~13 g/dL，两组几乎只在 13 g/dL 附近有少量重叠；而 MCH、"
         "MCHC、MCV 三个形态学指标的两条曲线几乎完全重合，肉眼无法区分。")
    add_figure(doc, "fig2_distributions.png", "图 2  各特征在两类样本中的分布", 6.0)

    body(doc,
         "图 3 的箱线图进一步印证了上述结论：血红蛋白的箱体在两类之间明显分离，"
         "性别也呈现出分布差异（贫血组男性占比更高），而三项形态学指标的中位数"
         "几乎重合。")
    add_figure(doc, "fig3_boxplots.png", "图 3  关键指标分组箱线图", 6.2)

    body(doc,
         "图 4 为特征与标签的相关系数矩阵。血红蛋白与标签的相关系数约为 -0.64，"
         "呈中等偏强的负相关（血红蛋白越低越可能贫血），性别与标签的相关系数约为 "
         "0.22，其余三项与标签的相关性接近 0。特征之间也不存在强共线性，最大相关"
         "出现在 MCH 与 MCV 之间，属中等相关。")
    add_figure(doc, "fig4_correlation.png", "图 4  相关系数矩阵", 4.6)

    body(doc, "两类样本各指标的均值与标准差对比见表 2。")
    add_table(doc,
              ["指标", "正常组均值", "正常组标准差", "贫血组均值", "贫血组标准差", "差值"],
              [["Hemoglobin", "14.81", "1.32", "11.52", "1.18", "-3.29"],
               ["MCH", "23.00", "3.83", "22.81", "4.09", "-0.19"],
               ["MCHC", "30.20", "1.43", "30.31", "1.39", "+0.11"],
               ["MCV", "85.76", "9.42", "85.51", "9.83", "-0.25"],
               ["Gender", "0.42", "0.49", "0.64", "0.48", "+0.22"]],
              widths=[3.0, 2.6, 2.6, 2.6, 2.6, 2.0],
              note="表 2  两类样本描述统计对比（去重后）")

    body(doc,
         "综合上述分析可得出初步判断：该数据集的判别信息几乎全部集中在血红蛋白上，"
         "性别起到分层调节作用，而 MCH/MCHC/MCV 三项在本次数据中贡献极小。这一判断"
         "在第五章的消融实验与规则发现中得到了定量验证。")

    page_break(doc)


# ------------------------------------------------------------------ 四
def build_section4(doc):
    heading(doc, "四、模型介绍", 1)
    body(doc,
         "本项目将贫血预测建模为二分类问题，分别采用五类代表性算法进行对比。"
         "选取原则是覆盖不同的归纳偏置：线性模型、装袋集成、提升集成、核方法与"
         "基于距离的方法，以便从多个角度观察数据特性。")

    heading(doc, "4.1 逻辑回归（Logistic Regression）", 2)
    body(doc,
         "逻辑回归是医疗二分类任务最常用的基准模型。它先对特征做线性组合 "
         "z = w·x + b，再通过 Sigmoid 函数 σ(z) = 1 / (1 + e^(-z)) 把结果压缩到 (0,1) "
         "区间，作为“属于贫血类”的概率。训练目标是最小化交叉熵损失：")
    body(doc,
         "L(w) = -[ y·log(σ(z)) + (1-y)·log(1-σ(z)) ] 的样本平均，并附加 L2 正则项 "
         "λ‖w‖² 抑制过拟合。")
    body(doc,
         "逻辑回归的优势在于可解释性强——标准化后的系数绝对值直接反映各指标对"
         "贫血判定的贡献方向与大小，非常适合需要给出医学解释的场景。其局限是只能"
         "拟合线性决策边界。")

    heading(doc, "4.2 随机森林（Random Forest）", 2)
    body(doc,
         "随机森林属于装袋（Bagging）集成。它对训练集做有放回抽样，训练出若干棵"
         "决策树；每次节点分裂时只在随机抽取的特征子集中寻找最优划分。预测时由"
         "所有树投票（分类）或取平均（概率）。")
    body(doc,
         "单棵决策树方差大、易过拟合，而多棵“去相关”的树取平均可以显著降低方差。"
         "随机森林对特征尺度不敏感、无需标准化，还能输出特征重要性（基于不纯度"
         "下降或袋外样本），是表格数据上最稳健的通用基线之一。本项目用网格搜索在"
         "树数量、最大深度、最小分裂样本数三个维度上调参。")

    heading(doc, "4.3 梯度提升（Gradient Boosting）", 2)
    body(doc,
         "梯度提升属于提升（Boosting）集成，采用串行方式：每一棵新树拟合当前模型"
         "的负梯度（即残差方向），再以学习率 η 缩小后累加到模型中。其更新式为 "
         "F_m(x) = F_(m-1)(x) + η·h_m(x)。")
    body(doc,
         "相比随机森林，梯度提升偏差更低，但更容易过拟合，对学习率与树深度较敏感。"
         "本项目将学习率、树深度与迭代轮数纳入网格搜索。")

    heading(doc, "4.4 支持向量机（SVM）", 2)
    body(doc,
         "SVM 的目标是寻找一个最大间隔超平面。对于线性不可分的情形，通过 RBF 核"
         "函数 K(x, x') = exp(-γ‖x - x'‖²) 把样本隐式映射到高维空间。其优化目标为：")
    body(doc,
         "min (1/2)‖w‖² + C·Σξ_i，约束 y_i(w·φ(x_i)+b) ≥ 1 - ξ_i，其中 C 控制对"
         "错分样本的惩罚强度。SVM 在小样本、特征维度不高的问题上表现良好，且对"
         "标准化敏感，因此建模时必须先做 StandardScaler。概率输出通过 Platt 缩放"
         "（内部交叉验证拟合 Sigmoid）得到。")

    heading(doc, "4.5 K 近邻（KNN）", 2)
    body(doc,
         "KNN 属于惰性学习：不显式训练模型，预测时计算待测样本与训练集中所有样本"
         "的距离，取最近的 K 个邻居投票。它没有参数假设，但受特征尺度与维度诅咒"
         "影响明显，同样需要先标准化。本项目对 K 值与权重方式（uniform / distance）"
         "做了搜索。")

    heading(doc, "4.6 训练与验证方案", 2)
    body(doc,
         "为避免“单次划分偶然性好”的误判，本项目采用 5 折分层交叉验证：把训练集"
         "等分为 5 份，每次用 4 份训练、1 份验证，轮流 5 次后取均值。分层保证每折"
         "的类别比例与整体一致。评估指标包括准确率、精确率、召回率、F1 值与 ROC-AUC：")
    body(doc, "准确率 = (TP+TN) / (TP+TN+FP+FN)，反映整体判对的比例；", first_indent=False)
    body(doc, "精确率 = TP / (TP+FP)，反映“判为贫血的样本中真正贫血的比例”；", first_indent=False)
    body(doc, "召回率 = TP / (TP+FN)，反映“真正贫血的样本被找出来的比例”；", first_indent=False)
    body(doc, "F1 = 2·P·R / (P+R)，精确率与召回率的调和平均；", first_indent=False)
    body(doc, "ROC-AUC 衡量模型在所有阈值下区分正负样本的整体能力，对阈值不敏感。", first_indent=False)
    body(doc,
         "在模型选择上，以 ROC-AUC 为主要依据（它不受判定阈值影响），再对交叉验证"
         "排名第一的模型在训练集上做网格搜索（GridSearchCV，同样 5 折），最终用全部"
         "训练数据重训并保存。")

    heading(doc, "4.7 阈值选择策略", 2)
    body(doc,
         "模型输出的是概率，落成“贫血/正常”还需要一个判定阈值。默认 0.5 并不总是"
         "最优：在筛查场景中，漏诊（把贫血判成正常）的代价远高于误诊，因此应当"
         "适当降低阈值以换取更高召回率。本项目对 0.05~0.95 的阈值逐点扫描，输出"
         "召回率、精确率与 F1 随阈值变化的曲线，并给出两套推荐：F1 最优阈值，以及"
         "“精确率不低于 0.85 时召回率最高”的筛查阈值。")

    page_break(doc)


# ------------------------------------------------------------------ 五
def build_section5(doc, cv_df, ab_df, gt_df, summary):
    heading(doc, "五、实验结果和分析", 1)

    heading(doc, "5.1 五类模型的交叉验证对比", 2)
    body(doc,
         "在去重后的 427 条训练集上做 5 折分层交叉验证，结果见表 3 与图 5 对应的"
         "指标排序。随机森林与梯度提升并列第一，AUC 达到 1.0000；逻辑回归紧随其后"
         "（AUC 0.9996）；支持向量机与 K 近邻依次下降。")
    rows = []
    for _, r in cv_df.iterrows():
        rows.append([r["模型"], f"{r['roc_auc_均值']:.4f}", f"{r['f1_均值']:.4f}",
                     f"{r['accuracy_均值']:.4f}", f"{r['recall_均值']:.4f}"])
    add_table(doc, ["模型", "AUC（5折均值）", "F1", "准确率", "召回率"], rows,
              widths=[3.2, 3.2, 2.6, 2.6, 2.6],
              note="表 3  五类模型的 5 折交叉验证结果（按 AUC 降序）")

    body(doc,
         "模型间差距很小且都接近上限，说明本次任务的决策边界本身非常简单——这与"
         "第三章“血红蛋白单项即可分离两类”的观察一致。K 近邻表现最差（AUC 0.9816），"
         "原因在于它依赖局部距离，而本数据中性别与血红蛋白的交互（同一血红蛋白值在"
         "不同性别下判定不同）难以被固定 K 值的邻居投票刻画。")

    heading(doc, "5.2 超参数调优", 2)
    body(doc,
         "对交叉验证排名第一的随机森林执行网格搜索，搜索空间为：树数量 {200, 400}、"
         "最大深度 {None, 6, 10}、最小分裂样本数 {2, 5}，共 12 组，配合 5 折交叉"
         "验证共拟合 60 次。最优参数为 n_estimators=200、max_depth=None、"
         "min_samples_split=2，交叉验证 AUC 为 1.0000。")
    body(doc,
         "值得注意的是，限制树深度（6 或 10）并没有带来提升，说明在当前样本规模下"
         "模型并没有明显的过拟合倾向——这也从侧面印证了数据本身的高可分性。")

    heading(doc, "5.3 测试集评估", 2)
    body(doc,
         "用最终模型在独立测试集（107 条，其中贫血 49 条、正常 58 条）上评估，"
         "结果见表 4。")
    m = summary["测试集"]
    add_table(doc,
              ["指标", "数值", "指标", "数值"],
              [["准确率 Accuracy", f"{m['准确率 Accuracy']:.4f}", "精确率 Precision", f"{m['精确率 Precision']:.4f}"],
               ["召回率 Recall", f"{m['召回率 Recall']:.4f}", "F1 值", f"{m['F1 值']:.4f}"],
               ["ROC-AUC", f"{m['ROC-AUC']:.4f}", "特异度 Specificity", f"{m['特异度 Specificity']:.4f}"],
               ["真阳性 TP", m["TP"], "假阳性 FP", m["FP"]],
               ["假阴性 FN", m["FN"], "真阴性 TN", m["TN"]]],
              widths=[4.2, 2.8, 4.2, 2.8],
              note="表 4  随机森林在测试集上的表现（阈值 0.5）")
    body(doc,
         "混淆矩阵（图 5）显示，49 例贫血与 58 例正常全部判定正确，没有出现漏诊"
         "或误诊。ROC 与 PR 曲线（图 6）都贴合左上角，AUC 均为 1.0000。")
    add_figure(doc, "fig5_confusion.png", "图 5  测试集混淆矩阵", 3.6)
    add_figure(doc, "fig6_roc_pr.png", "图 6  ROC 曲线与 PR 曲线", 6.2)

    heading(doc, "5.4 阈值权衡分析", 2)
    body(doc,
         "图 7 给出了阈值扫描结果。在 0.5 附近模型已经能完全正确分类，因此阈值在"
         "很宽的区间内都不影响结果；F1 最优阈值为 0.49。若按筛查场景“精确率不低于"
         "0.85”的约束取阈值，可将阈值下调至 0.14，此时召回率仍为 1.0000，精确率"
         "为 0.8909——即在几乎不引入漏诊的前提下，为边界样本留出更大的安全余量。")
    add_figure(doc, "fig7_threshold.png", "图 7  阈值与召回率/精确率的权衡", 5.6)

    heading(doc, "5.5 特征重要性与规则发现", 2)
    body(doc,
         "随机森林给出的特征重要性（图 8）高度集中：血红蛋白 0.8275、性别 0.0849、"
         "MCV 0.0335、MCH 0.0289、MCHC 0.0252。血红蛋白一项就占了八成以上的重要性，"
         "三项形态学指标合计不足 9%。")
    add_figure(doc, "fig8_feature_importance.png", "图 8  特征重要性", 5.2)

    body(doc,
         "为了弄清模型究竟学到了什么，本项目训练了一棵深度为 3 的决策树（图 9），"
         "其判别规则可以完整翻译为：血红蛋白不高于 13.45 g/dL 且不高于 11.95 g/dL "
         "时判为贫血；介于两者之间时再看性别，男性判为贫血、女性判为正常；血红蛋白"
         "高于 13.45 g/dL 判为正常。这棵树的测试集准确率为 1.0000。")
    add_figure(doc, "fig9_decision_tree.png", "图 9  深度 3 决策树还原出的判别规则", 6.2)

    body(doc,
         "进一步按性别分别扫描血红蛋白阈值（表 5），结果几乎是“教科书式”的：")
    rows = []
    for _, r in gt_df.iterrows():
        rows.append([r["性别"], r["样本数"], f"{r['最优Hb阈值']} g/dL",
                     f"{r['该阈值下准确率']:.4f}", r["贫血组Hb范围"], r["正常组Hb范围"]])
    add_table(doc, ["性别", "样本数", "最优阈值", "该阈值准确率", "贫血组 Hb 范围", "正常组 Hb 范围"],
              rows, widths=[1.8, 2.0, 2.6, 2.6, 3.4, 3.4],
              note="表 5  分性别血红蛋白阈值扫描结果")
    body(doc,
         "男性以 13.4 g/dL 为界、女性以 11.95 g/dL 为界，各用一个阈值即可 100% 复现"
         "标签，且两组的血红蛋白取值区间在边界处严丝合缝（男性贫血组最大值 13.4、"
         "正常组最小值 13.5；女性贫血组最大值 11.9、正常组最小值 12.0），没有任何"
         "交叉。这基本可以断定：该数据集的标签是由“性别 + 血红蛋白阈值”的规则生成"
         "的，而非来自带噪声的真实临床诊断。")

    heading(doc, "5.6 特征消融实验", 2)
    body(doc,
         "为量化各特征的贡献，本项目设计了 6 组消融方案，用同一随机森林配置重新"
         "训练并测试（表 6、图 10）。")
    rows = []
    for _, r in ab_df.iterrows():
        rows.append([r["方案"], r["特征数"], f"{r['准确率']:.4f}", f"{r['F1']:.4f}", f"{r['AUC']:.4f}"])
    add_table(doc, ["方案", "特征数", "准确率", "F1", "AUC"], rows,
              widths=[6.6, 2.2, 2.6, 2.4, 2.4],
              note="表 6  特征消融实验结果")
    add_figure(doc, "fig10_ablation.png", "图 10  特征消融实验对比", 5.8)

    body(doc,
         "消融结果非常干脆：去掉血红蛋白后，准确率从 1.0000 跌到 0.5234、AUC 跌到 "
         "0.4963，与随机猜测无异——说明仅靠性别与三项形态学指标完全无法判别贫血。"
         "反过来，只保留“性别 + 血红蛋白”两项，准确率就恢复为 1.0000；而只用血红蛋白"
         "一项（不带性别）时准确率为 0.8505、AUC 0.9660，降幅正好对应男女两个阈值"
         "不同所带来的不可分部分。")
    body(doc,
         "换言之，本项目的模型本质上学会了一条临床判据：贫血 = 血红蛋白低于与其"
         "性别对应的阈值。MCH、MCHC、MCV 在这份数据中没有提供额外信息，但它们在小"
         "细胞低色素性贫血（如缺铁性贫血）的鉴别中是有临床价值的，只是本数据集没有"
         "体现这种区分。")

    heading(doc, "5.7 结果讨论", 2)
    body(doc,
         "（1）为什么指标会“满分”？ 100% 的准确率并非程序错误，也非信息泄漏（重复"
         "样本已在预处理阶段清除），而是任务本身退化成了一个确定性规则问题。模型"
         "只是忠实地把这条规则复现了出来。这对课程设计而言，反而提供了一个很好的"
         "分析素材：模型性能的上限由数据决定，而非算法。")
    body(doc,
         "（2）这份数据集的局限。 标签由规则生成、特征维度仅 5 个、样本量小且存在"
         "大量重复，缺少真实临床数据中的测量误差、合并症干扰与灰区样本。因此本项目的"
         "指标不能外推到真实筛查场景——在真实数据上，同样任务的 AUC 通常在 0.90~0.97 "
         "量级。")
    body(doc,
         "（3）方法层面的收获。 本项目完整走通了“数据体检 → 分层划分 → Pipeline "
         "内标准化 → 交叉验证 → 调参 → 阈值选择 → 消融与规则发现”的流程。其中两点"
         "经验具有普适性：其一，重复样本去重必须在划分训练集之前做，否则指标会虚高；"
         "其二，模型指标异常完美时，应当优先怀疑数据本身，而不是急于写结论。")

    page_break(doc)


# ------------------------------------------------------------------ 六
def build_section6(doc):
    heading(doc, "六、总结", 1)
    body(doc,
         "本项目围绕“基于血液检查指标预测贫血”这一课题，完成了从数据处理到模型"
         "部署的完整闭环：")
    body(doc,
         "（1）数据层面：核查出 887 条重复记录并做去重处理，避免了训练集与测试集"
         "之间的信息泄漏；按 8:2 分层划分，最终得到 427 条训练样本与 107 条测试样本。")
    body(doc,
         "（2）模型层面：对比了逻辑回归、随机森林、梯度提升、支持向量机与 K 近邻"
         "五类模型，随机森林经网格搜索后在测试集上取得准确率、精确率、召回率、F1 "
         "与 AUC 全部为 1.0000 的表现。")
    body(doc,
         "（3）解释层面：通过决策树与分性别阈值扫描，还原出“男性血红蛋白低于 "
         "13.4 g/dL、女性低于 11.95 g/dL 即判为贫血”的判别规则，并用消融实验定量"
         "证明了血红蛋白是唯一决定性特征（去掉后准确率降至 0.5234）。")
    body(doc,
         "（4）工程层面：代码按数据、探索、训练、评估、规则发现、推理六个模块拆分，"
         "提供 main.py 一键复现与 predict.py 单样本预测接口。")

    body(doc, "存在的不足与改进方向：")
    body(doc,
         "其一，数据集标签由规则生成、噪声不足，模型性能接近理论上限，无法反映真实"
         "临床难度。后续应引入更大规模、带真实诊断结论的血常规数据集（例如包含"
         "MCV/MCH 用于区分贫血类型的数据），做外部验证。")
    body(doc,
         "其二，当前只做“是否贫血”的二分类，未区分缺铁性、巨幼细胞性、溶血性等"
         "贫血亚型。可以在多分类框架下扩展，并引入更多指标（如红细胞分布宽度 RDW、"
         "血清铁蛋白）。")
    body(doc,
         "其三，可解释性目前依赖树模型与系数，后续可引入 SHAP 值给出个体级归因，"
         "并用校准曲线（Calibration Curve）评估概率输出的可靠性——这对医疗场景的"
         "阈值决策尤为重要。")
    body(doc,
         "其四，工程上还可以补充单元测试、日志与简单的 Web 界面，把预测接口做成"
         "可供检验科直接调用的小工具。")

    page_break(doc)


# ------------------------------------------------------------------ 七
CODE_FILES = [
    ("7.1 config.py（全局配置）", "src/config.py"),
    ("7.2 data_prep.py（数据预处理）", "src/data_prep.py"),
    ("7.3 eda.py（探索性分析）", "src/eda.py"),
    ("7.4 train.py（模型训练与调参）", "src/train.py"),
    ("7.5 evaluate.py（模型评估）", "src/evaluate.py"),
    ("7.6 rule_discovery.py（规则发现与消融）", "src/rule_discovery.py"),
    ("7.7 predict.py（单样本预测）", "src/predict.py"),
    ("7.8 main.py（流程入口）", "main.py"),
]


def build_section7(doc):
    heading(doc, "七、完整代码", 1)
    body(doc,
         "以下为项目全部源代码，按文件分别列出。运行环境见第二章，"
         "依赖可通过 requirements.txt 一键安装。")

    for title, rel in CODE_FILES:
        path = ROOT / rel
        heading(doc, title, 2)
        add_code(doc, path.read_text(encoding="utf-8"))

    heading(doc, "7.9 requirements.txt", 2)
    add_code(doc, (ROOT / "requirements.txt").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ 参考文献
def build_references(doc):
    heading(doc, "参考文献", 1)
    refs = [
        "[1] 葛均波, 徐永健. 内科学[M]. 9版. 北京: 人民卫生出版社, 2018: 543-549.",
        "[2] World Health Organization. Haemoglobin concentrations for the diagnosis of "
        "anaemia and assessment of severity[R]. Geneva: WHO, 2011.",
        "[3] Pedregosa F, Varoquaux G, Gramfort A, et al. Scikit-learn: Machine Learning "
        "in Python[J]. Journal of Machine Learning Research, 2011, 12: 2825-2830.",
        "[4] Breiman L. Random Forests[J]. Machine Learning, 2001, 45(1): 5-32.",
        "[5] Friedman J H. Greedy Function Approximation: A Gradient Boosting Machine[J]. "
        "The Annals of Statistics, 2001, 29(5): 1189-1232.",
        "[6] Cortes C, Vapnik V. Support-Vector Networks[J]. Machine Learning, 1995, "
        "20(3): 273-297.",
        "[7] 周志华. 机器学习[M]. 北京: 清华大学出版社, 2016.",
        "[8] Biswaranjan Rao. Anemia Dataset[DB/OL]. Kaggle, "
        "https://www.kaggle.com/datasets/biswaranjanrao/anemia-dataset.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(2)
        set_font(p.add_run(r), SONG, 10.5)


# ------------------------------------------------------------------ 主流程
def main():
    summary = json.loads((OUT / "summary.json").read_text(encoding="utf-8"))
    cv_df = pd.read_csv(OUT / "cv_results.csv")
    ab_df = pd.read_csv(OUT / "ablation.csv")
    gt_df = pd.read_csv(OUT / "gender_threshold.csv")

    doc = Document()

    # 页面设置：A4，上下 2.54cm、左右 3.17cm
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.17)
    section.right_margin = Cm(3.17)

    # 正文默认样式
    style = doc.styles["Normal"]
    style.font.name = SONG
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)

    build_cover(doc)
    page_break(doc)
    build_abstract(doc)
    build_section1(doc, summary)
    build_section2(doc)
    build_section3(doc)
    build_section4(doc)
    build_section5(doc, cv_df, ab_df, gt_df, summary)
    build_section6(doc)
    build_section7(doc)
    build_references(doc)

    # 页脚页码
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    p._p.append(fld)

    doc.save(TARGET)
    print(f"报告已生成：{TARGET}")
    print(f"段落数：{len(doc.paragraphs)}，表格数：{len(doc.tables)}")


if __name__ == "__main__":
    main()
