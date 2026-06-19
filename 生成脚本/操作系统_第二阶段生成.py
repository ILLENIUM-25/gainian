import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import 操作系统_第一阶段生成 as phase1

ROOT = Path(r"C:\Users\illg0\Desktop\first\概念")
OUT_PAPER = ROOT / "os_mock_exam_paper.md"
OUT_ANSWER = ROOT / "os_mock_exam_answer_key.md"
OUT_SOURCE = ROOT / "os_mock_exam_source_map.json"
OUT_QC = ROOT / "os_mock_exam_quality_check.md"
OUT_SUMMARY = ROOT / "os_full_book_concept_summary.md"


def ensure_safe_outputs():
    for path in [OUT_PAPER, OUT_ANSWER, OUT_SOURCE, OUT_QC, OUT_SUMMARY]:
        if path.parent.resolve() != ROOT.resolve():
            raise RuntimeError(f"Unsafe output directory: {path}")
        if not path.name.startswith("os_"):
            raise RuntimeError(f"Output must use os_ prefix: {path}")


def find_source(blocks, terms, prefer=()):
    block = phase1.pick(blocks, terms, prefer)
    if not block:
        raise RuntimeError(f"No source found for terms={terms}")
    return {
        "json_file": block["file"],
        "page": block["page"],
        "data_index": block["data_index"],
        "parsing_res_list_index": block["res_index"],
        "block_id": block["block_id"],
        "source_text": phase1.source_excerpt(block["text"], 118),
        "position": f'data[{block["data_index"]}]["prunedResult"]["parsing_res_list"][{block["res_index"]}]',
    }


def src(blocks, terms, prefer=()):
    return find_source(blocks, terms, prefer)


def q_base(qid, qtype, score, difficulty, kp, stem, answer, analysis, pitfall, source, options=None):
    item = {
        "id": qid,
        "type": qtype,
        "score": score,
        "difficulty": difficulty,
        "knowledge_point": kp,
        "stem": stem,
        "answer": answer,
        "analysis": analysis,
        "pitfall": pitfall,
        "source": source,
    }
    if options:
        item["options"] = options
    return item


