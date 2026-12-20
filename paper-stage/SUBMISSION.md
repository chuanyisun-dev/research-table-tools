# Paper Stage 1.0

## 好任务

将一篇可读的学术 PDF 转成给定模板中的可讲述报告。使用者提供受众、时间、页数和可编辑 PPTX 母版。核心问题是把结论压缩到少量页面时，仍能逐页回答数字、图表、限制与讲解依据来自哪里。适合组会、课堂与短会议报告。人工或执行智能体负责语义判断，本包承担可重复的检查和排版。

## 好作品

在独立工作目录使用 Python 3.10 以上版本，从 PyPI 安装 python-pptx 1.0.2、PyMuPDF 1.24 以上和 Pillow。可用 LibreOffice 的 soffice 或 PowerPoint 导出。安装和使用第三方工具须遵循各自许可，本仓库不分发这些库、真实论文或第三方模板。示例原文及数值均为自制合成数据。脚本使用 python-pptx 的内部接口处理版式与原有示例页，升级后请复测。

最小运行示例，在本目录执行

    python -B test_stage.py -v
    python -B test_stage.py demo trial
    python -B inspect_render.py trial/result

第三条需要本地 LibreOffice。使用 PowerPoint 时先把 trial/result/talk.pptx 导出为 trial/result/talk.pdf，再执行 python -B inspect_render.py trial/result trial/result/talk.pdf 。所有输出目录须是新目录。示例输出包括三页 talk.pptx、sources.json 和 binding.json；导出核查后另有逐页 PNG 与 render.json。

### 新材料

    python -B stage.py scan paper.pdf template.pptx index
    python -B stage.py build paper.pdf template.pptx plan.json run
    python -B inspect_render.py run

SKILL.md 安排全文阅读、证据决策和交付。evidence.py 以物理页和原文片段核对计划。stage.py 读取模板、写入可编辑标题和正文、原生表格或等比图像与演讲者备注。inspect_render.py 读取真实 PDF，对照应出现的文字，报告可能的碰撞、边界和小字。打开渲染图是最后一道检查。

以 trial/plan.json 为结构示例。顶层 audience 为受众，count 是确切页数，seconds 是时长上限，min_pt 为导出小字提示阈值，默认 11。slides 依次列出各页。master 和 layout 从 0 起，title_idx、body_idx、media_idx 来自布局清单的占位符标识。title 是标题，body 是短句数组，notes 是讲解，limit 是边界，seconds 是正秒数。sources 每项含从 1 起的 page、位置说明 where 和逐字引文 quote。标题与正文默认继承主题，可设 title_pt、body_pt。

媒体栏可用二维字符串数组 table 或 crop，二选一，另填 caption。crop 含 page 和 box，矩形为未旋转 PDF 的左、上、右、下坐标，单位为磅。脚本会换算显示旋转。裁片内部的文字不可编辑。可设 row_pt、table_pt 和 caption_pt。表格行数过多时按任务重排。素材与文字须由使用者合法提供。已有示例幻灯片默认拒绝整体替换；仅在确认是可替换样例后设 replace_examples 为 true，原文件保持不变。

## 好效果

合成测试有 3 页，预算 80 秒，计划 75 秒。包括模板封面、一张原生表格、一张从模拟论文裁出的图和逐页备注。在本机 PowerPoint 实际打开并导出 PDF 后，逐页回读未发现应有文字缺失、字号低于 11 磅、边缘越界或超过阈值的文字重叠。根据第一次预览缩减了表格行高，增大测试图的标注后再次渲染。尚未在其他机器验证显示一致性。

10 项测试含母版和原生表格回读、错单位、错数字、错图号、同号图表混用、超时、虚构引文、占位符冲突、旋转裁片及保护已有页。把表 1 写成图 1，单纯核对数字不会发现，增加类型核对后会中止。数值检查按页汇集引文中的常用数字和单位，不能识别全部学科符号或证明语义关系。扫描件、跨栏表格与 OCR 错误均需复核，不能为通过检查而扩大引文范围。未估计正式评分。
