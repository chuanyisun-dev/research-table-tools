# 科研数据处理工具

## [Table Audit 2.0 · 科研数据清洗与处理](table-audit-v2/)

[使用入口](table-audit-v2/SKILL.md) · [方法和复核说明](table-audit-v2/SUBMISSION.md) · [合成样例与字典](table-audit-v2/sample/)

在仓库根目录使用 Python 3.9 以上版本运行。CSV 示例只需标准库。输出目录必须尚不存在。

    python -B -m unittest discover -s table-audit-v2/scripts
    python -B table-audit-v2/scripts/workorder.py table-audit-v2/sample/data.csv table-audit-v2/sample/rules.json table-audit-v2/sample/qc.csv trial

先查看 trial/checks.json 和 trial/review/review.md，再按源记录号核对 trial/run/ledger.jsonl。样例仅用于验证程序行为，不含正式评测数据。

## [Interval Lab 1.0 · 统计分析与结果解读](interval-lab/)

[使用入口](interval-lab/SKILL.md) · [分析方法、依赖与示例](interval-lab/SUBMISSION.md)

    python -B interval-lab/analyze.py interval-lab/example.csv interval-lab/plan.json stats-trial
    python -B interval-lab/test_lab.py -v

演示三组均值比较，保留纳入记录、缺失与越界原因，分别报告原始及多重比较校正后的结果。

## [Plot Witness 1.0 · 科研数据可视化](plot-witness/)

[使用入口](plot-witness/SKILL.md) · [图表规范与复核说明](plot-witness/SUBMISSION.md)

    python -B plot-witness/draw.py plot-witness/demo.csv plot-witness/plan.json plot-trial
    python -B plot-witness/test_plot.py -v

从合成数据生成科研图、灰度预览与图注，再逐点核对导出 SVG 中的标记与源表记录。

## [Evidence Flow · 科研多步骤数据分析](evidence-flow/)

[方法与样例](evidence-flow/SUBMISSION.md) · [使用入口](evidence-flow/SKILL.md)

    python -B evidence-flow/flow.py evidence-flow/example.csv evidence-flow/plan.json flow-trial

逐行核对统计表、图与文字报告。加 --resume 可复核已完成的运行。

## [Plot Witness 2.0 · 多变量可视化](plot-witness-v2/)

[方法与样例](plot-witness-v2/SUBMISSION.md) · [使用入口](plot-witness-v2/SKILL.md)

    python -B plot-witness-v2/matrix.py plot-witness-v2/matrix.csv plot-witness-v2/matrix.json matrix-trial

逐对显示样本量与有符号的相关系数，复查 SVG 标签和填色。

## [Paper Stage · 论文转学术 PPT](paper-stage/)

[执行入口](paper-stage/SKILL.md) · [参数、测试和使用限制](paper-stage/SUBMISSION.md)

    python -B paper-stage/test_stage.py -v
    python -B paper-stage/test_stage.py demo trial

用合成材料演示页级证据核对、模板填充、演讲者备注和渲染复核。仓库不包含实际论文、参赛执行记录或评测数据。
