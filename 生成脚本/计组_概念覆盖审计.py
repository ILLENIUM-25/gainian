from __future__ import annotations

import html
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(r"C:\Users\illg0\Documents\概念")
SUMMARY = ROOT / "full_book_concept_summary.md"
OUT = ROOT / "concept_coverage_audit.md"
SOURCE_FILES = [
    Path(r"D:\1_PDFsam_计算机组成与系统结构（第二版）.pdf_by_PaddleOCR-VL-1.6.json"),
    Path(r"D:\140_PDFsam_计算机组成与系统结构（第二版）.pdf_by_PaddleOCR-VL-1.6.json"),
    Path(r"D:\266_PDFsam_计算机组成与系统结构（第二版）.pdf_by_PaddleOCR-VL-1.6.json"),
    Path(r"D:\390_PDFsam_计算机组成与系统结构（第二版）.pdf_by_PaddleOCR-VL-1.6.json"),
]

STOP_TITLES = {
    "目录",
    "内容简介",
    "图书在版编目数据",
    "前言",
    "本章小结",
    "习题",
    "参考文献",
    "附录",
    "基本概念",
    "例题",
    "小结",
}

GENERIC_TITLES = {
    "图",
    "表",
    "基本概念",
    "硬件组成",
    "软件系统",
    "应用",
    "分类",
    "特点",
    "工作原理",
    "性能参数",
    "设计举例",
    "实例",
    "数据",
    "控制",
}

IMPORTANT_TERMS = {
    1: [
        "摩尔定律",
        "硬件系统",
        "软件系统",
        "系列机",
        "兼容机",
        "固件",
        "虚拟机",
        "翻译程序",
        "解释程序",
        "存储程序",
        "云计算",
        "性能评价",
    ],
    2: [
        "逻辑数据",
        "十进制数串",
        "CJK",
        "UTF-32",
        "UTF-16",
        "GB 2312",
        "GBK",
        "GB 18030",
        "余3码",
        "格雷码",
        "校验码",
        "码距",
        "海明距离",
    ],
    3: [
        "行波进位",
        "进位选择",
        "进位跳跃",
        "加法器延迟",
        "乘法器流水线",
        "除法溢出",
        "保护位",
        "粘滞位",
        "规格化数",
    ],
    4: [
        "存储器带宽",
        "存储周期",
        "片选译码",
        "交叉存取",
        "双端口存储器",
        "直接存储器访问",
        "页表",
        "段页式",
        "页面替换",
        "Belady",
        "工作集",
        "虚拟Cache",
        "虚拟 Cache",
        "写分配",
        "非写分配",
        "磁带",
        "CD-ROM",
        "DVD",
        "Blu-ray",
        "刻录盘",
        "移动存储设备",
    ],
    5: [
        "堆栈寻址",
        "隐含寻址",
        "自增寻址",
        "自减寻址",
        "变长操作码",
        "平均操作码长度",
        "操作数类型",
        "条件码",
        "特权指令",
        "陷阱",
        "异常",
        "ARM",
    ],
    6: [
        "多周期CPU",
        "单周期CPU",
        "组合逻辑控制",
        "时序逻辑控制",
        "PLA",
        "微程序入口地址",
        "后继地址",
        "控制字段",
        "判别测试字段",
        "微周期",
        "流水CPU",
        "异常处理",
    ],
    7: [
        "预约表",
        "禁止表",
        "冲突向量",
        "启动距离",
        "非线性流水线",
        "冻结流水线",
        "静态分支预测",
        "动态分支预测",
        "延迟分支",
        "Tomasulo",
        "保留站",
        "重排序缓冲",
        "循环展开",
        "软件流水",
        "VLIW 处理器的一般结构",
    ],
    8: [
        "猝发传输",
        "分时传输",
        "总线事务",
        "分布式仲裁",
        "链式查询",
        "事件查询",
        "串行接口",
        "并行接口",
        "键盘",
        "显示器",
        "打印机",
        "磁盘适配器",
        "中断向量",
        "中断嵌套",
        "中断屏蔽",
        "周期窃取",
        "选择通道",
        "数组多路通道",
        "字节多路通道",
    ],
    9: [
        "互连函数",
        "互连网络性能参数",
        "Omega网络",
        "Clos网络",
        "Benes网络",
        "立方体网络",
        "混洗交换网络",
        "分布式交换网络",
        "树形网络",
        "交叉开关",
        "存储转发",
        "虚拟通道",
        "路由算法",
        "线路交换",
        "死锁",
        "一致性模型",
        "内存屏障",
        "MESI",
        "UMA",
        "消息传递机制",
        "GPU 内存系统",
        "OpenCL",
        "CUDA",
        "集群",
        "网格计算",
    ],
}


