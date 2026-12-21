# Series Proof 2.0 复跑指南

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

## 2.0 原位合成和交付检查

在工作目录执行 python -B "$S/suite.py" sample （Windows 已有 Edge 时附加 msedge）。sample/base.json 是分支和竖图的完整可运行结构，sample/next.json 只改变一个标签。案例中不要执行示例占用时间，不要照抄示例内容。

先人工对照每张原图抄录源清单，独立于生成结果保存。对获准素材作本地副本，计算摘要，确认后冻结 plan.json。graph.py 与 series.py 的 style、assets 和 roles 字段相同，差异如下。

- figures 元素含 id、size [宽,高]、count、direction、nodes、edges。ID 用以英文字母开头的 ASCII 字母数字下划线短横线。direction 取 LR/RL/TB/BT 并给出主路径 spine（有序节点 ID 数组），任意空间结构可用 fixed 保留坐标。不要为通过检查而改变方向。
- 节点如 {"id":"n1","role":"input","asset":"a1","center":[120,120],"label":[120,201],"lines":["原标注"]}。label 指首行居中基线，坐标以画布左上角为原点。相同素材多次出现必须使用不同实例 ID。不同状态使用各自角色和素材。图注和面板字母可放 notes 数组，每项含 label 与 lines。
- 边如 {"id":"e1","from":"n2","to":"n1","kind":"arrow","via":[[510,38],[120,38]],"dashed":true,"ink":"#224455","lines":["反馈"],"label":[315,28]}。kind 可为 arrow、both、inhibit、plain。via 是按路径顺序的折点，不含首尾节点中心。避开图标、标签和图例。脚本只检查节点内切圆穿越，需人工检查方角、交叉和线字相压。
- 若允许分层合成，真正采用的模型输出可作局部素材，或把不含重复对象和文字的模型底图作为 underlay 填入对应图（值为已登记素材 ID，等比居中，先核纵横比）。背景需透明则另用原生编辑流程。不要把一张完整成图垫在同内容矢量图下。
- python -B "$S/graph.py" plan.json run01 → python -B "$S/preview.py" run01 → python -B "$S/guard.py" plan.json run01 。编译只写新目录。guard 核实阶段、关系、字形属性、摘要和 PNG 文件头。preview 的报警需读 review.json；浏览器不可用则以环境已有渲染器同尺寸导出，再运行 guard。将获准素材、配置与映射按案例要求交付，重定位路径并从干净目录试读。mapping.json 可用作下次 graph.py 输入；资产路径相对配置文件。
- 最终检查独立于合成器。将案例要求转录到工作区 expect.json，例如 {"keys":[["figures",0,"svg"]],"references":[["figures",0,"svg"]],"files":["A.svg","A.png","map.json"],"sizes":{"A.png":[860,480]},"strict":true}。这只是字段路径示意，逐项替换为实际约定；references 仅用于相对输出根的路径。可选 unchanged 将要求原样保留的交付路径映射到原始 SHA256。python -B "$S/contract.py" /input/case.json /app/output expect.json 。PNG 解码需 Pillow。仅部分 JSON Schema 自动验证；自然语言、外部引用、资源归属和所有未覆盖约束需人工核对。只使用可信计划。
