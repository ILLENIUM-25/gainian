from pathlib import Path

ROOT = Path(r"C:\Users\illg0\Desktop\first\概念")
SUMMARY = ROOT / "os_full_book_concept_summary.md"

SUPPLEMENT = r'''

## 审计补充概念

以下 6 个条目来自 `os_concept_summary_gap_audit` 的反向覆盖检查。它们在 OCR 中多为短标题、图注或列表项，原详版笔记没有单独制成概念卡片；这里补充为可复习的概念点。

##### S0001. 作业的调度 [补充概念]

- **教材要点**：作业的调度。
- **详细解释**：这里是第 2 章导入部分列出的核心内容，指操作系统按照一定调度算法，从后备作业队列中选择作业装入内存，并为其建立进程，使作业进入可运行的系统管理流程。它连接“作业组织与管理”和“处理机/进程调度”：作业调度解决哪些作业先进入系统，进程调度解决进入系统后的进程何时获得 CPU。
- **易混/冷门提醒**：不要把作业调度与进程调度完全等同。作业调度面向后备作业和内存接纳，常与 FCFS、SJF、HRRN、周转时间等题型结合；进程调度面向就绪队列和 CPU 分配。
- **JSON 依据**：页码 28；`data[41]["prunedResult"]["parsing_res_list"][9]`；block_id=9；block_label=text

##### S0002. 磁盘索引节点区 [补充概念]

- **教材要点**：磁盘索引节点区。
- **详细解释**：这是 UNIX 文件共享示意图中的区域标注，表示磁盘上保存索引节点的区域。UNIX 文件系统用 inode/索引节点记录文件的物理组织信息和属性；内存 inode 是磁盘 inode 的活动副本，系统打开文件表项通过 `f_inode` 指向内存 inode，再由 inode 中的地址项定位文件数据块。磁盘索引节点区说明 inode 不只是内存结构，也有磁盘上的持久化存放位置。
- **易混/冷门提醒**：要区分“磁盘索引节点区”“内存 inode”“系统打开文件表 file[]”和“用户打开文件表 u_ofile[]”。fork 共享 file 表项，重新 open 产生新的 file 表项，但它们可能指向同一内存 inode；内存 inode 又对应磁盘索引节点区中的磁盘 inode。
- **JSON 依据**：页码 234；`data[247]["prunedResult"]["parsing_res_list"][9]`；block_id=9；block_label=vision_footnote

##### S0003. 网络环境软件 [补充概念]

- **教材要点**：网络环境软件。
- **详细解释**：网络环境软件是网络操作系统按配置划分时的一类软件，配置在服务器上，用来为高速并发执行的多任务提供良好网络环境，管理工作站与服务器之间的数据传送，并提供高速多用户文件系统。教材随后把它细分为多任务软件、传输协议软件、多用户文件系统形成软件等。
- **易混/冷门提醒**：网络环境软件偏服务器侧基础运行环境，不等同于网络服务软件。前者强化网络环境和并发/传输/文件系统基础，后者更偏向向用户或工作站提供具体网络服务。
- **JSON 依据**：页码 319；`data[332]["prunedResult"]["parsing_res_list"][3]`；block_id=3；block_label=text

##### S0004. 网络服务软件 [补充概念]

- **教材要点**：网络服务软件。
- **详细解释**：网络服务软件是网络操作系统配置组成中的一类，和网络环境软件、网络管理软件、工作站网络软件并列。它面向网络用户或工作站提供可直接使用的服务能力，是网络操作系统把底层通信、文件、打印、资源共享等能力组织成可用服务的重要组成部分。
- **易混/冷门提醒**：网络服务软件不是网络协议软件。协议软件关注通信规则和数据单元传送；服务软件关注把网络能力包装成用户可访问的服务，如文件、打印、资源共享等。
- **JSON 依据**：页码 319；`data[332]["prunedResult"]["parsing_res_list"][6]`；block_id=6；block_label=text

##### S0005. 网络驱动程序 [补充概念]

- **教材要点**：网络驱动程序。
- **详细解释**：从网络操作系统分层角度看，网络驱动程序是 NOS 的三大组成部分之一，位于网络接口硬件和网络协议软件之间。它与物理层、链路层相关硬件通信，驱动网络运行；在局域网中，它屏蔽网络接口板接收和发送数据单元的复杂处理过程，直接控制网卡寄存器、DMA 和 I/O 端口等硬件细节。
- **易混/冷门提醒**：网络驱动程序更靠近硬件，网络协议软件更靠近通信规则和 OSI 各层协议。题目常用“网卡/NIC、DMA、I/O 端口、物理层/链路层”提示网络驱动程序。
- **JSON 依据**：页码 321；`data[334]["prunedResult"]["parsing_res_list"][3]`；block_id=3；block_label=text

##### S0006. 网络协议软件 [补充概念]

- **教材要点**：网络协议软件。
- **详细解释**：网络协议软件是 NOS 分层组成中的重要部分，负责在整个网络范围内传送数据单元所必需的通信协议，主要分布于 OSI-RM 第 2～7 层。它位于网络驱动程序之上，直接影响网络操作系统的数据传输效率和整体性能，高速网络协议软件有助于实现 NOS 的高速处理。
- **易混/冷门提醒**：网络协议软件不是应用程序接口软件。协议软件负责网络通信规则和数据传送；API 软件负责应用软件与网络协议软件之间的接口，支撑高层服务。
- **JSON 依据**：页码 321；`data[334]["prunedResult"]["parsing_res_list"][4]`；block_id=4；block_label=text
'''


def main():
    if not SUMMARY.name.startswith("os_"):
        raise RuntimeError("Refuse to edit non-os_ file")
    text = SUMMARY.read_text(encoding="utf-8")
    marker = "## 审计补充概念"
    if marker in text:
        text = text.split(marker, 1)[0].rstrip() + "\n"
    SUMMARY.write_text(text.rstrip() + SUPPLEMENT + "\n", encoding="utf-8")
    print({"output": str(SUMMARY), "bytes": SUMMARY.stat().st_size})


if __name__ == "__main__":
    main()
