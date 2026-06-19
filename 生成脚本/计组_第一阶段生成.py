import json
import os
import re
from pathlib import Path

ROOT = Path(r"C:\Users\illg0\Documents\概念")
JSON_FILES = [
    r"D:\1_PDFsam_计算机组成与系统结构（第二版）.pdf_by_PaddleOCR-VL-1.6.json",
    r"D:\140_PDFsam_计算机组成与系统结构（第二版）.pdf_by_PaddleOCR-VL-1.6.json",
    r"D:\266_PDFsam_计算机组成与系统结构（第二版）.pdf_by_PaddleOCR-VL-1.6.json",
    r"D:\390_PDFsam_计算机组成与系统结构（第二版）.pdf_by_PaddleOCR-VL-1.6.json",
]


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text or "")
    text = text.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    return re.sub(r"\s+", " ", text).strip()


def load_blocks():
    blocks = []
    for path in JSON_FILES:
        name = os.path.basename(path)
        start_page = int(name.split("_")[0])
        data = json.load(open(path, encoding="utf-8"))
        for data_index, page in enumerate(data):
            printed_page = None
            parsing = page.get("prunedResult", {}).get("parsing_res_list", [])
            for block in parsing:
                if block.get("block_label") == "number":
                    page_text = clean(block.get("block_content"))
                    if page_text.isdigit():
                        printed_page = page_text
                        break
            for res_index, block in enumerate(parsing):
                label = block.get("block_label", "")
                if label in {"header", "header_image", "footer", "footer_image", "number"}:
                    continue
                text = clean(block.get("block_content"))
                if not text:
                    continue
                blocks.append(
                    {
                        "text": text,
                        "file": name,
                        "pdf_page": start_page + data_index,
                        "printed_page": printed_page or str(start_page + data_index),
                        "data_index": data_index,
                        "res_index": res_index,
                        "block_id": block.get("block_id"),
                        "label": label,
                    }
                )
    return blocks


def bad_source(text: str, label: str) -> bool:
    if "title" in label and label != "table":
        return True
    if re.match(r"^\d+\.\d+\s", text):
        return True
    if text.startswith("可供选择的答案"):
        return True
    if len(text) < 20:
        return True
    return False


def pick(blocks, keywords: str, prefer: str = ""):
    terms = keywords.split()
    preferred = prefer.split()
    candidates = []
    for block in blocks:
        text = block["text"]
        score = sum(1 for term in terms if term.lower() in text.lower())
        if score == 0:
            continue
        score += sum(2 for term in preferred if term.lower() in text.lower())
        penalty = 0
        if bad_source(text, block["label"]):
            penalty += 3
        if "例 " in text or text.startswith("例"):
            penalty += 1
        if "习题" in text or "试" in text[:20]:
            penalty += 2
        candidates.append((score, -penalty, -min(len(text), 500), block))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (-item[0], -item[1], -item[2]))
    for _, _, _, block in candidates[:30]:
        if not bad_source(block["text"], block["label"]):
            return block
    return candidates[0][3]


