"""cached_runner.py - Run the machine with a translation cache.

This runner is the "after" half of the project. It keeps a
dictionary that maps a program counter to the translated basic
block that starts there. A fetch that misses the cache translates
the block once and stores it, and every later fetch of the same
block is a dictionary lookup. The loop body of the workload is
translated a constant number of times no matter how long the loop
runs, which is the caching fix for the redundant expensive
operation that the naive runner pays on every fetch.
"""

from vm import translate_block


def run(prog, decode_counter, fetch_limit=10 ** 9):
    """Execute prog to completion with a block translation cache.

    Returns the final value on the stack. The decode counter is
    shared with the caller so the number of decodes is exact.
    """
    stack = []
    pc = 0
    fetches = 0
    n = len(prog)
    cache = {}
    while pc < n:
        fetches += 1
        if fetches > fetch_limit:
            raise RuntimeError("fetch limit exceeded")
        # The cached fetch. Translate only on a miss.
        block = cache.get(pc)
        if block is None:
            block = translate_block(prog, pc, decode_counter)
            cache[pc] = block
        name, arg = block[0]
        # Execute the single translated instruction.
        if name == "PUSH":
            stack.append(arg)
        elif name == "ADD":
            a = stack.pop()
            stack.append(stack.pop() + a)
        elif name == "SUB":
            a = stack.pop()
            stack.append(stack.pop() - a)
        elif name == "MUL":
            a = stack.pop()
            stack.append(stack.pop() * a)
        elif name == "DUP":
            stack.append(stack[-1])
        elif name == "POP":
            stack.pop()
        elif name == "CMP":
            a = stack.pop()
            b = stack.pop()
            stack.append(1 if a < b else 0)
        elif name == "JZ":
            if stack.pop() == 0:
                pc = arg
                continue
        elif name == "JMP":
            pc = arg
            continue
        elif name == "HLT":
            break
        pc += 1
    return stack[-1] if stack else None
