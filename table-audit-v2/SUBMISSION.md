# Table Audit 2.0

## 好任务
将转录的科研汇总表清洗成可复算的分析输入。典型错误包括将未检出当成零、把不同指标套用同一范围、去重时漏掉换算后才相同的记录。每条记录保留原始内容、字段状态和去向。核心约束是每一步可以回查，任何缺失或无效的源数值均不插补。

## 好作品
Python 3.9+，纯文本输入仅用标准库；可选 openpyxl 3.1（PyPI，测试版本 3.1.5）读取简单 XLSX。无需网络和随机数。所有命令在新的可写目录执行，ROOT 为本作品目录。输入示例均为合成数据。

```sh
python3 -B "$ROOT/scripts/test_clean.py" --demo > data.csv
python3 -B "$ROOT/scripts/clean.py" data.csv "$ROOT/example.json" run
python3 -B "$ROOT/scripts/clean.py" verify run
python3 -B "$ROOT/scripts/review.py" data.csv run audit
python3 -B "$ROOT/scripts/test_clean.py" -v
```

示例输入中的“ 00a ,Mass,1.2e-3,g”与“00A,mass,1.20,mg”规范化后是同一键和同一质量。示例结果为“00A,mass,1.2000,mg”，第二条链接到保留行。输出小数位体现计算表示，不增加来源测量精度。原始字符串与换算依据可回查。

### 2.0 外置字典与自动复核

    python3 -B "$ROOT/scripts/workorder.py" "$ROOT/sample/data.csv" "$ROOT/sample/rules.json" "$ROOT/sample/qc.csv" trial
    python3 -B -m unittest discover -s "$ROOT/scripts"

sample 是自制的合成样例和可替换模板。qc.csv 为 UTF-8 逗号表，每个 field、规范化后的 metric、原始 unit 组合唯一。target 是统一单位，结果等于原数乘 scale 再加 offset。min/max 为目标单位闭区间，可留空。reason 填字典出处。单位别名 unit_aliases 在数值字段中声明，目标为字典键。一个指标多种单位的目标和上下限必须一致。不能混用外置字典和同一指标的内置规则。用减号代替 qc.csv 可直接使用内置规则。未知单位不猜测，配置冲突停止。未指定单位换算的普通数值直接使用 JSON 规则。

ordered 逐条列出同量纲、按非降序排列的数值列与 reason，任一不可用就跳过该组比较。违反时记录在 run/order_issues.json。blank_invalid 是允许清空错误值的非键列清单，需附 blank_reason；必填、单位不明等仍隔离。清空后的同键候选组按冲突处理，防止错误合并。上标或下标数字需先按原文核实，含这些符号的数值保守隔离或清空。

run/metrics.json 按字段和指标列出输入状态、成功换算（非恒等，含分流前）、保留和可用计数，缺省计数为零。run/all_keys.json 包括分流前的重复键和每行去向。reconcile.py 生成上述明细。workorder.py 先运行清洗和 review，再对保留的非内联单位数值使用有理数复算，复用原数解析器，最后在临时目录完整重跑并比较报告与文件摘要。checks.json 给出通过比对的单位数、复跑结果与代码摘要。复跑一致只说明执行稳定，仍需核对字典依据。保留源表、原配置、字典、scripts 和执行命令供复查。

### 规则接口
以 example.json 为模板，自行根据真实工单设置下列字段。
- case_id 原样保留。encoding 默认 utf-8-sig，可指定 gb18030。delimiter 默认逗号，.tsv 默认制表符。sheet 指定工作表，否则使用活动表。首行是唯一表头，列名去首尾空格，record 为逻辑记录号，表头为 1。工作表单元格读存储值，显示格式型前导零需另外核查。
- fields 以列名索引，每列必须用 reason 给出依据。未列出的字段按原字符串保留。type 可为 text、number、date。文本类可指定 trim、normalize（NFKC、负号与零宽字符规范化）、case（upper 或 lower）、aliases 精确映射和 allowed 列表。missing 为原始码到原因的映射，在规范化后、别名替换前区分。空串单列 blank。required 为真时空值行分流。
- date 的 format 使用 Python strptime 规则，time 控制时间保留，utc 只接受带时区数据。number 可设 decimal_comma 或 thousands，二者只选一个；默认拒绝含混分隔符。inline 为真可拆数值与单位。unit_column 或 source_unit 指原单位；units 以单位为键，对应字符串数组 [比例,偏置]，计算目标值为原值乘比例再加偏置，target 是目标单位。每个单位列仅关联一个数值列。无单位字段省略 units。min、max 包含端点，gt、lt 不包含，integer 约束整数。数值按 Decimal 处理，阈值和系数宜写字符串。
- by 指向已规范化的指标列，metrics 为该指标下各自的字段规则，覆盖同名通用配置。不同指标有不同单位时使用此模式。嵌套依赖须先展开。未知指标、未知单位、非法数值、越界、删失默认进入分流表，原始符号保留。
- key 是有序字段数组，空数组跳过去重。先分流缺键与不合规记录。候选同键组同时比较全部未忽略列的规范值及缺失原因。若全部一致且 deduplicate 为 true 则保留最早原始记录；否则待复核。冲突整组进入 conflict。只有经工单允许，才可用 ignore_for_duplicates 忽略非键元数据列，填写 ignore_reason。

### 结果与复算
clean.csv 为保留表，excluded.csv 是所有未保留行原值；ledger.jsonl 逐行给出输入记录、原值、转换值、原因、处理结局和保留映射。events.csv 包括发生变化、状态异常或有换算依据的单元格；duplicates.json 记录候选重复组。quality.json 包括文件摘要、Python 版本、字段质量及复跑指标，rules.json 为实际配置。review.py 回读源表、日志与清洗表，核查数据和报告，输出 profile.csv、review.md。导出时按文本导入原值列，避免表格软件自动解释字符串。输出目录已存在、原件变化、重复表头、错列、解码失败、未核公式或文件损坏都会中断；检查错误记录后用新目录重跑。

## 好效果

2.0 自制十行示例的实际结果为保留 5、去重 1、无效 2、冲突 2。其中保留表有 2 格按规则清空，另有 1 格未检出，真零保留。0.002 g 与 2 mg 归入同组。新增四组回归覆盖上标误读、指标级必填、重复字典、全流程及输出篡改，和原有测试合计 19 组。以下为原有的独立示例。

合成样本共 14 行。仅按原始整行比较会保留全部 14 行。按示例规则识别 2 个有效候选重复键组，其中 1 组换算后等价，去除 1 行；另一组冲突隔离 2 行。另有 3 行无效或删失、1 行缺键。最终保留 7 行，含 1 个真实零值和 3 个有不同原因的空值。数值列原缺失率 3/14，保留表为 3/7。15 组测试覆盖 5000 行、编码、长小数、列全空、单位冲突、时区与文件变更等。缺少 openpyxl 时跳过工作簿测试。该对照只说明合成样例的规则差异，无法推断正式案例增益。

适用边界为可在内存中装入的平面表。多层表头、跨表关联、复杂的指标联动和按可靠性择优需按工单另写适配层并复核。定制时扩充对应回归用例，保留版本、输入摘要和原始行定位。
