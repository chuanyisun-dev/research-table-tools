# Deck Revise 1.0

## 好任务

组会前发现结果页需要换一种说法。导师要求把比较写进标题，备注解释小样本限制，表头再短一些。重做全稿可能影响母版和未授权页面。工具把内容依据、修改范围和实际显示分开检查。

## 好作品

阅读 SKILL.md。推荐 Python 3.10+、python-pptx 1.0.2、PyMuPDF 1.24+、Pillow、lxml；导出使用 LibreOffice 或另传 PowerPoint 实际导出 PDF。全程可离线。生成复用本人 Paper Stage 的索引、布局、原生表格与渲染检查。本题新增按原稿摘要和文本片段双重定位的局部编辑、按标签绑定数据、包内部件比较以及同一页 ID 的渲染差异。原稿保留用于回退。每轮使用新目录。

在本目录运行以下合成示例，输出仅作接口示范。

    python -B -m unittest discover
    python -B test_edit.py demo sample
    python -B revise.py index sample/result/talk.pptx map.json
    python -B revise.py patch sample/result/talk.pptx sample/v1.json replay
    python -B compare.py sample/result/talk.pptx sample/v2/talk.pptx review

sample 含可复用的合成论文、母版、计划与两轮补丁。预期第 1 页介绍试验，第 2 页引用表 1，修改标题及讲稿后再改表头，原生数据仍为 42 ms 和 36 ms，第 3 页保留图 1 与局限。diff.json 提供版本与修改明细。review/compare.json 给出部件、像素和字体检查。示例只覆盖基础布局。复杂对象、无原文层扫描件及非直接数值表达需人工适配。脚本不自动判断因果、翻译准确性和受众适配程度。

## 好效果

在同一合成稿上用 PowerPoint 实际导出初稿及两个修订版本。初稿到第一版仅第 2 页正文和备注两个 XML 部件变化，其余 50 个部件内容摘要一致。第二轮只改一个页面部件。初稿到末稿以每点 1.5 像素栅格化，第 1 和第 3 页逐像素相同，第 2 页发生变化。19 项本地测试覆盖生成、错误数据、版本冲突、重复目标与引用。交换组别后数字集合不变，普通集合校验无法区分，开启 bindings 后测试拒绝了这一反例。未测量真实用户节时量，未运行平台正式案例或基础 Agent 对照。
