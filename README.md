# 科研数据处理工具

## [Table Audit 2.0 · 科研数据清洗与处理](table-audit-v2/)

[使用入口](table-audit-v2/SKILL.md) · [方法和复核说明](table-audit-v2/SUBMISSION.md) · [合成样例与字典](table-audit-v2/sample/)

在仓库根目录使用 Python 3.9 以上版本运行。CSV 示例只需标准库。输出目录必须尚不存在。

    python -B -m unittest discover -s table-audit-v2/scripts
    python -B table-audit-v2/scripts/workorder.py table-audit-v2/sample/data.csv table-audit-v2/sample/rules.json table-audit-v2/sample/qc.csv trial

先查看 trial/checks.json 和 trial/review/review.md，再按源记录号核对 trial/run/ledger.jsonl。样例仅用于验证程序行为，不含正式评测数据。