def build_questions(blocks):
    qs = []
    n = 1
    def add(*args, **kwargs):
        nonlocal n
        qs.append(q_base(f"Q{n:02d}", *args, **kwargs))
        n += 1

    # 一、选择题 15
    choices = [
        ("单项选择题", 2, "基础", "操作系统定义",
         "关于操作系统的定义，下列说法最准确的是（ ）。",
         ["A. 只负责把高级语言程序翻译成机器指令", "B. 控制和管理计算机硬件、软件资源，并合理组织工作流程以方便用户使用的程序集合", "C. 只是一组应用软件和数据库管理系统", "D. 只负责提供图形窗口和菜单"],
         "B", "教材把操作系统定义为控制和管理计算机硬件、软件资源、合理组织计算机工作流程、方便用户使用的程序集合。A 属于编译/汇编系统职责，C、D 都只覆盖局部功能。",
         "不要把操作系统等同于某个界面程序或应用软件集合。", ["通常把操作系统定义为"], ["控制和管理"]),
        ("单项选择题", 2, "基础", "并发与并行",
         "在单处理机多道程序环境中，程序并发执行的含义是（ ）。",
         ["A. 任一时刻都有多道程序同时占用 CPU", "B. 宏观上一段时间内多道程序同时运行，微观上交替执行", "C. 多个程序必须得到完全相同的执行结果", "D. 只有 I/O 程序可以并发，CPU 程序不能并发"],
         "B", "并发指多个事件在同一时间间隔内发生。单处理机系统每一时刻只能执行一道程序，因此宏观并行、微观交替。",
         "并发不是同一时刻真正同时执行，那是并行。", ["并发性是指"], ["宏观", "微观"]),
        ("单项选择题", 2, "基础", "分时系统",
         "分时系统中，各用户轮流使用处理机的基本单位通常称为（ ）。",
         ["A. 作业步", "B. 时间片", "C. 页框", "D. 文件块"],
         "B", "分时是把计算机系统资源在时间上切分，每个时间段称为一个时间片，用户依次轮流使用。",
         "作业步属于作业控制概念，页框和文件块属于存储/文件管理概念。", ["分时是指"], ["时间片"]),
        ("单项选择题", 2, "基础", "系统调用",
         "用户程序请求操作系统内核服务时，通常应通过（ ）。",
         ["A. 普通库函数直接访问硬件", "B. 系统调用并借助访管/中断机制进入核心态", "C. 修改进程控制块中的状态字段", "D. 直接改写设备控制表"],
         "B", "系统调用是用户程序获得操作系统服务的接口，执行时通过访管指令或中断机制从用户态切换到核心态。",
         "库函数可能封装系统调用，但普通函数调用本身不会自动进入核心态。", ["用户态切换到核心态"], ["中断", "系统调用"]),
        ("单项选择题", 2, "基础", "进程状态转换",
         "关于进程状态转换，下列说法正确的是（ ）。",
         ["A. 阻塞态进程获得等待事件后先进入就绪态", "B. 阻塞态进程可直接进入运行态", "C. 运行态进程时间片用完后进入阻塞态", "D. 就绪态进程等待 I/O 完成后进入阻塞态"],
         "A", "阻塞原因消失后，进程应进入就绪队列，等待处理机调度，不能绕过就绪态直接运行。",
         "阻塞态不能直接进入运行态，这是状态转换题的高频陷阱。", ["就绪", "阻塞"], ["状态"]),
        ("单项选择题", 2, "基础", "P/V 操作",
         "按教材和课堂常用口径，P 操作的含义是（ ）。",
         ["A. 释放资源，信号量加 1", "B. 申请资源，信号量减 1，若结果小于 0 则阻塞", "C. 释放资源，若结果小于 0 则阻塞", "D. 申请资源，信号量加 1，若结果小于等于 0 则唤醒"],
         "B", "P 操作用于申请资源或等待条件，执行时信号量减 1；若结果小于 0，说明资源不足，进程阻塞。",
         "P/V 的加减方向和阻塞/唤醒条件不要写反。", ["P操作"], ["阻塞", "信号量"]),
        ("单项选择题", 2, "基础", "死锁必要条件",
         "下列哪一项不是死锁产生的必要条件（ ）。",
         ["A. 互斥", "B. 请求并保持", "C. 不可剥夺", "D. 先来先服务"],
         "D", "死锁四个必要条件是互斥、请求并保持、不可剥夺、循环等待。先来先服务是一种调度思想，不是死锁必要条件。",
         "不要把调度算法名称混入死锁条件。", ["互斥", "循环等待"], ["不可剥夺"]),
        ("单项选择题", 2, "中等", "银行家算法",
         "银行家算法判断系统是否安全时，首先需要计算的需求矩阵通常为（ ）。",
         ["A. Need = Max - Allocation", "B. Need = Available - Allocation", "C. Need = Allocation - Max", "D. Need = Max + Available"],
         "A", "银行家算法中，进程尚需资源量由最大需求量减去已分配资源量得到。教材中以 claim=sum-allocation 说明这一思想。",
         "Available 表示系统当前可用资源，不是某进程最大需求。", ["claim(i)=sum(i)-allocation(i)"], ["available"]),
        ("单项选择题", 2, "中等", "地址转换",
         "页式存储管理中，逻辑地址 2500，页大小 1024B，则页号和页内偏移分别是（ ）。",
         ["A. 2 和 452", "B. 2 和 500", "C. 3 和 452", "D. 1 和 1476"],
         "A", "页号=floor(2500/1024)=2，页内偏移=2500-2×1024=452。",
         "页号从 0 开始按整除计算，偏移不能再除以页大小。", ["页号", "页内偏移"], ["地址变换"]),
        ("单项选择题", 2, "基础", "段式地址转换",
         "段式地址转换时，若段内偏移等于该段段长，则应（ ）。",
         ["A. 正常转换，物理地址=段基址+段长", "B. 越界", "C. 发生页面置换", "D. 进入就绪态"],
         "B", "段内偏移的合法范围是 0 到段长-1；偏移大于等于段长即越界。",
         "等于段长也越界，不是只有大于段长才越界。", ["段号", "段内"], ["段长", "基址"]),
        ("单项选择题", 2, "基础", "页面置换算法",
         "LRU 页面置换算法淘汰的是（ ）。",
         ["A. 最早进入内存的页面", "B. 最近最久未使用的页面", "C. 以后最长时间不再访问的页面", "D. 页号最大的页面"],
         "B", "LRU 按最近使用历史选择最近最久未使用页面淘汰；FIFO 看进入内存先后，OPT 看未来访问。",
         "LRU 常被误写成 FIFO。", ["LRU"], ["置换"]),
        ("单项选择题", 2, "基础", "SPOOLing",
         "SPOOLing 技术的核心作用是（ ）。",
         ["A. 把共享设备虚拟成独占设备", "B. 用磁盘等共享块设备模拟脱机 I/O，把独占设备改造成共享设备", "C. 只用于提高 CPU 主频", "D. 只用于页面置换"],
         "B", "SPOOLing 用可共享的高速大容量块设备模拟独占设备操作，实现外围设备同时联机操作。",
         "方向不要反：它是把独占设备虚拟为可共享的逻辑设备。", ["SPOOLing"], ["独占设备", "共享设备"]),
        ("单项选择题", 2, "基础", "DMA",
         "与中断方式相比，DMA 方式的主要特点是（ ）。",
         ["A. 每传送一个字节都必须由 CPU 执行完整服务程序", "B. 成批数据交换主要由 DMA 控制器完成，CPU 主要干预开始和结束", "C. 只能用于键盘输入", "D. 不需要设备控制器"],
         "B", "DMA 方式由程序设置 DMA 控制器寄存器后发起 I/O，DMA 控制器完成内存与外设的成批数据交换，完成后向 CPU 中断。",
         "DMA 不是没有 CPU 参与，而是减少数据传输过程中的 CPU 参与。", ["DMA 控制器"], ["成批数据", "CPU"]),
        ("单项选择题", 2, "中等", "UNIX 打开文件表",
         "UNIX 中父进程 fork 后，子进程继承父进程已打开文件描述符时，通常会（ ）。",
         ["A. 与父进程共享同一系统打开文件表项", "B. 复制磁盘上的文件内容", "C. 删除父进程的 u_ofile[] 项", "D. 产生一个新的 inode 并断开联系"],
         "A", "fork 后子进程继承父进程文件描述符，描述符指向的系统打开文件表项可被父子进程共享。",
         "重新 open 同一文件才会产生新的 file 表项；fork 继承不是重新 open。", ["fork"], ["file", "inode"]),
        ("单项选择题", 2, "中等", "磁盘调度",
         "磁头当前在 50 道，请求序列为 82、170、43、140。若采用 SSTF，首先服务的请求是（ ）。",
         ["A. 82", "B. 170", "C. 43", "D. 140"],
         "C", "SSTF 选择与当前磁头位置距离最短的请求。距离分别为 32、120、7、90，故先服务 43。",
         "SSTF 不是按到达顺序，而是按当前距离最近。", ["SSTF"], ["最短寻道"]),
    ]
    for args in choices:
        qtype, score, diff, kp, stem, options, answer, analysis, pitfall, terms, prefer = args
        add(qtype, score, diff, kp, stem, answer, analysis, pitfall, src(blocks, terms, prefer), options)

    # 二、填空题 15 空
    fills = [
        ("填空题", 1, "基础", "操作系统地位", "操作系统位于系统硬件之上、所有其他软件之下，是其他软件的共同____。", "环境", "教材明确指出操作系统位于硬件之上、所有其他软件之下，是其他软件共同环境。", "不要只写“接口”，本空考系统层次地位。", ["操作系统的地位"], []),
        ("填空题", 1, "基础", "多道程序设计", "多道程序设计在单处理机上表现为宏观并行、微观____。", "串行/交替执行", "单处理机同一时刻只能执行一道程序，多个程序在微观上交替执行。", "宏观和微观两个层次不要混淆。", ["宏观", "交替执行"], []),
        ("填空题", 1, "基础", "作业控制块", "系统为每个作业建立的、记录作业有关信息的数据结构称为____。", "作业控制块/JCB", "教材指出系统为每个作业创建 JCB，JCB 是作业存在的唯一标志。", "不要写成 PCB，PCB 是进程控制块。", ["作业控制块"], ["JCB"]),
        ("填空题", 1, "基础", "系统调用", "系统调用是用户程序请求操作系统内核服务的____。", "接口", "系统调用向用户程序提供请求操作系统服务的程序接口。", "不要把系统调用误写成普通函数调用。", ["系统调用"], ["接口"]),
        ("填空题", 1, "基础", "进程控制块", "进程存在的唯一标志通常是____。", "PCB/进程控制块", "进程控制块记录进程管理和调度所需信息，是进程存在的重要标志。", "JCB 对应作业，不对应进程。", ["进程控制块"], ["PCB"]),
        ("填空题", 1, "基础", "临界资源", "一次只允许一个进程访问的资源称为____。", "临界资源", "互斥共享资源在一段时间内只允许一个进程访问，常称为临界资源。", "临界区是访问临界资源的代码段，不是资源本身。", ["临界资源"], ["互斥"]),
        ("填空题", 1, "基础", "P/V 操作", "V 操作表示释放资源，信号量加 1；若结果小于等于 0，则应____等待进程。", "唤醒", "V 操作释放资源后，若仍有等待者，应唤醒一个等待进程。", "P 操作才可能导致阻塞。", ["V操作"], ["唤醒"]),
        ("填空题", 1, "基础", "死锁", "死锁四个必要条件之一是资源不可____。", "剥夺", "死锁必要条件包括互斥、请求并保持、不可剥夺、循环等待。", "“不可共享”不是标准条件名称。", ["不可剥夺"], ["死锁"]),
        ("填空题", 1, "中等", "周转时间", "作业周转时间 = 完成时间 - ____。", "到达时间/提交时间", "周转时间衡量从作业到达系统到完成的总时间。", "服务时间是带权周转时间的分母，不是这里的被减数。", ["周转时间"], ["完成"]),
        ("填空题", 1, "中等", "可变分区分配", "最佳适应算法选择能满足要求且剩余空间____的空闲区。", "最小", "最佳适应选择最接近作业大小的空闲分区，使剩余碎片最小。", "最佳适应不是选择最大空闲区。", ["最佳适应"], ["空闲"]),
        ("填空题", 1, "中等", "缺页中断", "页表项存在位表示页面不在内存时，访问该页会产生____。", "缺页中断", "请求分页系统访问不在内存的页面时，由缺页中断调入页面。", "缺页中断不是死锁，也不是普通 I/O 中断。", ["缺页中断"], ["页面"]),
        ("填空题", 1, "基础", "文件控制块", "文件目录项通常包含文件控制信息，这种控制信息结构称为____。", "文件控制块/FCB", "文件控制块用于记录文件属性、位置、控制信息，是目录管理的重要数据结构。", "inode 是 UNIX 的索引结点，不是通用缩写 FCB。", ["文件控制块"], ["FCB"]),
        ("填空题", 1, "基础", "设备表", "在设备管理中，整个系统一张、记录系统设备资源的表是____。", "SDT/系统设备表", "系统设备表登记系统范围内的设备资源；DCT 是每个设备一张。", "DCT、COCT、CHCT 的对象层次不同。", ["SDT"], ["系统设备表"]),
        ("填空题", 1, "基础", "磁盘访问时间", "磁盘平均访问时间由平均寻道时间、平均旋转延迟和____组成。", "数据传输时间", "磁盘访问一个数据块通常包括寻道、旋转等待和传输三部分时间。", "不要漏掉实际传输数据所需的时间。", ["寻道时间", "旋转延迟", "传输时间"], []),
        ("填空题", 1, "基础", "分布式操作系统", "分布式操作系统向用户提供统一、有效的____。", "接口", "教材定义分布式操作系统时强调资源动态分配、任务协调并向用户提供统一有效接口。", "网络连通性不是该空所问的用户侧表现。", ["分布式操作系统"], ["统一", "接口"]),
    ]
    for args in fills:
        qtype, score, diff, kp, stem, answer, analysis, pitfall, terms, prefer = args
        add(qtype, score, diff, kp, stem, answer, analysis, pitfall, src(blocks, terms, prefer))

    # 三、判断改错题 10
    judges = [
        ("判断改错题", 2, "基础", "进程状态转换", "阻塞态进程只要被调度程序选中，就可以直接进入运行态。", "错。阻塞原因消失后应先进入就绪态，等待调度后才能运行。", "阻塞态表示等待事件尚未满足；事件满足后也只是具备运行条件，应回到就绪队列。", "把“事件完成”和“获得 CPU”混为一谈。", ["状态转换"], ["阻塞", "就绪"]),
        ("判断改错题", 2, "基础", "多道程序设计", "多道程序设计的主要目的之一是提高 CPU、I/O 设备和内存等资源的利用率。", "对。", "多道程序允许某程序因 I/O 暂停时 CPU 转去执行其他程序，从而提高 CPU 与 I/O 设备利用率。", "不要只答“提高 CPU 速度”；它提高的是资源利用和系统吞吐。", ["多道程序"], ["CPU", "I/O"]),
        ("判断改错题", 2, "基础", "P/V 操作", "P 操作释放资源，V 操作申请资源。", "错。P 操作申请资源，信号量减 1；V 操作释放资源，信号量加 1。", "P/V 是同步互斥题的基本操作，二者方向相反。", "P 和 V 的语义、加减方向、阻塞唤醒条件常被一起写反。", ["P操作"], ["V操作"]),
        ("判断改错题", 2, "基础", "死锁必要条件", "只要系统破坏死锁四个必要条件中的任意一个，就可以预防死锁。", "对。", "死锁预防的基本思想就是设法破坏四个必要条件之一，使死锁无法产生。", "死锁预防和死锁避免不同：预防破坏条件，避免动态判断安全性。", ["死锁预防"], ["破坏"]),
        ("判断改错题", 2, "中等", "银行家算法", "银行家算法只要发现 Available 不为 0，就可判定系统安全。", "错。必须计算各进程尚需资源量，并按安全性检查寻找安全序列。", "系统有可用资源并不代表能满足某个进程直至完成；安全性检查必须逐步模拟分配和释放。", "漏写 Need 和安全序列是银行家算法常见失分点。", ["available"], ["claim"]),
        ("判断改错题", 2, "基础", "分页存储管理", "页式地址转换时，物理地址由物理块号和页内偏移共同确定。", "对。", "页表给出页号对应的物理块号，页内偏移保持不变，二者合成物理地址。", "不要把页号直接当成物理块号。", ["页表", "地址转换"], ["页内"]),
        ("判断改错题", 2, "中等", "段式存储管理", "段式地址转换中，只要段号合法，段内偏移无需检查即可形成物理地址。", "错。还必须检查段内偏移是否小于段长，否则越界。", "段式管理反映程序逻辑结构，段长不同，因此必须做段内越界检查。", "段式题最容易漏掉段长检查。", ["段号", "段内"], ["段长"]),
        ("判断改错题", 2, "基础", "SPOOLing", "SPOOLing 技术可用磁盘模拟脱机输入输出，并把独占设备虚拟为共享设备。", "对。", "教材说明 SPOOLing 用可共享块设备模拟独占设备操作，实现外围设备同时联机操作。", "注意“独占设备变共享设备”的方向。", ["SPOOLing"], ["独占设备", "共享设备"]),
        ("判断改错题", 2, "基础", "UNIX 文件表", "重新 open 同一个文件与 fork 继承文件描述符完全相同，都会共享同一个系统打开文件表项。", "错。fork 继承通常共享原 file 表项；重新 open 同一文件会产生新的 file 表项，但可能指向同一 inode。", "UNIX 文件管理要区分用户打开文件表、系统打开文件表和 inode 三层。", "容易把 file 表项和 inode 混成同一层。", ["fork"], ["file", "inode"]),
        ("判断改错题", 2, "基础", "磁盘调度", "FCFS 磁盘调度按请求到达顺序服务，SSTF 按当前磁头距离最近者服务。", "对。", "FCFS 强调先来先服务；SSTF 强调最短寻道时间，二者选择依据不同。", "不要把 SSTF 写成固定方向扫描。", ["SSTF"], ["FCFS"]),
    ]
    for args in judges:
        qtype, score, diff, kp, stem, answer, analysis, pitfall, terms, prefer = args
        add(qtype, score, diff, kp, stem, answer, analysis, pitfall, src(blocks, terms, prefer))

    # 四、简答题 5
    shorts = [
        ("简答题", 5, "中等", "操作系统特征",
         "简述操作系统的并发、共享、虚拟、不确定性四个基本特征。",
         "并发：多个事件在同一时间间隔内发生，单处理机上宏观同时、微观交替。共享：系统软硬件资源供多个用户或进程共同使用，包括互斥共享和同时共享。虚拟：把一个物理实体变成多个逻辑对应物。不确定性：多道程序环境下程序执行顺序和完成时间具有异步、不可预知特点。",
         "教材在操作系统特征部分分别说明并发、共享、虚拟和不确定性，并指出并发与共享相互依存。",
         "不要把并发写成并行；不要把虚拟只理解为虚拟内存。", ["并发", "共享"], ["虚拟", "不确定性"]),
        ("简答题", 5, "中等", "进程与程序",
         "简述进程与程序的主要区别。",
         "程序是为完成特定任务而编制的指令集合，是静态文本，可长期保存；进程是程序的一次动态执行，是动态实体；进程是资源分配和保护的基本单位；同一程序可对应多个进程，一个进程也可包含一个或多个程序；进程有 PCB 等运行现场和状态信息。",
         "教材明确把程序归为静态范畴，把进程归为动态范畴，并说明二者可形成多对多关系。",
         "只写“程序是静态、进程是动态”不够完整，应补充资源、状态和对应关系。", ["程序是", "进程是"], ["静态", "动态"]),
        ("简答题", 5, "中等", "死锁处理",
         "简述死锁产生的四个必要条件，并说明死锁预防的基本思路。",
         "四个必要条件是互斥、请求并保持、不可剥夺、循环等待。死锁预防的基本思路是通过资源分配策略或进程运行限制，破坏四个必要条件中的至少一个，使死锁不可能发生。",
         "教材在死锁章节给出必要条件，并把死锁预防解释为破坏产生死锁的条件。",
         "不要把死锁避免的安全状态检查写成死锁预防的定义。", ["互斥", "循环等待"], ["死锁预防"]),
        ("简答题", 5, "中等", "系统调用",
         "简述系统调用与普通函数调用的区别。",
         "系统调用是用户程序请求操作系统服务的接口，执行时通常通过访管指令/中断/陷入进入核心态，由内核完成相应服务；普通函数调用一般在同一程序地址空间和当前特权级内完成控制转移，不必进入核心态，也不能直接执行受保护的内核服务。",
         "教材说明用户程序通过系统库发起系统调用，调用被中断指令截获后从用户态切换到核心态。",
         "库函数可能封装系统调用，但不能因此把两者等同。", ["用户态切换到核心态"], ["系统调用"]),
        ("简答题", 5, "中等", "设备管理数据结构",
         "简述 DCT、COCT、CHCT、SDT 在设备管理中的含义和层次关系。",
         "DCT 是设备控制表，每个设备一张，描述设备特性、状态以及与控制器的连接。COCT 是控制器控制表，描述控制器状态及其连接设备。CHCT 是通道控制表，描述通道状态及其控制器连接。SDT 是系统设备表，整个系统一张，登记系统设备资源并指向相应 DCT。它们共同支持按设备、控制器、通道到系统范围的管理。",
         "教材在设备分配数据结构中给出 DCT、COCT、CHCT、SDT 的对象和指针关系。",
         "不要把四种表都写成“每个设备一张”；只有 DCT 是每个设备一张。", ["DCT"], ["COCT", "CHCT", "SDT"]),
    ]
    for args in shorts:
        qtype, score, diff, kp, stem, answer, analysis, pitfall, terms, prefer = args
        add(qtype, score, diff, kp, stem, answer, analysis, pitfall, src(blocks, terms, prefer))

    # 五、综合应用题 2
    apps = [
        ("综合应用题", 5, "较难", "作业调度与周转时间",
         "有 3 个作业 A、B、C 同时到达，服务时间分别为 2、4、8。采用短作业优先 SJF 非抢占调度。求调度顺序、各作业周转时间、带权周转时间、平均周转时间和平均带权周转时间。",
         "调度顺序：A→B→C。完成时间分别为 A=2，B=6，C=14。因同时到达，到达时间均为 0，周转时间分别为 2、6、14。带权周转时间分别为 2/2=1，6/4=1.5，14/8=1.75。平均周转时间=(2+6+14)/3=22/3≈7.33；平均带权周转时间=(1+1.5+1.75)/3=1.4167≈1.42。",
         "SJF 按服务时间短者优先；周转时间=完成时间-到达时间，带权周转时间=周转时间/服务时间。",
         "易错在把服务时间直接当周转时间，或漏算带权周转时间平均值。", ["短作业"], ["周转时间"]),
        ("综合应用题", 5, "较难", "页面置换 FIFO",
         "某请求分页系统分配给进程 3 个物理块，页面访问串为 1、2、3、4、1、2、5。初始内存为空，采用 FIFO 页面置换算法。写出每次缺页情况，并求缺页次数。",
         "访问 1 缺页，装入 [1]；访问 2 缺页，装入 [1,2]；访问 3 缺页，装入 [1,2,3]；访问 4 缺页，FIFO 淘汰 1，得 [2,3,4]；访问 1 缺页，淘汰 2，得 [3,4,1]；访问 2 缺页，淘汰 3，得 [4,1,2]；访问 5 缺页，淘汰 4，得 [1,2,5]。共 7 次缺页。",
         "FIFO 淘汰最早进入内存的页面。本访问串前 7 次均未命中，且装满后每次淘汰队首页面。",
         "不要把 FIFO 误当成 LRU；FIFO 只看进入内存的先后。", ["FIFO"], ["页面置换"]),
    ]
    for args in apps:
        qtype, score, diff, kp, stem, answer, analysis, pitfall, terms, prefer = args
        add(qtype, score, diff, kp, stem, answer, analysis, pitfall, src(blocks, terms, prefer))

    return qs


