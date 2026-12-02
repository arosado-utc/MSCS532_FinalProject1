# Caching a Redundant Expensive Operation in a Bytecode Runner

## Introduction

Performance bugs live in high performance computing. Applications process large amounts of data on expensive high performance machines, and a program that is correct but slow wastes that machine power and wastes the research that depends on it. The study for this course catalogs exactly this problem. Azad, Iqbal, Hassan, and Roy (2023) examined 1,729 performance commits from 23 HPC projects and identified 186 performance issues. The performance issues are each classified by root cause, and then classified by each fix as well.

The report below follows this study where I select one technique (Caching) and I justify the choice. I will discuss the strengths and the weaknesses of the technique, and I show my results and how I used them in Python. I will then describe a small Python prototype that implements the techniques chosen and measures them. The prototype runs a countdown workload on a small byte code machine in two ways and the main difference is whether the machine keeps a translation cache. The report closes by comparing the measured improvements against what the study leads me to expect. That’s the main lesson I took away from the project.

## The Study

The study is large as the authors collect 1,729 performance commits from 23 open-source HPC projects. The projects span across multiple disciplines such as machine learning, molecular dynamics, linear algebra, and computational geometry. The authors read the commits by hand and recorded the 186 that were performance issues. Every issue got a root cause label, and every fix got a fix type label.

Their results show ten top-level categories with three of them holding most of the issues. The biggest issue was inefficient implementation of the algorithm, the data structure, or the computational kernel. That accounted for the first at 39.3 percent of the issues. Inefficient code for the target micro-architecture came in second at 31.2 percent. While missing parallelism and inefficient parallelization come third at 14.5 percent. Those three categories cover 85 percent of the 186 issues.

Algorithm and data structure were the largest category and held 73 of the 186 issues. The category then splits into six subcategories. Computationally expensive operation was the largest with 29 issues. Redundant operation is next largest with 16, and unnecessary operation is next with 13. The remaining three subcategories are frequent function call, inefficient data structure, and improper data type. The paper states that expensive operations can often be bypassed with compile-time evaluation, strength reduction, approximation, caching, or reduced precision arithmetic. Caching is named directly, and it is the technique I took from the study.

This study also measures the cost of the fixes. The median fix patch is 35 lines of code, and experienced developers make most of the fixes. With time being a factor choice of technique narrowed as a technique that required a large and risky patch would have been hard to justify in a small prototype. Caching requires a small local change.

## Choosing the Technique

I picked the technique a little earlier, but allow me to lay out a few reasons why I decided to go with caching as my chosen technique. The first reason I chose caching is that the study has a lot of data to support the choice. Caching is named as a fix for expensive operation, and expensive operation is the largest subcategory of the largest root cause category. A technique that addresses the most common bug in the study is definitely a good choice for a project built on that study.

The second reason for selecting caching is because it is the core technique in emulation, and I have been focused on emulation this whole term. My earlier course project was an emulator with a translation cache, and I keep meeting the same problem. An emulator translates foreign machine code into host instructions, and a hot loop in the guest program makes the translator re-translate the same block of code over and over. The block does not change, so the work is redundant and a translation cache store can be used to translate the block and reuse it. QEMU works this way (Bellard, 2005), and Dynamo works this way (Bala, Duesterwald, and Banerjia, 2000). The prototype in this report is a small version with the same idea.

The third reason for selecting caching is that caching is easy to measure. The expensive operation is a countable event and I can count how many times the translator runs. The naive runner and the cached runner give two exact integers. That is stronger evidence than wall time alone since it separates the algorithmic effect from machine noise.

## Strengths and Weaknesses of Caching

Caching does not solve all performance issues since it has its own strengths and weaknesses. There are three strengths that caching provides. The first is that it removes repeated work without changing the result. If the expensive operation gives the same output for the same input then computing it once and storing the result is safe. The second strength of caching is its lookup cost. A dictionary lookup in Python is constant time on average (Cormen et al., 2022), so the cached path is cheap. The third strength of cache is that the change is local. Since the fix is local, it touches the fetch step only and the rest of the program is untouched.