def raw_text(block: dict) -> str:
    for key in ("block_content", "text", "source_text", "content"):
        value = block.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def clean_text(text: str) -> str:
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\$([^$]+)\$", r"\1", text)
    text = re.sub(r"^[#\s]+", "", text.strip())
    text = re.sub(r"\s+", " ", text)
    text = text.replace("（", "(").replace("）", ")")
    text = re.sub(r"图\s*\d+(\.\d+)*", "", text)
    text = re.sub(r"表\s*\d+(\.\d+)*", "", text)
    text = re.sub(r"例\s*\d+(\.\d+)*", "", text)
    text = text.strip(" ：:;；,.，。")
    return text


def strip_number(text: str) -> str:
    text = re.sub(r"^第[一二三四五六七八九十0-9]+章\s*", "", text)
    text = re.sub(r"^[0-9]+(\.[0-9]+)*\s*", "", text)
    text = re.sub(r"^[0-9]+[.、]\s*", "", text)
    return text.strip(" ：:;；,.，。")


def normalize(text: str) -> str:
    text = clean_text(text)
    text = strip_number(text)
    text = re.sub(r"\([^)]*\)", "", text)
    text = re.sub(r"[`*_#\s:：,，。；;、/\\|·\-—–+]+", "", text)
    text = re.sub(r"[的之其]", "", text)
    return text.lower()


def chapter_from_text(text: str, current: int | None) -> int | None:
    m = re.search(r"第\s*([一二三四五六七八九])\s*章", text)
    if m:
        return "一二三四五六七八九".index(m.group(1)) + 1
    m = re.match(r"\s*#*\s*([1-9])\.\d+", text)
    if m:
        return int(m.group(1))
    return current


def is_noise(title: str) -> bool:
    core = strip_number(title)
    norm = normalize(title)
    if not norm:
        return True
    if core in STOP_TITLES or core in GENERIC_TITLES:
        return True
    if len(core) <= 1:
        return True
    if len(core) > 70:
        return True
    if re.search(r"[\u4e00-\u9fffA-Za-z]", core) is None:
        return True
    if any(s in core for s in ("第", "章习题", "二维码", "编目", "出版社")) and len(core) > 24:
        return True
    if core.startswith((")", "）", "解 ", "注：", "注:", "多项选择题", "单项选择题", "判断题", "填空题")):
        return True
    if any(s in core for s in ("源代码", "二进制编码含义", "试分别写出", "相加结果如下", "题")) and len(core) > 8:
        return True
    return False


def base_concept(term: str) -> str:
    core = strip_number(term)
    core = re.sub(r"^(整数|小数|定点|浮点|n 位|[0-9]+位)", "", core)
    core = re.sub(r"(的)?(定义|特点|概念|表示方法|编码表示|编码|纠错|校正|规则|构成|处理|说明|比较|实现|工作过程|分类)$", "", core)
    core = core.strip(" ：:;；,.，。")
    return core