TOPICS = [
    ("数据表示与运算", "定点整数与定点小数", "定点整数 定点小数", "小数点 位置 固定"),
    ("数据表示与运算", "原码、反码、补码、移码表示", "原码 反码 补码 移码", "特点 归纳"),
    ("数据表示与运算", "8 位机器数真值范围", "8位 不同编码 真值范围", "表2.1"),
    ("数据表示与运算", "浮点数一般格式：阶码与尾数", "尾数 阶码 浮点数 编码", ""),
    ("数据表示与运算", "补码规格化尾数范围", "规格化 尾数 补码 数值范围", ""),
    ("数据表示与运算", "IEEE 754 单精度格式", "IEEE 754 单精度", "符号 阶码 尾数"),
    ("数据表示与运算", "IEEE 754 阶码偏置 127", "阶码 真值 e-127", "127"),
    ("数据表示与运算", "浮点加减：对阶与尾数加减", "浮点数 加减 对阶 尾数", ""),
    ("数据表示与运算", "浮点运算溢出判断", "规格化数 阶码 溢出 判断", ""),
    ("数据表示与运算", "加法器进位与行波进位缺点", "行波 进位 加法器", ""),
    ("数据表示与运算", "Booth 补码乘法", "Booth 补码 乘法", "布斯"),
    ("数据表示与运算", "阵列乘法器", "阵列乘法器", ""),
    ("数据表示与运算", "海明校验位数", "海明码 校验位数", "最少"),
    ("数据表示与运算", "汉字与 UTF-8 编码", "汉字 UTF-8 编码", "三个字节"),
    ("存储系统", "SRAM 与 DRAM", "SRAM DRAM", "随机读写存储器"),
    ("存储系统", "ROM、PROM、EPROM、EEPROM、Flash", "EEPROM Flash EPROM", ""),
    ("存储系统", "存储芯片容量扩展与地址线", "存储器 容量 地址线 数据线", ""),
    ("存储系统", "多体交叉存储器目的", "多体交叉存储器 提高 主存 速度", ""),
    ("存储系统", "局部性原理与 Cache", "局部性 原理 Cache", ""),
    ("存储系统", "Cache 是主存内容副本", "Cache 主存 拷贝", ""),
    ("存储系统", "直接映射地址结构", "直接映射 主存地址 块内地址", ""),
    ("存储系统", "全相联映射", "全相联 地址映射", "任意"),
    ("存储系统", "组相联映射与索引字段", "组相联 索引 块内地址", ""),
    ("存储系统", "Cache 命中率定义", "命中率 定义 Cache", ""),
    ("存储系统", "Cache 平均访问时间公式", "Cache 访问时间 主存 访问时间 命中率", "平均访问时间"),
    ("存储系统", "虚拟存储器作用", "虚拟存储器 主存 虚存", "局部性"),
    ("存储系统", "虚拟地址到物理地址变换", "虚拟地址 物理地址 页表", ""),
    ("存储系统", "RAID 技术", "RAID 磁盘", ""),
    ("存储系统", "磁盘性能指标与访问时间", "硬盘 平均访问时间 转速 数据传输率", ""),
    ("存储系统", "寻道时间、旋转延迟、传输时间", "寻道时间 旋转延迟 数据传输时间", ""),
    ("存储系统", "连续/随机分布访问时间", "磁盘 连续 随机 存储 文件", ""),
    ("存储系统", "磁记录方式 NRZ/NRZ1/FM/MFM", "NRZ NRZ1 FM MFM 自同步", ""),
    ("指令系统", "指令格式：操作码与地址码", "指令 操作码 地址码", ""),
    ("指令系统", "零/一/二/三地址指令", "零地址 一地址 二地址 三地址", ""),
    ("指令系统", "扩展操作码设计原则", "扩展操作码 设计原则", ""),
    ("指令系统", "平均操作码长度", "平均操作码长度 扩展操作码", ""),
    ("指令系统", "寻址方式", "寻址方式 操作数 地址", ""),
    ("指令系统", "PC 相对寻址", "程序计数器 地址偏移量", ""),
    ("指令系统", "CALL/RET/POP 等指令微流程依据", "POP CALL RET Mread", ""),
    ("指令系统", "CISC 与 RISC 特点", "CISC RISC 特点", ""),
    ("指令系统", "Load/Store 结构", "Load Store 指令 访问 主存", ""),
    ("CPU 与控制器", "CPU 中 PC/IR/MAR/MDR/ALU 等部件", "PC IR MAR MDR ALU", ""),
    ("CPU 与控制器", "指令周期、CPU 周期、节拍周期", "指令周期 CPU 周期 节拍周期", ""),
    ("CPU 与控制器", "微操作与微命令", "微操作 微命令", ""),
    ("CPU 与控制器", "微程序控制器基本思想", "微程序 控制器 控制存储器", ""),
    ("CPU 与控制器", "微指令格式与下地址字段", "微指令 操作控制 下地址", ""),
    ("CPU 与控制器", "水平型与垂直型微指令", "水平型微指令 垂直型微指令", ""),
    ("CPU 与控制器", "字段译码法", "字段译码法 字段 组织", ""),
    ("CPU 与控制器", "微命令相容/互斥", "相容 互斥 微命令", ""),
    ("CPU 与控制器", "控制存储器容量计算", "控制存储器容量 微指令长度", ""),
    ("CPU 与控制器", "AC 控制位与微地址字段", "分支控制 AC 跳转地址字段", ""),
    ("CPU 与控制器", "硬布线与微程序控制器比较", "微程序控制器 硬布线控制器 比较", ""),
    ("总线与 I/O", "总线分类与系统总线", "总线 数据总线 地址总线 控制总线", ""),
    ("总线与 I/O", "总线带宽计算", "总线带宽 时钟频率 数据位", ""),
    ("总线与 I/O", "集中式总线仲裁三方式", "集中式仲裁 菊花链 轮询 独立请求", ""),
    ("总线与 I/O", "菊花链 BR/BG/BB", "菊花链 BR BG BB", ""),
    ("总线与 I/O", "轮询/计数查询仲裁接线", "轮询 计数 BR BG", ""),
    ("总线与 I/O", "独立请求仲裁接线数", "独立请求 2n BR BG", ""),
    ("总线与 I/O", "程序查询/中断/DMA/I/O通道", "程序查询 中断 DMA 通道", ""),
    ("总线与 I/O", "DMA 工作过程", "DMA 传输 结束 DMAC", ""),
    ("总线与 I/O", "DMA 请求本质与中断响应时机", "DMA 请求 总线使用权 中断 请求 程序控制权", "CPU周期 指令周期"),
    ("流水线技术", "流水线功能段与时空图", "流水线 功能段 时空图", ""),
    ("流水线技术", "吞吐率、加速比、效率", "吞吐率 加速比 效率", ""),
    ("流水线技术", "最大吞吐率与瓶颈段", "最大吞吐率 瓶颈", ""),
    ("流水线技术", "结构相关、数据相关、控制相关", "结构冒险 数据冒险 控制冒险", ""),
    ("流水线技术", "RAW、WAR、WAW", "RAW WAR WAW 数据冒险", ""),
    ("流水线技术", "转发/旁路与互锁气泡", "转发 旁路 停顿", ""),
    ("流水线技术", "分支控制冒险处理", "分支 控制冒险 停顿", ""),
    ("流水线技术", "静态/动态流水线", "静态流水线 动态流水线", ""),
    ("流水线技术", "单功能/多功能流水线", "单功能流水线 多功能流水线", ""),
    ("并行处理与多处理器", "CPI 与 IPC", "CPI IPC", ""),
    ("并行处理与多处理器", "多发射、VLIW、超标量", "多发射 VLIW 超标量", ""),
    ("并行处理与多处理器", "多核与多线程", "多核 多线程", ""),
    ("并行处理与多处理器", "SMP 对称多处理器", "对称多处理器 SMP", ""),
    ("并行处理与多处理器", "互连网络基本概念", "互连网络 基本概念", ""),
    ("并行处理与多处理器", "2x2 开关连接方式", "2×2 交换开关 四种 状态", ""),
    ("并行处理与多处理器", "Amdahl 定律", "Amdahl 定律", ""),
]

