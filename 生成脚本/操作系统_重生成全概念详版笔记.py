import html
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import 操作系统_第一阶段生成 as phase1

ROOT = Path(r"C:\Users\illg0\Desktop\first\概念")
TEXTBOOK_JSON = Path("D:/\u64cd\u4f5c\u7cfb\u7edf \u65b9\u654f(1).pdf_by_PaddleOCR-VL-1.6.json")
OUT_SUMMARY = ROOT / "os_full_book_concept_summary.md"


def clean(text):
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("\u3000", " ")
    return re.sub(r"\s+", " ", text).strip()


def split_sentences(text):
    parts = re.split(r"(?<=[。；！？])", text)
    return [p.strip() for p in parts if p.strip()]


def excerpt(text, limit):
    text = clean(text)
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def page_number_for(page, index):
    return phase1.page_number_for(page, index)


def normalize_title(text):
    text = clean(text)
    text = re.sub(r"^#+\s*", "", text)
    text = text.strip(" #")
    return text


def title_level(text):
    t = normalize_title(text)
    if re.search(r"第\s*\d+\s*章|第[一二三四五六七八九十]+\s*章", t):
        return 1
    if re.match(r"^\d+\.\d+(\.\d+)?\s+", t):
        return 2
    if re.match(r"^\d+[）).、]\s*", t):
        return 3
    if len(t) < 28:
        return 3
    return 0


def is_exercise_like(text):
    if "习题" in text and len(text) < 80:
        return True
    if re.match(r"^\d+[.、]\s*.*[？?]\s*$", text):
        return True
    if text.startswith("参考文献"):
        return True
    return False


def is_substantive_block(text, label):
    if not text or len(text) < 8:
        return False
    if label in {"header", "footer", "header_image", "footer_image", "number", "image"}:
        return False
    if "....." in text:
        return False
    if is_exercise_like(text):
        return False
    if re.fullmatch(r"[.·\-\s\d]+", text):
        return False
    return True


def concept_name(text, label, seq):
    t = normalize_title(text)
    if "title" in label and len(t) <= 60:
        return t
    patterns = [
        r"所谓([^，。；：]{2,30})",
        r"把([^，。；：]{2,30})称为([^，。；：]{2,30})",
        r"称为([^，。；：]{2,30})",
        r"定义为([^，。；：]{2,30})",
        r"([A-Za-z][A-Za-z0-9_/\-\[\]]{1,20})",
    ]
    for pat in patterns:
        m = re.search(pat, t)
        if m:
            val = m.group(m.lastindex or 1)
            val = re.sub(r"^[的为是\s]+", "", val).strip()
            if 2 <= len(val) <= 32:
                return val
    if "：" in t:
        left = t.split("：", 1)[0].strip()
        if 2 <= len(left) <= 32:
            return left
    if "是指" in t:
        left = t.split("是指", 1)[0].strip()
        if 2 <= len(left) <= 32:
            return left
    if "包括" in t:
        left = t.split("包括", 1)[0].strip()
        if 2 <= len(left) <= 32:
            return left
    return f"概念点 {seq:04d}：{excerpt(t, 24)}"


def classify(text, label):
    t = text
    if label in {"table", "chart"}:
        return "表格/结构"
    if label in {"display_formula", "formula"}:
        return "公式/计算"
    if label == "algorithm":
        return "算法/程序"
    if "算法" in t:
        return "算法"
    if any(k in t for k in ["定义", "是指", "所谓", "称为"]):
        return "定义"
    if any(k in t for k in ["特点", "特征", "优点", "缺点", "优势", "问题"]):
        return "特征"
    if any(k in t for k in ["步骤", "过程", "首先", "然后", "最后"]):
        return "过程"
    if any(k in t for k in ["条件", "原因", "目的", "作用"]):
        return "原理"
    return "说明"


