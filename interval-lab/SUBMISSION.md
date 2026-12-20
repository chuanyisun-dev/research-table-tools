# Interval Lab 1.0

## 好任务

从表格或 SQLite 读入科研观测值，回答独立组或配对组相差多少、区间有多宽、多次比较是否改变解释。对相关问题另提供成对完整观测计算。对象是需要把分析表、依据和文字结论一起交付的人。独立抽样、真实配对、量纲和缺失语义须从实际资料确认。未覆盖复杂抽样、重复测量模型、因果识别和自动插补。

## 好作品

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