OVERRIDES = {
    "Cache 平均访问时间公式": ("140_PDFsam_计算机组成与系统结构（第二版）.pdf_by_PaddleOCR-VL-1.6.json", 14, 4),
    "Amdahl 定律": ("1_PDFsam_计算机组成与系统结构（第二版）.pdf_by_PaddleOCR-VL-1.6.json", 34, 5),
}


def write_template_analysis():
    text = """# 计组试卷图片模板分析

## 输入与可辨识度

- 已从 `D:/计组试卷图片模板合集.docx` 的 `word/media/` 中提取 34 张图片，主要是多套《计算机组成与系统结构》期末卷照片，也混有少量答案页、局部页和手机截图。
- 大多数图片可辨认题型、分值和问法；个别横拍、倾斜、遮挡或过暗页面只用于风格参考，不强行还原原题。
- 本分析只用于模仿考试形态，不作为知识依据。后续命题依据以教材 OCR JSON 为准。

## 共同题型结构

- 试卷总分通常为 100 分，考试时间常见为 120 分钟。
- 客观题占比较高：常见单项选择题 10-15 小题，每题 2 分，约 20-30 分；题干短，选项四择一，强调概念边界和简单计算。
- 填空题常为 15-20 空，每空 1 分；常考精确术语、公式参数、字段位数、响应时机、技术名称。
- 主观题通常由简答题和综合题组成：简答题偏“列举特点/比较方式/说明过程”，综合题偏 Cache、浮点、微操作、流水线、磁盘、扩展操作码。
- 综合计算题常分小问，先问格式划分或基本参数，再问映射/命中/性能/结论，给分点清晰。

## 选择题风格

- 问法短促，常用“下列选项中不属于/正确的是/最快的是/决定于/最短的是”。
- 迷惑项多来自相邻概念：如机器字长、指令字长、地址空间、总线宽度；指令周期、CPU 周期、节拍周期、时钟周期；直接/全相联/组相联。
- 常见考点包括：机器数表示、IEEE 754 尾数表示、Cache 映射冲突、PC 位数、寻址速度、Booth 法、总线带宽、DMA 与中断、RISC/CISC、流水线吞吐、并行处理。
- 难度以基础到中等为主，少数选择题带一步计算，如总线带宽、Cache 命中率、浮点范围。

## 填空题风格

- 一空通常对应一个明确名词或数值，不鼓励长句作答。
- 常见题干形态：给出十六进制机器数填真值；给出芯片规格填片数或最低地址；给出系统行为填技术目的；给出响应场景填“指令周期结束/CPU 周期结束”。
- 高频模板：局部性原理、RAID 技术、互连网络定义、RAW/WAR/WAW、扩展操作码、补码规格化范围、虚拟存储器目的、Cache 目的、多体交叉存储器目的。

## 简答题风格

- 常见动词是“简述、比较、说明、画出、指出”。
- 答案一般要求 3-5 个要点，重在结构化列举而不是大段论述。
- 高频主题：集中式总线仲裁方式比较、RISC 特点、SMP 特点、DMA 工作过程、Cache 映射方式比较、微程序控制器思想、虚拟存储器作用、多发射/VLIW/超标量比较。

## 典型计算题风格

- Cache 题：给 Cache 容量、块大小、主存容量或地址，要求地址字段划分、块号映射、命中判断、命中率/平均访问时间。直接映射题尤其常见。
- IEEE 754 / 浮点题：给定阶码位数、尾数字段和编码方式，要求写机器格式、对阶、尾数加减、规格化、舍入和溢出判断。
- 磁盘题：给转速、平均寻道时间、扇区数、扇区大小、文件大小，比较连续分布与随机分布访问时间。
- 流水线题：给功能段或指令序列，要求画时空图，计算实际吞吐率、加速比、效率，或判断数据/控制/结构相关并插入气泡。
- 微操作题：给 POP、ADD、SUB、MOV、LOAD/STORE 等指令，要求列节拍微操作和微命令，或判断字段译码中控制信号能否放同一字段。

## 难度层次

- 基础层：术语识别、位数/字段定义、周期大小关系、存储器类型、总线分类。
- 中等层：机器数转换、Cache 地址划分、总线带宽、DMA/中断差异、RISC/CISC 比较。
- 较难层：IEEE 754 运算、扩展操作码设计、微命令字段译码、流水线时空图、磁盘连续/随机访问时间。

## 常见易错点

- 混淆 Cache 平均访问时间公式，把未命中访问时间少算 Cache 访问。
- 把组相联地址中的“路号/组内块号”误认为来自主存地址字段。
- 把中断响应时机与 DMA 响应时机混淆。
- 把互斥微命令与相容微命令的字段安排规则反过来。
- 浮点加减漏写对阶、规格化、舍入或溢出判断。
- 静态双功能流水线误按动态流水线交叉安排。
- 扩展操作码设计时漏掉地址字段长度对可编码条数的影响。
- 磁盘随机分布访问时间漏乘扇区数，或把平均旋转等待与整圈旋转时间混用。
"""
    (ROOT / "exam_template_analysis.md").write_text(text, encoding="utf-8")


