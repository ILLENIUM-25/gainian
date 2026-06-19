import html
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(r"C:\Users\illg0\Desktop\first\概念")
WORK = ROOT / "_work"
TEMPLATE_PDF = Path("D:/\u6240\u6709\u64cd\u4f5c\u7cfb\u7edf\u8bd5\u5377\u56fe\u7247\u6c47\u603b.pdf")
TEXTBOOK_JSON = Path("D:/\u64cd\u4f5c\u7cfb\u7edf \u65b9\u654f(1).pdf_by_PaddleOCR-VL-1.6.json")
OUTPUT_TEMPLATE_ANALYSIS = ROOT / "os_exam_template_analysis.md"
OUTPUT_SOURCE_MAP = ROOT / "os_knowledge_source_map.md"
CONTACT_DIR = ROOT / "os_template_contact"
SOURCE_JSON_NAME = TEXTBOOK_JSON.name


def clean_text(text):
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("\u3000", " ")
    return re.sub(r"\s+", " ", text).strip()


def is_noise_block(text, label):
    if not text:
        return True
    if label in {"header", "header_image", "footer", "footer_image", "number", "image"}:
        return True
    if "title" in label:
        return True
    if len(text) < 10:
        return True
    if re.fullmatch(r"[.·\-\s\d]+", text):
        return True
    if re.match(r"^第\s*\d+\s*章\s*$", text):
        return True
    if re.match(r"^\d+(\.\d+)*\s+\S.{0,20}$", text) and len(text) < 35:
        return True
    if "....." in text:
        return True
    if re.match(r"^\d+[.、]\s*.*[？?]\s*$", text):
        return True
    if "思考题" in text:
        return True
    if text.startswith("思考题"):
        return True
    return False


def page_number_for(page, index):
    parsing = page.get("prunedResult", {}).get("parsing_res_list", [])
    candidates = []
    for block in parsing:
        label = block.get("block_label", "")
        text = clean_text(block.get("block_content", ""))
        if label == "number" and re.fullmatch(r"\d{1,3}", text):
            candidates.append(int(text))
        elif re.fullmatch(r"\d{1,3}", text):
            candidates.append(int(text))
    if candidates:
        # Prefer printed book page numbers over the PDF slice index when plausible.
        return str(candidates[-1])
    return str(index + 1)


def load_blocks():
    data = json.loads(TEXTBOOK_JSON.read_text(encoding="utf-8"))
    blocks = []
    for data_index, page in enumerate(data):
        page_no = page_number_for(page, data_index)
        parsing = page.get("prunedResult", {}).get("parsing_res_list", [])
        for res_index, block in enumerate(parsing):
            label = block.get("block_label", "")
            text = clean_text(block.get("block_content", ""))
            if is_noise_block(text, label):
                continue
            blocks.append(
                {
                    "text": text,
                    "file": SOURCE_JSON_NAME,
                    "page": page_no,
                    "data_index": data_index,
                    "res_index": res_index,
                    "block_id": block.get("block_id"),
                    "label": label,
                }
            )
    return data, blocks


def score_block(block, terms, prefer=()):
    text = block["text"].lower()
    score = 0
    for term in terms:
        if term.lower() in text:
            score += 4
    for term in prefer:
        if term.lower() in text:
            score += 2
    # Prefer definition/explanation blocks over examples and exercises.
    if any(word in block["text"] for word in ["是指", "称为", "定义", "所谓", "主要", "包括", "分为", "特点", "目的", "原因"]):
        score += 2
    if block["label"] in {"table", "formula"}:
        score += 1
    if re.search(r"例\s*\d+", block["text"]):
        score -= 2
    if len(block["text"]) > 450:
        score -= 1
    return score


def pick(blocks, terms, prefer=()):
    candidates = []
    for block in blocks:
        if all(term.lower() in block["text"].lower() for term in terms):
            candidates.append((score_block(block, terms, prefer), block))
    if not candidates:
        for block in blocks:
            if any(term.lower() in block["text"].lower() for term in terms):
                candidates.append((score_block(block, terms, prefer), block))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], -len(item[1]["text"])), reverse=True)
    return candidates[0][1]


