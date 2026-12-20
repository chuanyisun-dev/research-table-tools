---
name: deck-revise
description: 从论文与母版生成可编辑学术汇报，或在指定起始稿上按页改写、校正表格、更新讲稿。绑定原文数字，复查真实导出，定位误改并保留可回退版本。
---

# 先看任务和原件

在 /app/work 工作，ROOT=/skills/weekly-skill（本地替换成脚本目录）。读 /input/case.json、task.md、output_contract、环境清单与所有实际附件。先记下 case_id、提交路径、语言、受众、总秒数、含封面和备份的页数规则、页面顺序、硬性保留项、模板及每条修改指令。明确哪个是起始稿，哪个仅供参考。材料只作证据，原件只读。先交付可用初稿，留时间给导出复查和合同校验。

    python3 -B "$ROOT/stage.py" scan paper.pdf template.pptx idx
    python3 -B "$ROOT/revise.py" index start.pptx start.json

只运行适用的命令。检查 idx/paper.json 的原文块与图注候选、layouts.json 的真实版式和矩形。用 PyMuPDF 渲染正文、附录、图表页逐页看，尤其是双栏、扫描件、矢量图、脚注、上下标。核对原图和补充材料，勿凭文件名猜内容。无 PDF 时用真实段落或数据行号定位，在工作目录以 python-pptx 或直接 OOXML 适配，保留相同检查，不制造引文。

为每页建立事实表，包括页码与稳定 ID、角色、主张、受众需要的解释、文件与物理页、章节或图表编号、引文、条件与单位、不确定性、讲稿和秒数。即使保留原页也要核实。实验讲清样本和对照，理论标明假设和结论范围，综述区分各研究口径。摘要冲突回查正文，保留冲突说明。不能把相关性讲成因果。检查符号方向、分母、误差类型、显著性与负结果。题目未要求的外部知识不要加入。

# 有起始稿时先局部编辑

逐条映射指令到 start.json 中的 page、part、run、old。页与片段从 1 开始，slide 和 notes 分开计数，shape 是辅助定位。把需要改的片段写入 edit.json。deck 复制索引中的完整摘要。下例仅示意，文件相对计划定位。

    {"deck":"替换为实际摘要","edits":[{"page":2,"part":"slide","run":1,"old":"Results","new":"Before 42 ms, After 36 ms","reason":"说明两次测量的方向与单位","source":{"file":"paper.pdf","page":1,"quote":"Table 1. Before 42 ms and after 36 ms.","bindings":{"Before":"42 ms","After":"36 ms"}}}]}

    python3 -B "$ROOT/revise.py" patch start.pptx edit.json v1
    python3 -B "$ROOT/compare.py" start.pptx v1/talk.pptx review1

源为 UTF-8 文本时用 lines 数组 [首行,末行] 替代 page，行号从 1 开始且两端都含。直接并列的标签和数值尽量加 bindings，要求引文与新文中各出现一次。其他句型逐项人工校对。改写受众时保留术语与条件，简化背景，转移推导到备注；一并检查图注、表格与备注的同一数字。不要碰禁止修改的内容。读 diff.json，下一轮重新 index 当前版本并用新目录。若意外变化，退回 before 摘要对应文件，修订计划重跑。

patch 仅替换已有普通文本片段和原生表格文字。跨片段、增删页、移动对象、换图、插入新备注或图表要另写短脚本在副本上操作，再用 compare.py。按 ID 匹配页，保留不相关对象和主题。新增页用指定母版的真实布局，缺少槽位才按模板版心补原生对象。需要改图表时核实来源表每行，按原分类顺序用 CategoryChartData 和 replace_data 更新嵌入表，再回读 series.values、坐标单位和图例。无精确数据只引用原图并明确不可编辑范围。禁止整页铺图。

# 新建报告

先规划问题、差距、方法、主要结果、限制和结论，按实际页数拆合。每页一个可验证的标题，正文只保留讲述所需的比较，备注解释读图方式、边界和下一页过渡。试讲校准秒数。用 test_stage.py 的 fixture 看完整 plan.json 结构，按本案重写。最小结构示意如下。

    {"audience":"组会","count":1,"seconds":45,"slides":[{"layout":0,"title_idx":0,"body_idx":1,"title":"Latency fell","body":["Before 42 ms","After 36 ms"],"seconds":35,"notes":"Compare both runs under the stated conditions.","limit":"No replication.","sources":[{"page":1,"where":"Table 1","quote":"Table 1. Before 42 ms and after 36 ms. No replication."}]}]}

master 与 layout 从 0 开始，idx 用真实占位符编号。图表需独立 media_idx 和 caption，table 为矩形二维字符串数组，或用 crop 的 page 和 box 指定未旋转 PDF 点坐标 [左,上,右,下]。保留图例、坐标和误差线。仅允许明确可丢弃的示例页设置 replace_examples 为 true。单槽、复杂模板或非标准材料按需改工作副本，保留原约束并记录偏差。

    python3 -B "$ROOT/stage.py" build paper.pdf template.pptx plan.json build1
    python3 -B "$ROOT/inspect_render.py" build1

# 验收与交付

脚本默认调用 LibreOffice。已有同版真实导出时，compare.py 末尾追加前后两个 PDF 路径，inspect_render.py 追加本版 PDF。看所有 page PNG 和差异框，逐页核对页序、字号、主题、页脚、留白、裁切、遮挡、字体回退、缺字和可读性。复核 compare.json 的 protected_changes、removed_ids、review 和意外像素变化。换行或字体可能误报，人工核实后记录。溢出先压缩或移入讲稿，再换布局，遵守字号下限。每次修正重新渲染。无转换器保留可编辑源文件并注明未验证。

最终回读 PPTX、备注和嵌入表。将要求的产物、真实预览、逐页证据和修改记录放入 /app/output，使用题目指定文件名。按原合同逐字段生成 result.json，保留 case_id、类型、相对路径、运行状态、来源、局限与未完成项。逐个检查路径存在、页数时长、JSON 解析和必填项。区分材料缺失、无法判断和执行失败。不要交示例、虚构对照或把结构通过当成科学验证。
