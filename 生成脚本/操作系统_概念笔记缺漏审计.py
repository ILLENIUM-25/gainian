import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

TEXTBOOK_JSON = Path("D:/\u64cd\u4f5c\u7cfb\u7edf \u65b9\u654f(1).pdf_by_PaddleOCR-VL-1.6.json")
ROOT = Path(r"C:\Users\illg0\Desktop\first\概念")
SUMMARY = ROOT / "os_full_book_concept_summary.md"
OUT_MD = ROOT / "os_concept_summary_gap_audit.md"
OUT_JSON = ROOT / "os_concept_summary_gap_audit.json"


def clean(text):
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("\u3000", " ")
    return re.sub(r"\s+", " ", text).strip()


def page_number_for(page, index):
    parsing = page.get("prunedResult", {}).get("parsing_res_list", [])
    candidates = []
    for block in parsing:
        label = block.get("block_label", "")
        text = clean(block.get("block_content", ""))
        if label == "number" and re.fullmatch(r"\d{1,3}", text):
            candidates.append(int(text))
        elif re.fullmatch(r"\d{1,3}", text):
            candidates.append(int(text))
    return str(candidates[-1] if candidates else index + 1)


def excerpt(text, limit=180):
    text = clean(text)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def is_directory_like(text):
    return "....." in text or bool(re.search(r"\d+\.\d+.*\.\.\.\.\.", text))


def is_exercise_like(text):
    return (
        "习题" in text
        or bool(re.match(r"^\d+[.、]\s*.*[？?]\s*$", text))
        or text.startswith("参考文献")
    )


def classify_gap(text, label):
    if label in {"header", "footer", "number", "header_image", "footer_image"}:
        return "non_concept_page_artifact"
    if label == "image":
        return "image_placeholder"
    if is_directory_like(text):
        return "directory_or_toc"
    if is_exercise_like(text):
        return "exercise_or_reference"
    if not text or len(text) < 6:
        return "too_short_or_empty"
    if "title" in label:
        return "heading_not_card"
    if label in {"table", "chart", "display_formula", "formula", "algorithm"}:
        return "likely_missing_concept"
    strong_terms = [
        "定义", "是指", "所谓", "称为", "包括", "分为", "特点", "特征", "优点", "缺点",
        "作用", "目的", "原因", "条件", "算法", "方式", "结构", "管理", "调度", "分配",
        "中断", "缓冲", "SPOOLing", "DMA", "UNIX", "Windows", "Linux", "NFS", "inode",
        "信号量", "死锁", "页面", "段", "文件", "设备", "磁盘", "通道", "网络", "分布式",
    ]
    if any(term in text for term in strong_terms):
        return "likely_missing_concept"
    if len(text) >= 80 and label in {"text", "content", "reference_content"}:
        return "possible_missing_explanation"
    return "low_value_residual"


def severity(category):
    return {
        "likely_missing_concept": 3,
        "possible_missing_explanation": 2,
        "heading_not_card": 1,
    }.get(category, 0)


def main():
    if not OUT_MD.name.startswith("os_") or not OUT_JSON.name.startswith("os_"):
        raise RuntimeError("Refuse to write non-os_ audit file")
    data = json.loads(TEXTBOOK_JSON.read_text(encoding="utf-8"))
    summary_text = SUMMARY.read_text(encoding="utf-8")
    covered = {
        (int(a), int(b))
        for a, b in re.findall(r'data\[(\d+)\]\["prunedResult"\]\["parsing_res_list"\]\[(\d+)\]', summary_text)
    }

    gaps = []
    all_blocks = 0
    for data_index, page in enumerate(data):
        page_no = page_number_for(page, data_index)
        parsing = page.get("prunedResult", {}).get("parsing_res_list", [])
        for res_index, block in enumerate(parsing):
            all_blocks += 1
            if (data_index, res_index) in covered:
                continue
            label = block.get("block_label", "")
            text = clean(block.get("block_content", ""))
            cat = classify_gap(text, label)
            gaps.append(
                {
                    "category": cat,
                    "severity": severity(cat),
                    "page": page_no,
                    "data_index": data_index,
                    "parsing_res_list_index": res_index,
                    "block_id": block.get("block_id"),
                    "block_label": label,
                    "json_position": f'data[{data_index}]["prunedResult"]["parsing_res_list"][{res_index}]',
                    "text": excerpt(text, 240),
                }
            )

    counts = Counter(g["category"] for g in gaps)
    labels = Counter(g["block_label"] for g in gaps)
    high = [g for g in gaps if g["severity"] >= 2]
    high.sort(key=lambda g: (-g["severity"], g["data_index"], g["parsing_res_list_index"]))

    report = {
        "textbook_pages": len(data),
        "json_blocks_total": all_blocks,
        "summary_coordinates": len(covered),
        "uncovered_blocks_total": len(gaps),
        "category_counts": dict(counts),
        "uncovered_label_counts": dict(labels),
        "actionable_gap_count": len(high),
        "actionable_gaps": high,
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# 操作系统详版概念笔记缺漏审计",
        "",
        f"- 教材 JSON 页数：{len(data)}",
        f"- JSON 块总数：{all_blocks}",
        f"- 详解文件已覆盖 JSON 坐标数：{len(covered)}",
        f"- 未覆盖块总数：{len(gaps)}",
        f"- 需要人工复核的可能概念缺漏：{len(high)}",
        "",
        "## 未覆盖块分类",
        "",
    ]
    for cat, count in counts.most_common():
        lines.append(f"- `{cat}`：{count}")
    lines.extend(["", "## 未覆盖块标签分布", ""])
    for label, count in labels.most_common():
        lines.append(f"- `{label}`：{count}")
    lines.extend([
        "",
        "## 结论",
        "",
        "- `non_concept_page_artifact`、`image_placeholder`、`directory_or_toc`、`too_short_or_empty` 通常不需要写入概念笔记。",
        "- `heading_not_card` 表示章节/小节标题没有作为单独概念卡片出现，但多数已作为笔记层级标题出现。",
        "- `likely_missing_concept` 和 `possible_missing_explanation` 是建议复核的重点。",
        "",
        "## 建议复核的缺漏清单",
        "",
        "| 类别 | 页码 | JSON 位置 | block_id | block_label | 原文摘录 |",
        "|---|---:|---|---:|---|---|",
    ])
    for g in high:
        text = g["text"].replace("|", "\\|")
        lines.append(
            f"| {g['category']} | {g['page']} | `{g['json_position']}` | {g['block_id']} | {g['block_label']} | {text} |"
        )
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps(
        {
            "json_blocks_total": all_blocks,
            "summary_coordinates": len(covered),
            "uncovered_blocks_total": len(gaps),
            "actionable_gap_count": len(high),
            "outputs": [str(OUT_MD), str(OUT_JSON)],
            "category_counts": dict(counts),
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