def detailed_explanation(text, kind):
    sentences = split_sentences(text)
    if kind == "公式/计算":
        return "这是需要按符号含义逐项理解的公式或计算关系。复习时要先确认每个变量代表的对象，再按教材给出的等式或推导顺序列式，避免只背结果。"
    if kind == "表格/结构":
        return "这是教材用表格或结构化形式给出的知识点。复习时应把行、列或字段之间的对应关系读出来，重点掌握对象、属性、状态、指针或数量之间的关系。"
    if kind == "算法/程序":
        return "这是偏过程或程序化的知识点。复习时不要只记名称，要能按输入条件、处理步骤、状态变化和输出结果复述完整流程。"
    if not sentences:
        return "该知识点需要结合所在章节理解其作用、适用场景和与相邻概念的区别。"
    if len(sentences) == 1:
        base = sentences[0]
        if "是指" in base or "定义" in base or "称为" in base:
            return "这是一条定义性概念，核心是把名称、对象和作用边界对应起来。理解时要抓住定义中的限定词，尤其是适用对象、管理对象和执行条件。"
        return "这一概念说明教材中的一个具体机制或事实。复习时要把它放回所在章节，理解它解决什么问题、依赖哪些条件、会影响哪些系统行为。"
    selected = sentences[:3]
    return "教材这里包含多个层次：第一，" + selected[0].rstrip("。；") + "；第二，" + selected[1].rstrip("。；") + ("；第三，" + selected[2].rstrip("。；") if len(selected) > 2 else "") + "。复习时应按这些层次整理为“对象-机制-结果”的关系。"


def exam_hint(text, kind):
    t = text
    hints = []
    if any(k in t for k in ["不", "不同", "区别", "相比", "优点", "缺点"]):
        hints.append("适合出比较题或判断改错题，注意限定条件。")
    if any(k in t for k in ["算法", "步骤", "过程", "队列", "分配", "调度"]):
        hints.append("适合出流程题或小计算题，答题时要写过程。")
    if any(k in t for k in ["表", "结构", "指针", "字段", "控制块"]):
        hints.append("适合考结构字段、层次关系和指针指向。")
    if any(k in t for k in ["时间", "公式", "平均", "率", "地址", "页", "段", "磁盘"]):
        hints.append("适合考公式、地址转换或性能计算。")
    if any(k in t for k in ["UNIX", "Windows", "Linux", "NFS", "Mach", "QNX"]):
        hints.append("属于系统实例或冷门实例，常作为选择/填空的干扰项来源。")
    if not hints:
        if kind in {"定义", "特征"}:
            hints.append("适合考选择、填空或简答中的精确表述。")
        else:
            hints.append("可作为理解题背景，重点掌握它与上下文概念的关系。")
    return " ".join(hints)


def build_entries():
    data = json.loads(TEXTBOOK_JSON.read_text(encoding="utf-8"))
    entries = []
    chapter = "前言与目录"
    section = "未分节内容"
    subsection = ""
    seq = 1
    for data_index, page in enumerate(data):
        page_no = page_number_for(page, data_index)
        parsing = page.get("prunedResult", {}).get("parsing_res_list", [])
        for res_index, block in enumerate(parsing):
            label = block.get("block_label", "")
            text = clean(block.get("block_content", ""))
            if not text:
                continue
            if "title" in label:
                title = normalize_title(text)
                lvl = title_level(title)
                if lvl == 1:
                    chapter = title
                    section = "章导入"
                    subsection = ""
                elif lvl == 2:
                    section = title
                    subsection = ""
                elif lvl == 3:
                    subsection = title
                continue
            if not is_substantive_block(text, label):
                continue
            # Exclude pure book navigation, but keep chapter introductions because they name concepts.
            if label == "content" and len(text) > 120 and "....." in text:
                continue
            kind = classify(text, label)
            name = concept_name(text, label, seq)
            entries.append(
                {
                    "seq": seq,
                    "chapter": chapter,
                    "section": section,
                    "subsection": subsection,
                    "name": name,
                    "kind": kind,
                    "page": page_no,
                    "position": f'data[{data_index}]["prunedResult"]["parsing_res_list"][{res_index}]',
                    "block_id": block.get("block_id"),
                    "label": label,
                    "source": excerpt(text, 240),
                    "explain": detailed_explanation(text, kind),
                    "hint": exam_hint(text, kind),
                }
            )
            seq += 1
    return data, entries