As mentioned above, caching also has three weaknesses. The first weakness would be its memory. A cache is extra state, and it grows with the number of distinct items it has to store. A system bounds the size and evicts entries, which brings in a policy decision. LRU is a simple policy, and policies such as 2Q and ARC adapt to the access pattern (Johnson and Shasha, 1994; Megiddo and Modha, 2004). The prototype we work on later will store every entry since the program has only 17 addresses, so eviction never happens.

The second weakness for cache is staleness. A cached value becomes wrong the moment its input changes. If the program text changes, every entry in a translation cache must be discarded, and a stale entry gives a wrong result with no error. Unfortunately this is the correctness cost of the caching technique, and it is the reason emulators key the cache by the address of the code and invalidate on writes.

The third weakness is that caching does not fix the underlying operation. It avoids paying for the operation again. If the operation should not have been paid even once, then the right fix is a different one, and the unnecessary-operation subcategory of the study is exactly that case.

For the prototype we will use a technique that is straightforward in Python. The basic structure will be a plain dictionary, and the key will identify the work while the value is the result of the work. For a translation cache the key is the program counter, and the value is the translated block. The standard library offers functools.lru_cache for a bounded LRU cache around a function, which is the same idea wrapped in a decorator. These tools are part of why caching is a good first optimization to measure.

## Prototype Design

The prototype is a small stack based byte code machine, and it lives in vm.py. The program is a flat list of pairs, and each pair is an opcode and an operand. The machine state is a program counter and a value stack. There are ten opcodes and the workload is a countdown loop.

The workload counts down from a limit to zero. On every full iteration the loop decrements the countdown, tests it, and then runs a fixed amount of arithmetic on it. The arithmetic is a small expression that is computed and discarded, and it exists to give the loop real work to do. Table 1 shows the layout of the generated program. The prologue pushes the limit, while the loop head decrements and tests. The loop body does the arithmetic and jumps back. The exit block holds. The loop head and the loop body are the hot basic blocks, and they run on the order of limit times.

*Table 1: Layout of the workload program. The loop head is pc1 through pc6, and the loop body is pc7 through pc15.*

| Address | Instruction | Purpose |
|---|---|---|
| pc0 | PUSH limit | Prologue. Push the countdown. |
| pc1 | PUSH 1 | Loop head. Push the decrement. |
| pc2 | SUB | countdown = countdown − 1. |
| pc3 | DUP | Keep a copy for the test. |
| pc4 | PUSH 0 | Push the test value. |
| pc5 | CMP | Push 1 if 0 < countdown − 1. |
| pc6 | JZ pc16 | Exit when the countdown reaches zero. |
| pc7 | DUP | Keep the countdown alive for the next round. |
| pc8 | PUSH 3 | Start the arithmetic. |
| pc9 | MUL | Three times the countdown. |
| pc10 | PUSH 7 | Add the constant. |
| pc11 | ADD | Three times the countdown plus seven. |
| pc12 | PUSH 5 | Multiply by five. |
| pc13 | MUL | Finish the expression. |
| pc14 | POP | Discard the result. |
| pc15 | JMP pc1 | Jump back to the loop head. |
| pc16 | HLT | Exit block. Stop the machine. |

The translation step is the expensive step. An instruction is bytecode, and it must be decoded into a named primitive operation before the runner can execute it. The translator, which lives in vm.py, decodes the basic block that starts at a program counter, up to the next branch or halt. It counts every decode it performs, and the counter is shared with the caller so the number is exact.

The two runners differ in how often they call the translator. The naive runner is in naive_runner.py and it re-translates the block on every fetch. The cached runner lives in cached_runner.py and keeps a dictionary from program counter to translated block. A fetch that misses the cache translates the block once and stores it, and every later fetch of the same program counter is a lookup. Figure 1 shows both fetch paths.

![Figure 1. The two fetch paths.](plots/fig0_runners.png)

*Figure 1. The fetch path of each runner. The naive runner re-translates the block on every fetch, and the cached runner translates each program counter once.*

