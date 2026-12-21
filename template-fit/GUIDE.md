# 复跑指南 · 1.0

本地 Python 3.10+，python-pptx 1.0.2、Pillow、PyMuPDF、lxml。先检查环境，缺依赖仅在获准时安装。用 PowerPoint 或 LibreOffice 导出，确保字体可用。脚本无需联网。下列 S 代表 SKILL.md 所在目录，所有输出用新的工作目录，路径有空格时加引号。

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