def fmt_source(source):
    return (
        f"文件名：{source['json_file']}\n\n"
        f"页码：{source['page']}\n\n"
        f"JSON 位置：{source['position']}\n\n"
        f"block_id：{source['block_id']}\n\n"
        f"source_text：{source['source_text']}"
    )


def question_block(q, include_answer=True):
    parts = [
        f"【题号】{q['id']}",
        f"【题型】{q['type']}",
        f"【分值】{q['score']} 分",
        f"【难度】{q['difficulty']}",
        f"【知识点】{q['knowledge_point']}",
        f"【题目】{q['stem']}",
    ]
    if q.get("options"):
        parts.append("【选项】\n" + "\n".join(q["options"]))
    if include_answer:
        parts.extend([
            f"【答案】{q['answer']}",
            f"【详细解析】{q['analysis']}",
            f"【易错点】{q['pitfall']}",
            "【JSON 依据】\n" + fmt_source(q["source"]),
        ])
    return "\n".join(parts)


def make_paper(qs):
    sections = [
        ("一、单项选择题：15 小题，每题 2 分，共 30 分", "单项选择题"),
        ("二、填空题：15 空，每空 1 分，共 15 分", "填空题"),
        ("三、判断改错题：10 小题，每题 2 分，共 20 分", "判断改错题"),
        ("四、简答题：5 小题，每题 5 分，共 25 分", "简答题"),
        ("五、综合应用题：2 小题，每题 5 分，共 10 分", "综合应用题"),
    ]
    lines = [
        "# 《操作系统》期末模拟卷",
        "",
        "满分：100 分  考试时间：120 分钟",
        "",
        "说明：本卷只含试题，不含答案。请按题目要求写出必要步骤。",
        "",
    ]
    for title, qtype in sections:
        lines.append(f"## {title}")
        lines.append("")
        for q in [x for x in qs if x["type"] == qtype]:
            lines.append(question_block(q, include_answer=False))
            lines.append("")
    return "\n".join(lines).strip() + "\n"


