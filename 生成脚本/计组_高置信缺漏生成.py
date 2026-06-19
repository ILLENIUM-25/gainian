from __future__ import annotations

import html
import json
import re
from pathlib import Path

from audit_concept_coverage import IMPORTANT_TERMS, SOURCE_FILES, SUMMARY, raw_text


ROOT = Path(r"C:\Users\illg0\Documents\概念")
OUT = ROOT / "concept_gap_high_confidence.md"


ALIASES = {
    "猝发传输": ["猝发传输", "突发传输", "成组传输"],
    "Benes网络": ["Benes", "Beneš", "Bene的网络", "Bene"],
    "Omega网络": ["Omega 网络", "Omega网络"],
    "Clos网络": ["Clos 网络", "Clos网络"],
    "虚拟Cache": ["虚拟Cache", "虚拟 Cache", "虚拟高速缓存"],
    "流水CPU": ["流水CPU", "流水 CPU"],
    "I/O 通道": ["I/O 通道", "I/O通道", "输入输出通道"],
}


def clean(s: str) -> str:
    s = html.unescape(s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def norm(s: str) -> str:
    return re.sub(r"[\s`*_#：:，,。；;、/\\|·\-—–+（）()]+", "", s).lower()


def find_in_json(term: str) -> dict | None:
    needles = ALIASES.get(term, [term])
    for path in SOURCE_FILES:
        raw = json.loads(path.read_text(encoding="utf-8"))
        data = raw if isinstance(raw, list) else raw.get("data", [])
        for pi, page in enumerate(data):
            for bi, block in enumerate(page.get("prunedResult", {}).get("parsing_res_list", [])):
                text = clean(raw_text(block))
                if not text:
                    continue
                compact = norm(text)
                for needle in needles:
                    if norm(needle) in compact:
                        idx = compact.find(norm(needle))
                        sample = text[:180]
                        return {
                            "file": path.name,
                            "data_index": pi,
                            "block_index": bi,
                            "block_id": block.get("block_id", ""),
                            "label": block.get("block_label", ""),
                            "source_text": sample,
                        }
    return None


def is_in_summary(term: str, summary: str) -> bool:
    compact = norm(summary)
    for needle in ALIASES.get(term, [term]):
        if norm(needle) in compact:
            return True
    return False


def main() -> None:
    summary = SUMMARY.read_text(encoding="utf-8")
    rows = []
    for chapter, terms in IMPORTANT_TERMS.items():
        for term in terms:
            if is_in_summary(term, summary):
                continue
            hit = find_in_json(term)
            if not hit:
                continue
            rows.append((chapter, term, hit))

    priority = {
        1: "中",
        2: "中",
        3: "中",
        4: "高",
        5: "中",
        6: "中",
        7: "高",
        8: "高",
        9: "高",
    }
    lines = [
        "# 高置信概念缺口清单",
        "",
        "筛选规则：术语必须同时满足两点：当前 `full_book_concept_summary.md` 未命中字面/别名；四个教材 OCR JSON 中能检索到对应正文或标题。因此本表比 `concept_coverage_audit.md` 更适合直接作为补写清单。",
        "",
        f"- 高置信缺口数量：{len(rows)}",
        "",
        "| 章 | 优先级 | 缺口概念 | JSON 位置 | source_text |",
        "|---|---|---|---|---|",
    ]
    for chapter, term, hit in rows:
        loc = f"{hit['file']} data[{hit['data_index']}] parsing_res_list[{hit['block_index']}]"
        if hit["block_id"] != "":
            loc += f" block_id={hit['block_id']}"
        sample = hit["source_text"].replace("|", "｜")
        if len(sample) > 110:
            sample = sample[:110] + "..."
        lines.append(f"| 第{chapter}章 | {priority.get(chapter, '中')} | {term} | {loc} | {sample} |")

    lines.extend(["", "## 按章补写建议", ""])
    if rows:
        lines.extend(
            [
                "- 第1章：补软件系统、翻译/解释、固件、兼容机和性能评价，可作为“计算机系统层次结构”的补充小节。",
                "- 第2章：补逻辑数据、十进制数串、CJK、UTF-16/UTF-32、GBK/GB18030、余3码、格雷码，放在“非数值数据与编码”后面。",
                "- 第3章：补行波进位、进位选择、进位跳跃、加法器延迟、乘法器流水线、除法溢出，放在“加法器/乘除法器”条目下。",
                "- 第4章：补存储周期、存储器带宽、页面替换、Belady、工作集、虚拟 Cache、写分配，属于较重要缺口。",
                "- 第5章：补自增/自减寻址、变长操作码、平均操作码长度、操作数类型、特权指令、陷阱。",
                "- 第6章：补组合逻辑控制、时序逻辑控制、后继地址、判别测试字段、微周期、流水 CPU。",
                "- 第7章：补预约表、禁止表、冲突向量、启动距离、非线性流水线、Tomasulo、保留站、重排序缓冲、软件流水，属于流水线章主要缺口。",
                "- 第8章：补猝发/分时传输、总线事务、链式查询、串并行接口、设备例子、磁盘适配器、中断嵌套。",
                "- 第9章：补 Omega/Clos/Benes、立方体/混洗交换/树形网络、路由算法、死锁、内存屏障、网格计算。",
            ]
        )
    else:
        lines.append("- 暂无剩余高置信缺口；下一步可根据 `concept_coverage_audit.md` 中的弱覆盖项做精修，而不是继续补大块概念。")
    lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(OUT)


if __name__ == "__main__":
    main()