def source_excerpt(text, max_len=118):
    text = clean_text(text)
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


def render_template_pages():
    CONTACT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        from pdf2image import convert_from_path
        from PIL import Image, ImageDraw, ImageFont
    except Exception as exc:
        return {"ok": False, "error": repr(exc), "pages": 0, "contacts": []}

    images = convert_from_path(str(TEMPLATE_PDF), dpi=150, fmt="jpeg", output_folder=str(CONTACT_DIR))
    page_paths = []
    for i, img in enumerate(images, start=1):
        out = CONTACT_DIR / f"page_{i:02d}.jpg"
        img.save(out, quality=88)
        page_paths.append(out)

    thumb_w = 520
    margin = 18
    header_h = 38
    contacts = []
    for sheet_index in range(math.ceil(len(page_paths) / 5)):
        subset = page_paths[sheet_index * 5 : sheet_index * 5 + 5]
        thumbs = []
        for p in subset:
            img = Image.open(p).convert("RGB")
            ratio = thumb_w / img.width
            thumbs.append(img.resize((thumb_w, int(img.height * ratio))))
        width = thumb_w * len(thumbs) + margin * (len(thumbs) + 1)
        height = max(t.height for t in thumbs) + header_h + margin * 2
        sheet = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(sheet)
        x = margin
        for offset, thumb in enumerate(thumbs):
            page_no = sheet_index * 5 + offset + 1
            draw.text((x, margin), f"Page {page_no:02d}", fill=(0, 0, 0))
            sheet.paste(thumb, (x, margin + header_h))
            x += thumb_w + margin
        out = CONTACT_DIR / f"contact_{sheet_index + 1:02d}.jpg"
        sheet.save(out, quality=90)
        contacts.append(out)
    return {"ok": True, "pages": len(page_paths), "contacts": contacts}


