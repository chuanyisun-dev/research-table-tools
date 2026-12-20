# Plot Witness 2.0

## 好任务

实验论文中的一幅散点图可能画得很清楚，却漏了观测或把分组映射错了。这里处理单张科研长表的关系、分布与日期趋势图，重点在从原始记录复查已导出的图。适用于需要交付矢量稿、位图、图注和复跑代码的科研人员。不负责识别图片中的数据、推断未知单位、自动纠正源数据或证明因果。

## 好作品

Python 3.10+。从 PyPI 安装 numpy、matplotlib>=3.7、Pillow 和 pymupdf>=1.24。SQLite 用标准库。缺 PyMuPDF 时只标注未独立核验 PDF。默认 Matplotlib 自带 DejaVu Sans。中文需本机另有覆盖字符的字体。程序与合成示例均为本项目编写。解压后在此目录运行

    python -B draw.py demo.csv plan.json run1
    python -B verify.py demo.csv run1
    python -B test_plot.py -v

输出目录不能已存在。SKILL.md 指导选图与交付，source.py 读取源表、标记行，draw.py 画图并固定版面，verify.py 在不重新作图的情况下解析 SVG 点标记，按轴范围与画布比例独立投影源数值，比较组别、颜色、坐标和行覆盖。容差 0.02 磅。脚本还核对 PNG 分辨率和边缘、PDF 页面及嵌入字体。错误会中止或在 audit.json 中列明，单独运行 verify.py 须检查 issues。保留失败现场，用新目录重跑。

### 计划字段

- CSV/TSV 默认 UTF-8，可设 encoding 与 delimiter。SQLite 添加 table。首行唯一表头，不自动改名。记录号从 2 起，数据库导出顺序可能变化，建议用 id 留稳定标识。
- kind 选 scatter、distribution 或 time。y 为数值字段，scatter 的 x 为数值，time 的 x 为 ISO 日期。distribution 不需 x，必须给 group。组别按去首尾空格后的文本分组，order 可给全部有效组的文本顺序。六组以上需分面。missing 按列给字符串列表。空白、非有限值与解析失败记入台账，未自动去重或插补。时间图同组同日重复会停止；有记录但结局缺失时断线，未记录日期不自动断线。
- xlabel、ylabel 包含明确单位。title 是图题，purpose 是研究问题，basis 说明数据出处与规则。mm 为宽高毫米，dpi 默认 360、下限 300，pt 默认 9、下限 7，font 为字体名，area 为点面积参数，seed 默认 19。xlog、ylog 控制十进制对数，非正值会停止。日期与类别横轴禁用对数。配色和符号在 draw.py 的 COLORS 与 SHAPES 维护，改动后重测。
- figure.svg 为路径文字，figure.pdf 为矢量稿，figure.png 为位图，gray.png 是灰度检查缩图。caption.txt 为英文图注草稿。rows.json 记录原值、问题与行号，mapping.json 记录组、点序、轴范围、软件版本和来源摘要。保留源文件及 plan.json。audit.json 包含坐标偏差与文件摘要。脚本不独立验证科学定义、图例语义、所有文字碰撞、辅助线位置和视觉无障碍性，仍需人工或执行者复核。

### 多变量扩展

在本目录运行 python -B matrix.py matrix.csv matrix.json study ，再用 python -B -m unittest discover -s . -v 做全套测试。matrix.py 与 source.py 共用读取器，支持同一套 SQLite、编码和缺失配置。matrix.json 指定 2 至 8 个唯一数值字段、各自短标签、标题、来源说明和方法。矩阵自动选择画布大小，360 dpi PNG、PDF 和文本 SVG 同时导出，仅主绘图工具支持指定 mm。多于八个变量时按问题拆分，说明拆分遗漏的跨组关系。矩阵模式需先按实际主键检查重复，不会自动去重。

每对变量重新取共同有效记录，Spearman 并列取平均秩。用 NumPy 和 Python statistics 对同一组数值复算，检查 SVG 格子颜色、文字与源记录，输出 pairs.json、audit.json、caption.txt 和灰度预览。统计复算共享同一清洗逻辑，须另查原始缺失码。成对样本可能不同，不能默认此矩阵满足后续分解要求。未检查全部 SVG 几何、PDF 字体或标签遮挡，交付前需实看。

## 好效果

自制八行示例的五个变量得到 15 格。若全表统一删空会使完整变量对也只剩 7 条，本例逐对保留 7 或 8 条。常数列关联的 5 格明确显示 NA。新增四项测试核对并列秩、逐对分母、线性负相关与不足三例，以及手动更改 SVG 标签的检测能力。


合成示例 demo.csv 共 19 条，排除一条 ND，三个组各 6 点。150 × 106 mm、360 dpi 下核对了 18 个标记，最大坐标误差小于 0.000001 磅。打开灰度图可用圆、三角、方形区分组。测试将一个 SVG 点平移 5 磅，点数与文件可读性不变，但坐标检查报错。另将源表 42 改为 41，原图与新数据的核对被拒绝。

8 项本地测试覆盖上述两项、分布中位数、乱序日期与缺失、SQLite 双对数、零值拒绝、重复保留和类别过多。测试只反映合成样例，未估计平台正式成绩。
