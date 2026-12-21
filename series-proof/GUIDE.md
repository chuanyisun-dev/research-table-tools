# Series Proof 1.0 复跑指南

把目录作为 Skill 挂载，使用 SKILL.md。给出系列原图、各图对象和方向、素材表、样式参考与交付约束。例如“保持两幅图各自的阅读方向和阶段数，统一使用给定的传感器和处理器图标。按对照表只替换第一幅的传感器标注，交可编辑 SVG、PNG 和复用配置。” 需平台生图工具。以下是可选的合成与检查模块，不替代模型编辑和视觉确认。

## 最小可运行示例

在工作目录用 Python 3.10+ 运行，S 替换为实际 Skill 目录，如 /skills/weekly-skill。生成器只用标准库。预览器用已安装的 Playwright Python 和 Chromium；本机有 Edge 可在命令末尾加 msedge。未提供这些工具时用运行环境允许的 SVG 渲染器导出，再人工核对所有图。不要安装未获允许的依赖。

    python -B S/demo.py demo-run
    python -B S/series.py demo-run/initial.json replay
    python -B S/preview.py replay
    python -B S/preview.py demo-run/overflow

示例在新目录生成两个自绘图标及四个方向的双节点图。replay 中得到 FigLR.svg 等四图和 mapping.json，预览步骤另生成同名 PNG 和 review.json。正常示例预期无框越界或重叠，溢出例预期标记 FigLR。demo-run/update 将第一图 Sensor A 改成 Sensor B。以上仅是合成测试。

## 换用实际素材

复制 initial.json 为新计划，按实际清单重填，输出目录不得已存在。只处理可等距排列的单链、纯色底、共享一档标签样式和单一连线色。图复杂时按主流程原位编辑。

- style 的 font 是环境实际字体族，font_px、stroke_px、icon_px 是标签字号、线宽、图标包围框边长，单位 px。ink/background 使用六位十六进制色。图标颜色保留在素材中。
- assets 键是素材 ID，file 相对计划目录，sha256 是原文件字节摘要，可用 Python hashlib.sha256(path.read_bytes()).hexdigest() 计算。支持已核实的独立 PNG 与含空格分隔 viewBox 的基础 SVG 图元，不支持滤镜、脚本、外部引用、复杂样式或图标内文字。只用可信本地输入。roles 将每个语义角色绑定到一个批准素材。
- figures 各条有 id、size 宽高、direction（LR 向右、RL 向左、TB 向下、BT 向上）、count、nodes、edges。ID 用英文字母开头及字母数字下划线短横线。节点按科学流程排序，逐个写 id、role、asset、lines（每行一个原文字符串）。edges 为成对节点 ID 的有序列表，必须与流程逐一相符。方向改变只改空间位置，不反写语义次序。
- 保留计划、允许复用的素材及相对目录结构，按案例将 mapping.json 与计划映射到指定配置。独立 SVG 无需链接临时文件。preview.py 仅预览本工具生成的可信图，检查文本和图标的浏览器边界框；无法证明字体真实命中、图标语义、标签内容或箭头关系正确。检查报警列表和实际 PNG，再交付。