TOPICS = [
    ("操作系统概述", "操作系统定义", ["通常把操作系统定义为"], ["控制和管理", "程序的集合"]),
    ("操作系统概述", "操作系统作为资源管理者", ["资源管理", "操作系统"], ["处理机", "存储器", "设备"]),
    ("操作系统概述", "操作系统作为扩展机器", ["扩展机器"], ["虚拟机"]),
    ("操作系统概述", "并发特征", ["并发"], ["同时", "宏观"]),
    ("操作系统概述", "共享特征", ["资源共享"], ["互斥共享", "同时"]),
    ("操作系统概述", "虚拟特征", ["所谓虚拟"], ["物理", "逻辑"]),
    ("操作系统概述", "异步性/不确定性", ["多道程序环境下", "异步"], ["不确定", "不可预知"]),
    ("操作系统概述", "多道程序设计目的", ["多道程序"], ["CPU", "I/O", "利用率"]),
    ("操作系统概述", "批处理系统", ["批处理"], ["作业"]),
    ("操作系统概述", "分时系统", ["分时"], ["时间片"]),
    ("操作系统概述", "实时系统", ["实时系统"], ["及时"]),
    ("操作系统概述", "网络操作系统", ["网络操作系统"], ["网络"]),
    ("操作系统概述", "分布式操作系统", ["分布式操作系统"], ["分布式"]),
    ("操作系统结构", "单内核结构", ["单内核"], ["系统调用"]),
    ("操作系统结构", "微内核结构", ["微内核"], ["客户机", "服务器"]),
    ("操作系统结构", "客户机/服务器结构", ["客户机", "服务器"], ["微内核"]),
    ("作业管理与用户接口", "作业、作业步、作业流", ["作业", "作业步"], ["作业流"]),
    ("作业管理与用户接口", "作业控制块 JCB", ["作业控制块"], ["JCB"]),
    ("作业管理与用户接口", "作业输入/输出方式", ["作业", "输入"], ["输出"]),
    ("作业管理与用户接口", "脱机输入输出", ["脱机", "输入"], ["输出"]),
    ("作业管理与用户接口", "SPOOLing 技术", ["SPOOLing"], ["输入井", "输出井"]),
    ("作业管理与用户接口", "作业调度", ["作业调度"], ["后备队列"]),
    ("作业管理与用户接口", "先来先服务 FCFS", ["先来先服务"], ["FCFS"]),
    ("作业管理与用户接口", "短作业优先 SJF", ["短作业"], ["SJF"]),
    ("作业管理与用户接口", "响应比高者优先 HRRN", ["响应比"], ["优先"]),
    ("作业管理与用户接口", "周转时间与带权周转时间", ["周转时间"], ["带权"]),
    ("作业管理与用户接口", "命令接口", ["命令接口"], ["联机"]),
    ("作业管理与用户接口", "程序接口与系统调用", ["系统调用"], ["程序接口"]),
    ("作业管理与用户接口", "系统调用与普通函数调用区别", ["系统调用", "函数"], ["核心态", "用户态"]),
    ("作业管理与用户接口", "访管指令/陷入/软中断", ["访管"], ["陷入", "软中断"]),
    ("进程管理", "进程概念", ["进程"], ["程序", "执行"]),
    ("进程管理", "进程与程序区别", ["进程", "程序"], ["区别"]),
    ("进程管理", "进程控制块 PCB", ["PCB"], ["进程控制块"]),
    ("进程管理", "进程三种基本状态", ["运行", "就绪", "阻塞"], ["状态"]),
    ("进程管理", "进程状态转换", ["状态转换"], ["就绪", "阻塞"]),
    ("进程管理", "进程控制原语", ["原语"], ["进程控制"]),
    ("同步与互斥", "临界资源", ["临界资源"], ["互斥"]),
    ("同步与互斥", "临界区", ["临界区"], ["进入区", "退出区"]),
    ("同步与互斥", "信号量", ["信号量"], ["sem"]),
    ("同步与互斥", "P 操作", ["P操作"], ["阻塞"]),
    ("同步与互斥", "V 操作", ["V操作"], ["唤醒"]),
    ("同步与互斥", "生产者—消费者问题", ["生产者", "消费者"], ["缓冲区"]),
    ("同步与互斥", "读者—写者问题", ["读者", "写者"], ["读写"]),
    ("同步与互斥", "独木桥问题", ["独木桥"], ["方向"]),
    ("同步与互斥", "多缓冲区同步", ["get", "copy", "put"], ["缓冲区"]),
    ("同步与互斥", "管程", ["管程"], ["条件变量"]),
    ("线程与通信", "线程概念", ["线程"], ["进程"]),
    ("线程与通信", "线程与进程区别", ["线程", "进程"], ["区别"]),
    ("线程与通信", "用户级线程", ["用户级线程"], ["内核"]),
    ("线程与通信", "核心级线程", ["核心级线程"], ["内核"]),
    ("线程与通信", "进程通信", ["进程通信"], ["消息"]),
    ("线程与通信", "低级通信与高级通信", ["低级通信", "高级通信"], ["信号量"]),
    ("线程与通信", "消息缓冲通信", ["消息缓冲"], ["发送"]),
    ("线程与通信", "管道通信", ["管道"], ["通信"]),
    ("线程与通信", "共享存储通信", ["共享存储"], ["通信"]),
    ("处理机调度", "进程调度", ["进程调度"], ["调度程序"]),
    ("处理机调度", "时间片轮转", ["时间片"], ["轮转"]),
    ("处理机调度", "优先级调度", ["优先级"], ["调度"]),
    ("死锁", "死锁定义", ["死锁"], ["永远", "等待"]),
    ("死锁", "死锁产生原因", ["死锁", "原因"], ["资源"]),
    ("死锁", "死锁四个必要条件", ["互斥", "请求", "不可剥夺", "循环等待"], []),
    ("死锁", "死锁预防", ["死锁预防"], ["破坏"]),
    ("死锁", "死锁避免", ["死锁避免"], ["安全"]),
    ("死锁", "安全状态与安全序列", ["安全状态"], ["安全序列"]),
    ("死锁", "银行家算法", ["银行家算法"], ["Need", "Available"]),
    ("死锁", "资源请求试分配", ["试分配"], ["Request"]),
    ("死锁", "死锁检测", ["死锁检测"], ["检测"]),
    ("死锁", "资源分配图化简", ["资源分配图"], ["化简"]),
    ("死锁", "死锁解除", ["死锁解除"], ["撤销"]),
    ("死锁", "死锁与饥饿区别", ["饥饿"], ["死锁"]),
    ("存储管理", "存储管理功能", ["存储管理"], ["主存"]),
    ("存储管理", "固定分区分配", ["固定分区"], ["分配"]),
    ("存储管理", "可变分区分配", ["可变分区"], ["分配"]),
    ("存储管理", "首次适应算法", ["首次适应"], ["低地址"]),
    ("存储管理", "最佳适应算法", ["最佳适应"], ["空闲区"]),
    ("存储管理", "最坏适应算法", ["最坏适应"], ["空闲区"]),
    ("存储管理", "分页存储管理", ["分页"], ["页", "块"]),
    ("存储管理", "页表与地址转换", ["页表", "地址转换"], ["页号", "页内"]),
    ("存储管理", "缺页中断", ["缺页中断"], ["页面"]),
    ("存储管理", "分段存储管理", ["分段"], ["段表"]),
    ("存储管理", "段式地址转换", ["段号", "段内"], ["段长", "基址"]),
    ("存储管理", "段页式存储管理", ["段页式"], ["段表", "页表"]),
    ("页面置换", "FIFO 页面置换", ["FIFO"], ["页面置换"]),
    ("页面置换", "LRU 页面置换", ["LRU"], ["页面置换"]),
    ("页面置换", "OPT 页面置换", ["最佳"], ["页面置换"]),
    ("文件系统", "文件概念", ["文件"], ["集合"]),
    ("文件系统", "文件逻辑结构", ["逻辑结构"], ["文件"]),
    ("文件系统", "文件物理结构", ["物理结构"], ["文件"]),
    ("文件系统", "顺序文件", ["顺序文件"], ["记录"]),
    ("文件系统", "索引文件", ["索引文件"], ["索引表"]),
    ("文件系统", "目录管理", ["目录"], ["文件名"]),
    ("文件系统", "文件控制块 FCB", ["文件控制块"], ["FCB"]),
    ("文件系统", "位示图空闲块管理", ["位示图"], ["空闲"]),
    ("UNIX 文件管理", "UNIX 用户打开文件表", ["u_ofile"], ["用户打开文件表"]),
    ("UNIX 文件管理", "UNIX 系统打开文件表", ["file[]"], ["系统打开文件表"]),
    ("UNIX 文件管理", "UNIX 内存索引结点 inode", ["inode"], ["索引结点"]),
    ("UNIX 文件管理", "fork 后文件表共享", ["fork"], ["file", "inode"]),
    ("UNIX 文件管理", "UNIX 成组链接法分配", ["成组链接"], ["分配"]),
    ("UNIX 文件管理", "UNIX 成组链接法释放", ["成组链接"], ["释放"]),
    ("设备管理", "设备管理功能", ["设备管理"], ["I/O"]),
    ("设备管理", "I/O 控制方式", ["I/O", "四种控制方式"], ["程序控制", "中断", "DMA", "通道"]),
    ("设备管理", "程序查询/程序控制 I/O 方式", ["程序控制", "I/O"], ["busy", "循环测试"]),
    ("设备管理", "中断方式", ["中断方式"], ["I/O"]),
    ("设备管理", "DMA 方式", ["DMA"], ["控制器"]),
    ("设备管理", "I/O 通道方式", ["通道"], ["I/O"]),
    ("设备管理", "设备控制表 DCT", ["DCT"], ["设备控制表"]),
    ("设备管理", "控制器控制表 COCT", ["COCT"], ["控制器"]),
    ("设备管理", "通道控制表 CHCT", ["CHCT"], ["通道"]),
    ("设备管理", "系统设备表 SDT", ["SDT"], ["系统设备表"]),
    ("设备管理", "缓冲区管理", ["缓冲区"], ["缓冲"]),
    ("设备管理", "SPOOLing 把独占设备虚拟为共享设备", ["SPOOLing", "共享设备"], ["独占设备"]),
    ("磁盘管理", "磁盘访问时间", ["寻道时间", "旋转延迟", "传输时间"], []),
    ("磁盘管理", "FCFS 磁盘调度", ["FCFS"], ["磁盘调度"]),
    ("磁盘管理", "SSTF 磁盘调度", ["SSTF"], ["最短寻道"]),
    ("磁盘管理", "SCAN 磁盘调度", ["SCAN"], ["扫描"]),
    ("系统类型", "Windows 系统特点", ["Windows"], ["操作系统"]),
    ("系统类型", "UNIX 系统特点", ["UNIX"], ["操作系统"]),
]


