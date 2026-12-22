# 复跑指南 · 2.0

本地 Python 3.10+，python-pptx 1.0.2、Pillow、PyMuPDF、lxml。先检查环境，缺依赖仅在获准时安装。用 PowerPoint 或 LibreOffice 导出，确保字体可用。脚本无需联网。下列 S 代表 SKILL.md 所在目录，所有输出用新的工作目录，路径有空格时加引号。

## 2.0 快速路径

先列案例硬性约束和事实来源，再决定工具。扫描材料、复杂动画、要求原位保留对象或没有可继承槽位时，按主流程在原生软件中处理。常用标题、正文、单表或单图布局可用下列入口。S 为 Skill 目录。使用全新工作目录，不覆盖历史产物。

1. 用下文 scan 盘点版式，inventory 提取旧稿。先写计划。在每页 sources 写实际页码、定位和完整短引文，数字需带比较对象、单位和条件。两列表格若原文直接写明唯一行名和值，程序检查是否串行。多列表格在页内另列 bindings，如 [{"cell":[2,2],"source":1,"excerpt":"Before 42 ms"}]。行、列和页内引用序号从 1 开始，摘录必须含行名和对应值。重复条件、区间、跨页表和换算请人工逐项核对。
2. python -B S/workflow.py run source.pdf target.pptx start.pptx plan.json run01 。无起始稿使用 - 。有 LibreOffice 时自动导出。若使用 PowerPoint，先按下文 fit.py adapt 生成，再导出实际 talk.pdf，运行 python -B S/workflow.py finish source.pdf target.pptx run01 run01/talk.pdf 。finish 重新核对原论文、目标模板、计划和输出文件。退出码 2 表示需复核，异常中断不得沿用旧报告。
3. 查看 handoff.json 逐页来源、版式索引、继承摘要、备注要素、字号与疑点。render.json 记录报警详情。区域检查按 PDF 词中心坐标归属单元格，裁图检查位置（容差 2 pt）和渲染缩略图色差（RGB 平均绝对差大于 12 提醒）。合并单元格、分块图像、透明图、不可选文字及复杂阅读顺序可能误报。自动化不覆盖语义与实际投影质量。按逐页原图完成目检，不能把 visual_review=pending 改写为已通过。
4. 仅将案例要求的成稿、映射、导出和元数据放入指定目录。内部 handoff.json 不能替代案例的 result.json。调整计划后换目录重新生成，旧输出只用于差异对比。

### 复现有针对性的故障测试

执行 trial.py，然后对两套模板实际导出标准 PDF 到各自 talk.pdf。运行 python -B S/compare.py trial。依次交换合成表格中的 42 ms 和 36 ms、仅抹掉 PDF 表内第一行数据值、缩窄第 3 页 PDF 画布 12 pt。测试通过临时副本完成。无故障输入应为 []，其余分别提示行和值冲突、第 2 页 table[2,2]、第 3 页 canvas。与 1.0 对照时，把 compare.py 单独复制至空目录，用 PYTHONPATH 指向旧版目录后运行同一测试，输入必须相同。此处只比较校验器，不测平台基础 Agent。


## 合成示例

    python -B S/trial.py trial
    python -B S/inspect_render.py trial/adapted
    python -B S/inspect_render.py trial/standard

首条创建一页合成研究材料、三页起始稿和两套模板，并执行两次迁移、三项拒绝测试。示例输入为两次响应时间记录 42 ms 和 36 ms；示意输出 adapted/talk.pptx 含封面、原生数据表、等比原图与可编辑备注。后两条使用 PATH 中的 LibreOffice。若用 PowerPoint，将最终 PPTX 导出为标准质量、每页一张幻灯片、无讲义或备注的 PDF，命令末尾追加该 PDF 路径。不要把示例复制进正式交付。在 S 下运行 python -B -m unittest discover 进行十项回归。

## 实际案例

    python -B S/fit.py inventory start.pptx old.json
    python -B S/stage.py scan source.pdf target.pptx index
    python -B S/fit.py adapt source.pdf target.pptx start.pptx plan.json run
    python -B S/fit.py audit target.pptx run
    python -B S/inspect_render.py run

无起始稿用 - 替换 start.pptx 并略去第一条。查看 index/paper.json 与 layouts.json，参照 trial/migration.json 写计划。最小结构示例如下，复跑单页示例用 trial/paper.pdf、trial/base.pptx 和 -。

    {"audience":"Lab","seconds":25,"count":1,"slides":[{
      "role":"cover","title":"Response time pilot","body":["Two independent runs"],
      "seconds":20,"notes":"We ask whether the runs differ.","limit":"Pilot only.",
      "sources":[{"page":1,"where":"Opening","quote":"Synthetic pilot on response time. Two independent runs."}]}]}

- seconds 为上限，各页为实际秒数。有起始稿时每页加 from_pages（从 1 开始，新增页空数组）和 change，删除页用顶层 omitted 对象按字符串页码说明。目标模板自带幻灯片时，仅在确认可以替换示例后设 replace_examples 为 true。
- master、layout 从 0 开始，title_idx、body_idx、media_idx 是占位符编号。默认按标题宽度和可用面积排序，cover 偏好居中标题。必要时固定版式。title_pt、body_pt 默认继承；table_pt、caption_pt 默认 15、12，须按要求覆盖。min_pt 默认 11 仅作报警线。allowed_fonts 可列实际 PDF 字体名白名单。
- 每页可加 table（矩形字符串二维数组）或 crop（page 和 box，未旋转 PDF 页左上角为原点，单位 pt，顺序左上右下），须加 caption，引用页必须在 sources 中。数字、图表号要能回查所引原文。核对失败先看原页和阅读顺序，无可提取文本时改人工视觉校对并保留定位。非 PDF 先保留原件和原定位，再用可信导出副本；不支持时按主流程用原生工具。
- run 内 plan 为确定后的槽位，starting 为起始稿提取清单，binding 绑定来源和成稿，inheritance 保存逐页关系摘要。render.json 的 review 是待复核页码。静态检查使用槽位几何、XML 摘要及图像比例；PDF 文本重叠是启发式，缺字和丢图仍要看实图。外部编辑后重建记录，不能改哈希冒充验证。
- 限制：自动迁移按核实后的计划重建，不能无损转换任意母版、动画、公式、复杂组合对象或扫描件。仅处理含标题、正文和至多一个媒体区的常用布局。超出能力时按 SKILL.md 原生编辑并独立记录偏差。