def write_source_map(blocks):
    by_position = {(block["file"], block["data_index"], block["res_index"]): block for block in blocks}
    rows = []
    missing = []
    for module, topic, keywords, prefer in TOPICS:
        if topic in OVERRIDES:
            block = by_position.get(OVERRIDES[topic])
        else:
            block = pick(blocks, keywords, prefer)
        if block is None:
            missing.append((module, topic, keywords))
        else:
            source = block["text"][:120].replace("|", "\\|")
            rows.append((module, topic, block, source))

    lines = [
        "# 教材知识源映射表",
        "",
        "说明：页码优先使用 OCR 页面中的印刷页码；若未识别到印刷页码，则使用 PDF 切片起始页推算页。以下条目均来自教材 JSON 正文、表格或公式块，供后续命题追溯使用。",
        "",
        "| 模块 | 知识点 | JSON 文件 | 页码 | JSON 位置 | block_id | source_text |",
        "|---|---|---|---:|---|---:|---|",
    ]
    for module, topic, block, source in rows:
        pos = f'data[{block["data_index"]}]["prunedResult"]["parsing_res_list"][{block["res_index"]}]'
        lines.append(
            f'| {module} | {topic} | {block["file"]} | {block["printed_page"]} | {pos} | {block["block_id"]} | {source} |'
        )
    if missing:
        lines.extend(["", "## 待人工复核或补充检索", ""])
        for module, topic, keywords in missing:
            lines.append(f"- {module} / {topic}：关键词 `{keywords}` 未自动定位到足够可靠的正文块。")

    (ROOT / "knowledge_source_map.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(rows), len(missing)


if __name__ == "__main__":
    all_blocks = load_blocks()
    write_template_analysis()
    mapped, missing_count = write_source_map(all_blocks)
    print(f"blocks={len(all_blocks)} mapped={mapped} missing={missing_count}")