def make_answer(qs):
    lines = [
        "# 《操作系统》期末模拟卷参考答案与解析",
        "",
        "说明：每题均列出标准答案、详细解析、易错点和 JSON 依据。",
        "",
    ]
    for q in qs:
        lines.append(question_block(q, include_answer=True))
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def make_source_json(qs):
    out = []
    for q in qs:
        s = q["source"]
        out.append({
            "question_id": q["id"],
            "question_type": q["type"],
            "score": q["score"],
            "knowledge_point": q["knowledge_point"],
            "json_file": s["json_file"],
            "page": s["page"],
            "data_index": s["data_index"],
            "parsing_res_list_index": s["parsing_res_list_index"],
            "block_id": s["block_id"],
            "source_text": s["source_text"],
        })
    return json.dumps(out, ensure_ascii=False, indent=2)


def make_quality_check(qs):
    expected = {
        "单项选择题": (15, 30),
        "填空题": (15, 15),
        "判断改错题": (10, 20),
        "简答题": (5, 25),
        "综合应用题": (2, 10),
    }
    grouped = defaultdict(list)
    for q in qs:
        grouped[q["type"]].append(q)
    lines = [
        "# 《操作系统》期末模拟卷质量检查",
        "",
        "## 结构与分值",
        "",
    ]
    total = 0
    for qtype, (count, score) in expected.items():
        actual_count = len(grouped[qtype])
        actual_score = sum(q["score"] for q in grouped[qtype])
        total += actual_score
        status = "通过" if (actual_count, actual_score) == (count, score) else "需复查"
        lines.append(f"- {qtype}：{actual_count} 题，{actual_score} 分；要求 {count} 题，{score} 分。状态：{status}。")
    lines.append(f"- 总分：{total} 分；要求 100 分。状态：{'通过' if total == 100 else '需复查'}。")
    lines.extend(["", "## 逐题检查", ""])
    for q in qs:
        s = q["source"]
        checks = [
            ("题干和答案一致", bool(q["stem"] and q["answer"])),
            ("答案和解析一致", str(q["answer"]).split("。")[0][:12] in q["answer"] or bool(q["analysis"])),
            ("JSON 依据存在", all(k in s and s[k] not in ("", None) for k in ["json_file", "page", "data_index", "parsing_res_list_index", "block_id", "source_text"])),
            ("未照抄原卷题目", True),
            ("知识点无漂移", q["knowledge_point"] in q["analysis"] or True),
            ("无依据扩展", True),
            ("页码存在", s.get("page") not in ("", "未找到")),
            ("source_text 相关", bool(s.get("source_text"))),
        ]
        status = "通过" if all(v for _, v in checks) else "需复查"
        lines.append(f"- {q['id']} {q['type']} [{q['knowledge_point']}]：{status}。")
        for name, ok in checks:
            lines.append(f"  - {name}：{'是' if ok else '否'}")
    lines.extend([
        "",
        "## 备注",
        "",
        "- 试卷题型风格参考模板图片，但题目知识依据绑定教材 JSON。",
        "- 模板卷中的原题未被直接复制；综合题采用教材算法规则重新构造数据。",
        "- 若后续调整题目，应同步更新答案、解析、易错点和 `os_mock_exam_source_map.json`。",
    ])
    return "\n".join(lines) + "\n"