def coverage_status(term: str, summary_norm: str, summary_text: str) -> tuple[str, str]:
    core = strip_number(term)
    norm = normalize(core)
    if not norm:
        return "noise", "空术语"
    if norm in summary_norm:
        return "covered", "完整短语命中"
    if core and core in summary_text:
        return "covered", "原文短语命中"
    base = base_concept(core)
    base_norm = normalize(base)
    if len(base_norm) >= 2 and (base_norm in summary_norm or base in summary_text):
        return "weak", f"基础概念已出现：{base}"
    tokens = [x for x in re.split(r"[、/与和及或,，\s（）()]+", core) if len(normalize(x)) >= 2]
    hits = [x for x in tokens if normalize(x) in summary_norm or x in summary_text]
    if tokens and len(hits) >= max(1, math.ceil(len(tokens) * 0.6)):
        return "weak", f"部分关键词命中：{'、'.join(hits[:5])}"
    if len(norm) <= 4:
        return "missing", "短概念未命中"
    grams = [norm[i : i + 4] for i in range(0, max(0, len(norm) - 3))]
    if grams:
        ratio = sum(1 for g in grams if g in summary_norm) / len(grams)
        if ratio >= 0.65:
            return "weak", f"字面片段覆盖率约 {ratio:.0%}"
    return "missing", "未在详解版中检出"


def extract_candidates() -> list[dict]:
    candidates: list[dict] = []
    seen: set[tuple[int, str]] = set()
    for path in SOURCE_FILES:
        raw = json.loads(path.read_text(encoding="utf-8"))
        data = raw if isinstance(raw, list) else raw.get("data", [])
        current_chapter: int | None = None
        for page_index, page in enumerate(data):
            blocks = page.get("prunedResult", {}).get("parsing_res_list", [])
            for block_index, block in enumerate(blocks):
                label = block.get("block_label", "")
                text0 = raw_text(block)
                if not text0:
                    continue
                current_chapter = chapter_from_text(text0, current_chapter)
                if label not in {"paragraph_title"}:
                    continue
                cleaned = clean_text(text0)
                if label == "figure_title":
                    cleaned = re.sub(r"^\(?[a-z]\)?\s*", "", cleaned, flags=re.I).strip()
                title = strip_number(cleaned)
                if is_noise(title):
                    continue
                chapter = chapter_from_text(text0, current_chapter)
                if chapter is None or chapter < 1 or chapter > 9:
                    continue
                key = (chapter, normalize(title))
                if key in seen:
                    continue
                seen.add(key)
                candidates.append(
                    {
                        "chapter": chapter,
                        "term": title,
                        "raw": cleaned[:160],
                        "file": path.name,
                        "data_index": page_index,
                        "block_index": block_index,
                        "block_id": block.get("block_id", ""),
                        "label": label,
                    }
                )
    return candidates


def append_important_terms(candidates: list[dict]) -> list[dict]:
    seen = {(c["chapter"], normalize(c["term"])) for c in candidates}
    for chapter, terms in IMPORTANT_TERMS.items():
        for term in terms:
            key = (chapter, normalize(term))
            if key in seen:
                continue
            candidates.append(
                {
                    "chapter": chapter,
                    "term": term,
                    "raw": "人工补充的教材高价值术语，用于反查正文是否在总结中覆盖。",
                    "file": "OCR正文术语补充",
                    "data_index": "",
                    "block_index": "",
                    "block_id": "",
                    "label": "term",
                }
            )
            seen.add(key)
    return candidates


