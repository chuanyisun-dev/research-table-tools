# Evidence Flow 1.0

## 好任务

科研汇总时，清洗表改了，图和文字常沿用旧分母。本工具把分组长表的字段核对、清洗、推断、图表和报告绑定到同一批源记录。可同时核对另一份 CSV 或 SQLite 数据副本，不自动合并不同粒度的表。

## 好作品

在本目录执行以下命令。依赖见下文，另建议从 PyPI 安装 Pillow、matplotlib>=3.7 及 pymupdf>=1.24 用于图稿复检。

    python -B flow.py example.csv plan.json job
    python -B flow.py example.csv plan.json job --resume
    python -B -m unittest discover -s . -v

首轮 job 必须不存在。flow.py 调用 analyze.py 与 inference.py，将 analysis/used.csv 直接交给 source.py、draw.py 和 verify.py，生成 chart/figure.png、PDF、SVG 与审计。report.md 引用相对路径。inputs.json 登记字段、摘要、版本，checkpoint.json 记录阶段。--resume 在成功的统计或绘图边界恢复，已完成时检查文件改动。若中断留下不完整阶段目录，保留现场并使用新目录重跑。代码、输入或规则修改后必须新建任务。仅适合内存可容纳的数据和最多六组，字体可由 font 指定。

可在 plan.json 增加 "mirror":{"file":"m.db","table":"copy","map":{"score":"result"}}。相对路径以计划文件为准。此为同单位副本，按 id（若有）、group 和 value 核对含重复次数的行集合，数值允许等价小数表示，ID 不转数字。只比较指定字段，不能证明其他列相等。差异写入 inputs.json，阻止继续推断。test_flow.py 可生成临时副本演示。

### 分步调用及参数


自制 Python 源码与合成样例。建议 Python 3.10+，从 PyPI 安装 numpy、scipy>=1.11 和 matplotlib>=3.6，SQLite 使用标准库。无需网络服务。在本目录执行

    python -B analyze.py example.csv plan.json trial
    python -B test_lab.py -v

目录 trial 应当尚不存在。SKILL.md 负责计划、选法与合同交付。analyze.py 解析数据并保存台账、实际分析子集和图。inference.py 计算推断与多重比较。association.py 提供独立调用的相关函数，test_lab.py 使用临时目录交叉复算。

复制 plan.json。case_id 保留原标识，group/value 是实际列名，levels 按比较顺序写唯一文本，unit 与 basis 填单位、字典位置和方法依据。CSV 默认 UTF-8，TSV 自动按制表符，可指定 encoding、delimiter。SQLite 另填 table。记录号从 2 起，按读取顺序，数据库应另用稳定键定位。列值去首尾空白，数值限可解析的十进制浮点。missing 列出本计划共同缺失标记，字段特有标记先分别预处理。min、max 是含端点的合法界线。无依据则省略。未设 id 时不自动去重。指定 id 后，独立设计按对象、paired 按对象与水平核查键冲突，整组冲突留待复核。paired 仅两个水平，保留完整对。IQR 围栏标记不删除。

默认 method 为 welch，配对时走配对 t。样本 SD 分母 n−1，分位数线性插值，alpha 默认 0.05。主要效应为均值差和未调 t 区间，独立组补充合并 SD 标准化的近似 Hedges g，配对 dz 使用差值 SD。多组用 Welch 总体检验。两两比较报告 Holm 调整 p 和 Bonferroni 同时区间。独立组 method 可选 rank，使用 Kruskal-Wallis、Mann-Whitney 和 Cliff δ，区间是 2000 次组内有放回重采样百分位区间，未校正。小样本、重尾和大量并列需另作敏感性分析。相关函数的 Pearson 区间用 Fisher 变换，Spearman 用 9999 次双侧随机置换及 2000 次成对重采样，默认 seed 17。置换要求可交换性。遇到常数或有效样本不足检查 warnings、issue，不能将缺少结果解释成 p=1。

输出先看 analysis.json 的状态和分母，再从 ledger.json 对到 used.csv，plan.json 保存参数。plot 为 true 时生成散点与中位数图。橙线为中位数，配对连线表示同一对象。路径、表名或字段不匹配时修正输入后在新目录运行。自定义变换保留原始文件、映射和脚本，切勿覆盖输入。

## 好效果

示例 18 行中缺失 1 行、越界 1 行，实际分析 16 行。Welch F(2, 8.3363) = 5.4558，p = 0.03057。A 比 B 平均低 3 分，未调整的 95% 差值区间为 [−5.306, −0.694]。只看原始 p = 0.01707 容易高估证据。三对比较经 Holm 校正后该对 p = 0.05122，在 0.05 水平证据不足。量表没有提供最小重要差异，无法判定实践价值。

本地 8 项测试通过。与 SciPy 两样本结果核对 p、自由度和区间，并核查总体检验、乱序配对、键冲突、常数、秩效应、Holm 单调性和相关区间。相同数据从 CSV 和 SQLite 读入获得一致的统计结果。只反映自制样例的行为，不能代替平台对照。

新增集成测试核实倒序且改名的 SQLite 副本通过，单个数值变更时在分析前中止，修改报告会被拒绝。模拟绘图前中断后复用统计文件恢复，不重做统计。五步执行示例纳入 16/18 行，组人数 5、5、6；报告、台账、图和统计量相互核对。共 11 项测试通过。底层模块来自同仓库自制的 Interval Lab 与 Plot Witness，已随包提供，无需另行下载。