def make_markdown(data, entries):
    lines = [
        "# 《操作系统》整本书全概念详版笔记",
        "",
        f"- 来源：`D:/操作系统 方敏(1).pdf_by_PaddleOCR-VL-1.6.json`",
        f"- JSON 页数：{len(data)}",
        f"- 覆盖条目：{len(entries)}",
        "- 覆盖策略：覆盖教材 OCR 中可识别的正文、表格、公式、算法和冷门系统实例；过滤目录点线、页眉页脚、纯图片占位和明显习题问句。",
        "- 使用方式：先按“章节主线”建立框架，再逐条看“概念卡片”；每条都带页码和 JSON 位置，可回到 OCR 原文核查。",
        "",
        "## 章节主线总览",
        "",
        "- 操作系统概述：定义、地位、特征、发展类型、资源管理观点、虚拟机、客户机/服务器、单内核与微内核、UNIX/Windows 等实例。",
        "- 作业管理与用户接口：作业、作业步、JCB、作业调度、系统调用、访管指令、GUI、用户管理和配置管理。",
        "- 进程管理：进程、PCB、状态转换、同步互斥、信号量、经典 PV 问题、进程通信、线程、UNIX/Windows 进程线程模型。",
        "- 死锁：定义、产生原因、四个必要条件、预防、避免、安全状态、资源分配图、检测和解除。",
        "- 存储管理：分区、分页、分段、段页式、虚拟存储、页面置换、UNIX/Windows 存储管理实例。",
        "- 文件系统：文件逻辑结构、物理结构、目录、FCB、空闲空间管理、索引结点、UNIX 文件系统。",
        "- 设备管理：I/O 系统结构、程序控制 I/O、中断、DMA、通道、设备分配、缓冲、SPOOLing、磁盘调度。",
        "- 系统实例与网络/分布式系统：UNIX、Windows、Linux、NFS、网络操作系统、分布式操作系统、分布式通信、分布式互斥和死锁。",
        "",
        "## 全概念详解",
        "",
    ]
    current_chapter = None
    current_section = None
    current_subsection = None
    for e in entries:
        if e["chapter"] != current_chapter:
            current_chapter = e["chapter"]
            current_section = None
            current_subsection = None
            lines.append(f"## {current_chapter}")
            lines.append("")
        if e["section"] != current_section:
            current_section = e["section"]
            current_subsection = None
            lines.append(f"### {current_section}")
            lines.append("")
        if e["subsection"] and e["subsection"] != current_subsection:
            current_subsection = e["subsection"]
            lines.append(f"#### {current_subsection}")
            lines.append("")
        lines.append(f"##### {e['seq']:04d}. {e['name']} [{e['kind']}]")
        lines.append("")
        lines.append(f"- **教材要点**：{e['source']}")
        lines.append(f"- **详细解释**：{e['explain']}")
        lines.append(f"- **易混/冷门提醒**：{e['hint']}")
        lines.append(f"- **JSON 依据**：页码 {e['page']}；`{e['position']}`；block_id={e['block_id']}；block_label={e['label']}")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def main():
    if not OUT_SUMMARY.name.startswith("os_"):
        raise RuntimeError("Refuse to write non-os_ summary")
    data, entries = build_entries()
    OUT_SUMMARY.write_text(make_markdown(data, entries), encoding="utf-8")
    by_kind = defaultdict(int)
    for e in entries:
        by_kind[e["kind"]] += 1
    print(json.dumps(
        {
            "output": str(OUT_SUMMARY),
            "json_pages": len(data),
            "entries": len(entries),
            "by_kind": dict(sorted(by_kind.items())),
            "bytes": OUT_SUMMARY.stat().st_size,
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