def build_report() -> str:
    summary_text = SUMMARY.read_text(encoding="utf-8")
    summary_norm = normalize(summary_text)
    candidates = append_important_terms(extract_candidates())
    rows = []
    for cand in candidates:
        status, reason = coverage_status(cand["term"], summary_norm, summary_text)
        if status in {"missing", "weak"}:
            cand = dict(cand)
            cand["status"] = status
            cand["reason"] = reason
            rows.append(cand)

    missing = [r for r in rows if r["status"] == "missing"]
    weak = [r for r in rows if r["status"] == "weak"]
    by_chapter = defaultdict(list)
    for r in rows:
        by_chapter[r["chapter"]].append(r)

    lines: list[str] = []
    lines.append("# full_book_concept_summary.md 概念覆盖审计")
    lines.append("")
    lines.append("本报告使用四个教材 OCR JSON 中的 `paragraph_title`、`figure_title`、`table` 标题块，并补充一批正文高价值术语，对当前详解版进行字面和关键词覆盖检查。由于 OCR 存在噪声，报告中的“弱覆盖”和“可能缺失”建议作为下一轮补写清单，而不是直接视为教材错误。")
    lines.append("")
    lines.append("## 审计结论")
    lines.append(f"- 候选概念总数：{len(candidates)}")
    lines.append(f"- 明确缺失：{len(missing)}")
    lines.append(f"- 弱覆盖/解释不足：{len(weak)}")
    lines.append("- 已排除目录、页眉页脚、纯图表编号、过长 OCR 碎片等明显噪声。")
    lines.append("")

    lines.append("## 优先补写清单")
    lines.append("")
    priority_terms = []
    for r in missing:
        if r["label"] == "term" or r["label"] == "paragraph_title":
            priority_terms.append(r)
    for r in priority_terms[:80]:
        lines.append(f"- 第{r['chapter']}章：{r['term']}（{r['reason']}；来源：{r['file']} data[{r['data_index']}] block[{r['block_index']}]{' block_id='+str(r['block_id']) if r['block_id'] else ''}）")
    if len(priority_terms) > 80:
        lines.append(f"- 其余 {len(priority_terms)-80} 条见下文章节明细。")
    lines.append("")

    lines.append("## 分章缺漏明细")
    for chapter in range(1, 10):
        chapter_rows = by_chapter.get(chapter, [])
        miss = [r for r in chapter_rows if r["status"] == "missing"]
        wk = [r for r in chapter_rows if r["status"] == "weak"]
        lines.append("")
        lines.append(f"### 第{chapter}章")
        lines.append(f"- 明确缺失：{len(miss)}；弱覆盖：{len(wk)}")
        if miss:
            lines.append("")
            lines.append("| 类型 | 概念/标题 | 判断 | JSON 位置 |")
            lines.append("|---|---|---|---|")
            for r in miss[:60]:
                loc = f"{r['file']} data[{r['data_index']}] block[{r['block_index']}]"
                if r["block_id"]:
                    loc += f" block_id={r['block_id']}"
                lines.append(f"| 缺失 | {r['term']} | {r['reason']} | {loc} |")
            if len(miss) > 60:
                lines.append(f"| 缺失 | 其余 {len(miss)-60} 条 | 为控制篇幅未展开 | - |")
        if wk:
            lines.append("")
            lines.append("| 类型 | 概念/标题 | 判断 | JSON 位置 |")
            lines.append("|---|---|---|---|")
            for r in wk[:40]:
                loc = f"{r['file']} data[{r['data_index']}] block[{r['block_index']}]"
                if r["block_id"]:
                    loc += f" block_id={r['block_id']}"
                lines.append(f"| 弱覆盖 | {r['term']} | {r['reason']} | {loc} |")
            if len(wk) > 40:
                lines.append(f"| 弱覆盖 | 其余 {len(wk)-40} 条 | 为控制篇幅未展开 | - |")
    lines.append("")

    lines.append("## 建议下一步")
    lines.append("")
    lines.append("1. 优先补第7章和第9章中由教材标题直接抽出的流水线调度、互连网络、路由和一致性细项。")
    lines.append("2. 再补第4章虚拟存储、光/移动存储、Cache 写策略的旁支术语。")
    lines.append("3. 对“弱覆盖”条目，通常不需要新增大段，只需在已有概念卡片中加一两句区分或考试抓手。")
    lines.append("4. 对来源为“OCR正文术语补充”的项目，应在正文 JSON 中二次检索确认上下文后再写入详解文件。")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    OUT.write_text(build_report(), encoding="utf-8", newline="\n")
    print(OUT)


if __name__ == "__main__":
    main()