Both runners have to agree. The machine ships with the Python reference in vm.py that runs the same workload with no machine at all. The benchmark asserts that both runners produce the same final value (zero) on every limit and every repeat.

## Method

The benchmark sweeps across five loop limits which are 2,000, 20,000, 200,000, 1,000,000, and 2,000,000. For each limit it runs each runner three times and keeps the best wall time. The machine I ran this on is a Mac with an Apple silicon M3, running macOS, and the interpreter is CPython.

Each full loop iteration fetches 15 instructions and the prologue, the short final iteration, and the halt add a small constant, so the total fetch count is 15 times the limit minus 7. The benchmark records the exact decode count from the translator counter, the best wall time in milliseconds, and the speedup of the cached runner over the naive one. The results go to results/cache_sweep.csv, and plots.py builds the figures from that file.

## Results

Table 2 is the sweep, and Figures 2, 3, and 4 are built from it.

*Table 2. The benchmark sweep. Times are the best of three runs in milliseconds, and speedup is the naive time divided by the cached time.*

| Limit | Fetches | Naive decodes | Cached decodes | Naive ms | Cached ms | Speedup |
|---|---|---|---|---|---|---|
| 2,000 | 29,993 | 131,963 | 74 | 12.56 | 2.41 | 5.21 |
| 20,000 | 299,993 | 1,319,963 | 74 | 122.98 | 23.47 | 5.24 |
| 200,000 | 2,999,993 | 13,199,963 | 74 | 1227.79 | 233.35 | 5.26 |
| 1,000,000 | 14,999,993 | 65,999,963 | 74 | 6170.62 | 1175.79 | 5.25 |
| 2,000,000 | 29,999,993 | 131,999,963 | 74 | 12445.93 | 2362.05 | 5.27 |

The decode count is the cleanest part of the result. The naive runner decodes 131,963 instructions at the smallest limit and 131,999,963 at the largest. The count grows linearly with the limit, and the slope is 66 decodes per full loop iteration. The cached runner decodes exactly 74 instructions at every limit. That number is constant, and it is the cost of one first pass over the 17 program counters, because no later fetch translates anything. Figure 2 shows the contrast on a log scale, and the rising line and the flat line never meet.

![Figure 2. Decode counts.](plots/fig1_decodes.png)

*Figure 2. Instructions decoded by each runner over the loop limit, on a log scale.*

The wall time follows the same pattern. The naive runner takes 12.56 milliseconds at the 2,000 limit and 12,445.93 milliseconds at the 2,000,000 limit. The cached runner takes 2.41 milliseconds and 2,362.05 milliseconds over the same range. Figure 3 shows both curves on a log scale, and the two lines are nearly parallel, which means both times scale linearly with the limit.

![Figure 3. Wall time.](plots/fig2_wall_time.png)

*Figure 3. Wall time of both runners over the loop limit, on a log scale.*

The speedup is stable. It is 5.21, 5.24, 5.26, 5.25, and 5.27 across the five limits. Figure 4 shows it as a flat line near 5.25. The cached runner is about five times faster at every size, and the ratio does not grow as the workload grows.

![Figure 4. Speedup.](plots/fig3_speedup.png)

*Figure 4. Speedup of the cached runner over the naive runner for each limit.*

## Problems Encountered

Mistakes were made! I encountered three problems before I could trust the numbers being produced and each one was a different type of failure. The first problem was in the program builder. Instructions with no operand were being emitted as bare integers instead of opcode and operand pairs. The translator unpacks a pair on every instruction, so the first no operand instruction crashed it with a type error. I found the bug by dumping the generated program for a small limit and reading the instructions one by one. The fix was to emit a zero operand for every opcode.

The second problem was in the stack discipline of the workload. The loop body consumed the countdown value and the next round had nothing to work on so the runner ran out of values and raised an index error. The fix was that I added a duplicate before the arithmetic so the countdown survives the round. The bug taught me that the value stack has to be checked by hand.

