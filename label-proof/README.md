# Label Proof · 科研图双语校样

把此目录作为 Skill 安装。给 Agent 原图、目标位置与对象、逐字对照表、版本及字体规格。示例请求：“只将面板 B 蓝箭头上方的 Temprature 改成 Temperature (°C)，保留面板 A 和其他像素，仅交英文图及核对表。” 入口 SKILL.md 指导模型编辑、视觉复查和交付。平台文件以 case.json 为准。没有原图、可靠文案或可编辑的模型时说明缺失项。

## 可选排字工具

仅适用于允许脚本合成、背景已由模型修复且有矩形净空的水平标签。Python 3.9+ 与 Pillow 10+。按实际挂载路径运行，工作目录用可写临时目录。以下示意尺寸为 640 × 240，plate 是对齐的无字底片，不能把含字结果当底片。字体路径换成环境中符合要求的文件。

    python -B /skills/weekly-skill/proof.py plan.json candidate.png

    {
      "original":"source.png", "plate":"clean.png",
      "font":"font.ttc", "min_px":18, "max_px":30,
      "protect":[[304,106,336,224]],
      "labels":[{"id":"B1","erase":[244,36,350,65],"box":[85,8,555,100],
                 "align":"center","color":"#15253B","lines":["温度 (°C)","Temperature (°C)"]}]
    }

所有坐标为原图像素，左上为零，右下不含。erase 紧包旧字含抗锯齿边，box 为批准的新排版区。protect 枚举禁碰矩形。逐行提供已核实的文案。align 可取 left、center、right。工具在给定范围寻找全组共同最大整数字号。固定字号令上下限相同。结果必须用新 PNG 路径，标准输出为绘制记录。失败后修正坐标或语义分行，不能绕过保护区。工具不识别底片残字、字库缺字或错配对象，须看图复核。不适合旋转文字、曲线交叠、多个字体层级或矢量编辑。只对保存的无损 PNG 保证矩形并集外的解码 RGBA 一致。

在本目录运行 python -B demo.py 字体文件路径，使用合成图与临时目录验证排字，不调用模型。