def build_source_map(blocks):
    rows = []
    used = defaultdict(int)
    for module, topic, terms, prefer in TOPICS:
        block = pick(blocks, terms, prefer)
        if not block:
            rows.append(
                {
                    "module": module,
                    "topic": topic,
                    "file": SOURCE_JSON_NAME,
                    "page": "未找到",
                    "position": "未找到明确正文依据",
                    "block_id": "",
                    "source": "未在教材 JSON 正文块中检索到足够明确的依据，后续不应用于命题。",
                }
            )
            continue
        key = (block["data_index"], block["res_index"])
        used[key] += 1
        rows.append(
            {
                "module": module,
                "topic": topic,
                "file": block["file"],
                "page": block["page"],
                "position": f'data[{block["data_index"]}]["prunedResult"]["parsing_res_list"][{block["res_index"]}]',
                "block_id": str(block["block_id"]),
                "source": source_excerpt(block["text"]),
            }
        )
    return rows


def template_analysis_md(render_info):
    contacts = ", ".join(str(p.relative_to(ROOT)) for p in render_info.get("contacts", []))
    pages = render_info.get("pages", 0)
    return f"""# 操作系统试卷图片模板风格分析

## 输入与可辨识度

- 已读取 `D:/所有操作系统试卷图片汇总.pdf`，共 {pages} 页；PDF 每页主要是试卷图片，PDF 自带文本只包含页序号和图片名，因此本分析以渲染图片的可见版式为准。
- 临时联系图位于 `{contacts}`，用于核对题型、版式、分值和计算题风格；模糊、倾斜或局部遮挡处只作为风格参考，不还原原题。
- 模板卷只用于模仿“怎么考”：题型结构、问法、分值密度、计算题呈现方式和难度层次；后续命题知识依据只来自教材 OCR JSON。

## 题型结构与分值分布

- 模板卷整体呈现典型闭卷期末卷结构：客观题在前，主观题和综合计算题在后，满分通常按 100 分组织，考试时间常见为 120 分钟。
- 客观题以单项选择、填空、判断或判断改错为主，题干短，集中考查概念边界、算法规则、状态转换、资源分配和常见术语。
- 主观题常由简答题与综合应用题组成。简答题多要求“说明、简述、比较、画图、列出步骤”；综合题多分小问，先给系统状态、算法条件或表格，再要求计算、判断或写出过程。
- 本次新卷按用户指定结构固定为：单项选择 30 分、填空 15 分、判断改错 20 分、简答 25 分、综合应用 10 分。模板中若有不同题量，只吸收其问法和难度，不改变最终结构。

## 选择题问法

- 常见问法为“下列说法正确的是”“不属于……的是”“引起……的原因是”“采用某算法时结果为”“关于某机制，错误的是”。
- 迷惑项通常来自相邻概念混淆：进程与程序、就绪与阻塞、同步与互斥、死锁预防与避免、分页与分段、逻辑地址与物理地址、中断与 DMA、文件逻辑结构与物理结构。
- 少量选择题带一步计算或表格判断，如周转时间、页面置换缺页次数、磁盘调度移动距离、银行家算法安全性初判。

## 填空题问法

- 每空多为一个精确术语、公式项、算法名称或状态名称，不鼓励长句作答。
- 常见形式包括“某机制称为____”“某算法淘汰____”“周转时间=____”“系统调用通常通过____进入核心态”。
- 填空题尤其容易考教材中的定义性表达、四项条件、三种状态、三类接口、设备表缩写、UNIX 文件表层次等。

## 判断改错题问法

- 判断题常故意把条件、方向、状态转换或算法目标说反，要求先判断正误，再把错误处改正。
- 高发误区包括：阻塞态直接转运行态、P/V 操作唤醒条件写错、把死锁避免说成死锁预防、把 FIFO/LRU/OPT 淘汰规则混用、把段式越界条件写成“大于”而非“大于等于”。
- 改错答案应指出错误关键词并给出正确表述，不能只写“错”。

## 简答题问法

- 简答题偏好 3 至 5 个要点，重在结构化表达而非长篇论述。
- 常见动词有“简述、比较、说明、列出、画出、解释为什么”。题目通常要求说明机制作用、算法步骤、数据结构用途或两种方法差异。
- 可模仿的方向包括：操作系统特征、多道程序设计目的、系统调用过程、进程与线程区别、死锁必要条件、SPOOLing 原理、设备管理数据结构、UNIX 打开文件表关系。

## PV 操作题风格

- 模板风格多以具体并发场景给出共享缓冲区、互斥资源、执行先后关系或容量限制，要求设置信号量并写 P/V 序列。
- 常考生产者—消费者、读者—写者、独木桥、多缓冲区 get-copy-put、单缓冲/双缓冲、打印机/读卡机/缓冲区同步。
- 评分点通常是：信号量初值、互斥量位置、同步量方向、P 操作顺序避免死锁、V 操作释放对象正确。

## 进程调度题风格

- 常以表格给出作业/进程到达时间、服务时间、优先级或时间片，要求画调度顺序并计算完成时间、周转时间、带权周转时间、平均值。
- FCFS、SJF、HRRN、时间片轮转和优先级调度均适合以同一组数据比较。
- 易错点集中在是否考虑到达时间、响应比的计算时刻、抢占/非抢占条件、带权周转时间除以服务时间。

## 死锁与银行家算法题风格

- 常给出 Allocation、Max、Available 表，要求计算 Need，判断系统是否安全，写出安全序列。
- 若有资源请求，还要先进行请求合法性检查，再试分配，然后重新做安全性检查。
- 资源分配图题通常要求化简并判断是否存在死锁；概念题常考四个必要条件、预防/避免/检测/解除的差异。

## 存储管理计算题风格

- 页式题常给页大小、逻辑地址、页表和存在位，要求求页号、页内偏移、物理块号、物理地址，或说明缺页中断。
- 段式题常给段表的段长和基址，要求判断越界并求物理地址；段内偏移大于等于段长即越界。
- 可变分区题常给空闲区表和请求序列，要求用首次适应、最佳适应或最坏适应分配，并写出剩余空闲区变化。

## 页面置换算法题风格

- 常给访问串、内存块数和初始状态，要求分别用 FIFO、LRU、OPT 计算缺页次数、缺页率和淘汰序列。
- 题面通常要求写过程表，而不是只给最终数值。
- 易错点是 LRU 按“最近最久未使用”而非进入时间，OPT 按“以后最长时间不再访问”而非过去使用情况。

## 文件系统与 UNIX 文件管理题风格

- 文件系统题常考文件逻辑结构、物理结构、目录、FCB、索引结构、空闲块管理和访问路径。
- UNIX 题常考 `u_ofile[]`、系统打开文件表 `file[]`、内存 inode 的关系，特别是 fork 继承文件描述符和重新 open 产生新 file 表项的区别。
- 成组链接法题偏过程性：分配组首块时读回下一组空闲块号，释放时若超级块栈满则把当前组写入新释放块。

## 设备管理、I/O 与磁盘题风格

- 设备管理题常考 I/O 控制方式比较：程序查询、中断、DMA、通道；以及 DCT、COCT、CHCT、SDT 的层次。
- SPOOLing 常以打印机等独占设备为背景，问如何用输入井/输出井把独占设备虚拟为共享设备。
- 磁盘题常给磁头当前位置和请求序列，要求按 FCFS、SSTF、SCAN 求服务顺序与总移动道数；访问时间题要求列出平均寻道时间、平均旋转延迟、传输时间。

## 分布式、网络、实时系统等概念题风格

- 此类题多出现在选择、填空和简答中，要求比较系统类型的目标与特征。
- 网络操作系统强调网络资源共享和通信，分布式操作系统强调系统整体透明性与统一管理，实时系统强调及时性和截止时间要求。
- 常见误区是把分时系统的交互性、实时系统的及时性、网络系统的资源共享和分布式系统的透明性混为一谈。

## 难度层次

- 基础题：定义、特征、术语、状态、结构名称、算法规则。
- 中等题：对相邻概念进行比较，按算法步骤计算或判断，如调度、页面置换、地址转换、磁盘调度。
- 较难题：需要多步骤过程和表格推演，如银行家算法试分配、PV 同步设计、组合式文件表关系、段页式地址转换。

## 常见易错点

- 把进程阻塞态直接转为运行态。
- P/V 操作的加减方向和唤醒条件写反。
- 多道程序设计目的只写“提高速度”，忽略 CPU 与 I/O 并行和资源利用率。
- 银行家算法漏写 Need 或漏做试分配后的安全性检查。
- 页式地址转换忘记检查存在位，段式地址转换忘记段长越界判断。
- FIFO、LRU、OPT 的淘汰依据混淆。
- 系统调用与普通函数调用混淆，漏写陷入/访管进入核心态。
- 中断方式与 DMA 方式对 CPU 参与程度的差异写反。
- UNIX 的用户打开文件表、系统打开文件表和 inode 三层关系混淆。
- 磁盘访问时间漏掉平均旋转延迟或数据传输时间。
"""