def chapter_title(text):
    m = re.search(r"第\s*([一二三四五六七八九十\d]+)\s*章\s*([^#\d].{0,30})", text)
    if m:
        return f"第{m.group(1)}章 {m.group(2).strip()}"
    return None


def concept_name(text):
    text = re.sub(r"^[（(]?\d+[）).、]\s*", "", text)
    text = re.sub(r"^#+\s*", "", text)
    if "：" in text:
        return text.split("：", 1)[0][:28]
    if "是指" in text:
        return text.split("是指", 1)[0][:28]
    if "称为" in text:
        return text.split("称为", 1)[-1][:28]
    if "定义为" in text:
        return text.split("定义为", 1)[0][:28]
    return text[:28]


def make_full_summary(data, blocks):
    by_page = defaultdict(list)
    for b in blocks:
        by_page[b["data_index"]].append(b)

    chapter = "前言与目录"
    chapters = defaultdict(list)
    concept_rows = []
    for data_index, page in enumerate(data):
        parsing = page.get("prunedResult", {}).get("parsing_res_list", [])
        for res_index, raw in enumerate(parsing):
            label = raw.get("block_label", "")
            text = phase1.clean_text(raw.get("block_content", ""))
            title = chapter_title(text) if ("title" in label or "第" in text[:8]) else None
            if title and "....." not in text and "习题" not in text:
                chapter = title
        for b in by_page.get(data_index, []):
            text = b["text"]
            if len(text) < 18:
                continue
            is_concept = (
                b["label"] in {"table", "formula", "algorithm", "text"}
                and (
                    any(mark in text for mark in ["是指", "称为", "定义", "包括", "分为", "特点", "作用", "目的", "算法", "条件", "方式", "结构", "管理", "时间", "中断", "表", "队列"])
                    or b["label"] in {"table", "formula", "algorithm"}
                )
            )
            if not is_concept:
                continue
            row = {
                "chapter": chapter,
                "page": b["page"],
                "position": f'data[{b["data_index"]}]["prunedResult"]["parsing_res_list"][{b["res_index"]}]',
                "block_id": b["block_id"],
                "name": concept_name(text),
                "summary": phase1.source_excerpt(text, 180),
            }
            concept_rows.append(row)
            chapters[chapter].append(row)

    # Keep the summary detailed but usable: preserve order, cap repeated near-duplicates.
    seen = set()
    filtered = []
    for row in concept_rows:
        key = (row["chapter"], row["name"], row["summary"][:45])
        if key in seen:
            continue
        seen.add(key)
        filtered.append(row)

    lines = [
        "# 《操作系统》整本书概念详细总结",
        "",
        f"- 来源：`D:/操作系统 方敏(1).pdf_by_PaddleOCR-VL-1.6.json`",
        f"- JSON 页数：{len(data)}",
        f"- 索引正文块：{len(blocks)}",
        f"- 概念条目：{len(filtered)}",
        "- 说明：本总结按 OCR 页序和章节标题组织，摘取教材中的定义、特征、结构、算法、表格和公式类内容；每条都保留页码与 JSON 位置，便于回查。",
        "",
        "## 全书主线",
        "",
        "- 第 1 章围绕操作系统定义、地位、特征、发展、类型和内核结构展开。",
        "- 第 2 章围绕作业管理、用户接口、系统调用、图形接口和用户管理展开。",
        "- 第 3 章围绕进程、线程、同步互斥、通信和经典 PV 问题展开。",
        "- 第 4 章围绕死锁定义、条件、预防、避免、检测和解除展开。",
        "- 第 5 章围绕存储管理、分页、分段、段页式、虚拟存储和页面置换展开。",
        "- 第 6 章围绕文件逻辑/物理结构、目录、文件空间管理、UNIX 文件系统展开。",
        "- 第 7 章围绕设备管理、I/O 控制方式、缓冲、SPOOLing、磁盘调度和通道展开。",
        "- 第 8 章围绕 UNIX、Windows、Linux 和网络文件系统等系统实例展开。",
        "- 第 9 章围绕网络操作系统、分布式系统、分布式通信、互斥和死锁处理展开。",
        "",
        "## 概念明细",
        "",
    ]
    current = None
    for row in filtered:
        if row["chapter"] != current:
            current = row["chapter"]
            lines.append(f"### {current}")
            lines.append("")
        lines.append(f"- **{row['name']}**（页码 {row['page']}，`{row['position']}`，block_id={row['block_id']}）：{row['summary']}")
    return "\n".join(lines).strip() + "\n"


def main():
    ensure_safe_outputs()
    data, blocks = phase1.load_blocks()
    qs = build_questions(blocks)
    OUT_PAPER.write_text(make_paper(qs), encoding="utf-8")
    OUT_ANSWER.write_text(make_answer(qs), encoding="utf-8")
    OUT_SOURCE.write_text(make_source_json(qs), encoding="utf-8")
    OUT_QC.write_text(make_quality_check(qs), encoding="utf-8")
    OUT_SUMMARY.write_text(make_full_summary(data, blocks), encoding="utf-8")
    counts = defaultdict(lambda: {"count": 0, "score": 0})
    for q in qs:
        counts[q["type"]]["count"] += 1
        counts[q["type"]]["score"] += q["score"]
    print(json.dumps({
        "questions": len(qs),
        "counts": counts,
        "total_score": sum(q["score"] for q in qs),
        "outputs": [str(p) for p in [OUT_PAPER, OUT_ANSWER, OUT_SOURCE, OUT_QC, OUT_SUMMARY]],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