The third problem was in the measurement. My first guess at the fetch count was off by a constant and I re-derived the count by hand for small limits and corrected the benchmark. The timing was noisy at the smallest limit, so the benchmark took the best of three runs and started the sweeps at 2,000. The assertion that both runners produce zero on every run is what kept the bugs from hiding, because it fails loudly the moment either runner computes the wrong value.

## Lessons Learned

The study taught me to expect two things. The first is that caching should remove the repeated expensive operation and the second is that the wall time gain should track the share of the time that the operation occupied. I measured both, and they come out different from what I expected.

The first expectation holds as the decode count goes from linear to constant. That is the algorithmic claim of the technique and we were able to confirm it with the prototype. The naive runner pays 66 decodes for every full loop iteration, and the cached runner pays nothing after the first pass. The study calls this the expensive-operation subcategory, and the fix is exactly what the taxonomy predicts. The redundant expensive work is removed, and the count is the proof.

The second expectation is where the result surprised me. The wall time speedup is about 5.25 and stays flat. I expected the speedup to grow with the limit since the removed work grows with the limit. The reason it does not grow is that both runners pay the same execution cost on every iteration. The translation cost is a fixed fraction of the total, so removing it gives a fixed ratio. In Python the execution cost per iteration is high, because every instruction runs through a dispatch chain in the interpreter. That interpreter floor keeps the ratio near 5.25 no matter how long the loop runs. In a C emulator the same fix tends to remove a larger share of the time, because execution is cheap next to translation. The lesson here was that the metric depends on the machine. The decode count tells the algorithmic truth, and the wall time tells the price the machine actually paid.

The lesson I carry into real work is about the limits of the technique. The cache is correct only because the blocks do not change. If the program text changed, every entry would have to be invalidated, and a stale entry would give a wrong result with no error. That is the trade-off I will check every time I add a cache to a real system. I will measure the operation count first, then the wall time, and then ask whether the cached input can change.

## Conclusion

Caching is a small change with a large, measurable effect. In the prototype we used one dictionary and one lookup before the translator and it takes the decode count from linear to constant. The measured wall-time speedup is about 5.25 and stable across the sweep. The technique addresses the largest subcategory of the largest bug class in the study. This technique is the same that makes emulation on QEMU, Dolphin, RPCS3 usable. I would apply this technique again, and I would check the staleness condition and the memory cost first, because those are the two places the technique can fail.

## References

Azad, M. A. K., Iqbal, N., Hassan, F., & Roy, P. (2023). An empirical study of high performance computing (HPC) performance bugs. In *2023 IEEE/ACM 20th International Conference on Mining Software Repositories (MSR)* (pp. 194–206). IEEE. https://doi.org/10.1109/MSR59073.2023.00037

Bala, V., Duesterwald, E., & Banerjia, S. (2000). Dynamo: A transparent dynamic optimization system. In *Proceedings of the ACM SIGPLAN 2000 Conference on Programming Language Design and Implementation (PLDI '00)* (pp. 1–12). ACM. https://doi.org/10.1145/349299.349303

Bellard, F. (2005). QEMU, a fast and portable dynamic translator. In *Proceedings of the FREENIX Track: 2005 USENIX Annual Technical Conference* (pp. 41–46). USENIX Association. https://www.usenix.org/conference/2005-usenix-annual-technical-conference/qemu-fast-and-portable-dynamic-translator

Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C. (2022). *Introduction to algorithms* (4th ed.). MIT Press.

Hennessy, J. L., & Patterson, D. A. (2019). *Computer architecture: A quantitative approach* (6th ed.). Morgan Kaufmann.

Johnson, T., & Shasha, D. (1994). 2Q: A low overhead high performance buffer management replacement algorithm. In *Proceedings of the 20th VLDB Conference* (pp. 439–450). VLDB Endowment. https://www.vldb.org/conf/1994/P439.PDF

Megiddo, N., & Modha, D. S. (2004). Outperforming LRU with an adaptive replacement cache algorithm. *IEEE Computer, 37*(4), 58–65. https://doi.org/10.1109/MC.2004.1297303