def source_map_md(rows, total_blocks):
    lines = [
        "# 操作系统教材知识源映射表",
        "",
        f"- 教材 JSON：`D:/操作系统 方敏(1).pdf_by_PaddleOCR-VL-1.6.json`",
        f"- 已索引正文/表格/公式块：{total_blocks} 个。",
        "- 页码优先采用 OCR 识别到的页码块；未识别到时使用 `data_index + 1` 兜底。",
        "- 下表只作为后续命题依据池；标记“未找到明确正文依据”的条目不应进入试题。",
        "",
        "| 模块 | 知识点 | JSON 文件 | 页码 | JSON 位置 | block_id | source_text |",
        "|---|---|---|---:|---|---:|---|",
    ]
    for row in rows:
        source = row["source"].replace("|", "\\|")
        lines.append(
            f'| {row["module"]} | {row["topic"]} | {row["file"]} | {row["page"]} | {row["position"]} | {row["block_id"]} | {source} |'
        )
    return "\n".join(lines) + "\n"


def assert_safe_outputs():
    allowed = {OUTPUT_TEMPLATE_ANALYSIS.resolve(), OUTPUT_SOURCE_MAP.resolve()}
    for path in allowed:
        if not path.name.startswith("os_"):
            raise RuntimeError(f"Unsafe output path without os_ prefix: {path}")
        if path.parent.resolve() != ROOT.resolve():
            raise RuntimeError(f"Unsafe output directory: {path}")
    return allowed


def main():
    assert TEMPLATE_PDF.exists(), f"Missing template PDF: {TEMPLATE_PDF}"
    assert TEXTBOOK_JSON.exists(), f"Missing textbook JSON: {TEXTBOOK_JSON}"
    assert_safe_outputs()
    WORK.mkdir(parents=True, exist_ok=True)

    render_info = render_template_pages()
    data, blocks = load_blocks()
    rows = build_source_map(blocks)

    OUTPUT_TEMPLATE_ANALYSIS.write_text(template_analysis_md(render_info), encoding="utf-8")
    OUTPUT_SOURCE_MAP.write_text(source_map_md(rows, len(blocks)), encoding="utf-8")

    missing = sum(1 for r in rows if r["page"] == "未找到")
    print(json.dumps(
        {
            "template_pages": render_info.get("pages"),
            "template_render_ok": render_info.get("ok"),
            "textbook_pages": len(data),
            "indexed_blocks": len(blocks),
            "source_rows": len(rows),
            "missing_rows": missing,
            "outputs": [str(OUTPUT_TEMPLATE_ANALYSIS), str(OUTPUT_SOURCE_MAP)],
            "contacts": [str(p) for p in render_info.get("contacts", [])],
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
