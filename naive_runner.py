"""naive_runner.py - Run the machine without a translation cache.

This runner is the "before" half of the project. It fetches one
instruction at a time and re-translates the basic block starting at
the current program counter on every single fetch, then executes the
first instruction of the freshly translated block. The translation
is repeated even though the block has not changed, which is the
redundant-expensive-operation pattern the empirical study tracks as
its most common inefficiency.
"""

from vm import translate_block


def run(prog, decode_counter, fetch_limit=10 ** 9):
    """Execute prog to completion, re-translating on every fetch.

    Returns the final value on the stack. The decode counter is
    shared with the caller so the number of decodes is exact.
    """
    stack = []
    pc = 0
    fetches = 0
    n = len(prog)
    while pc < n:
        fetches += 1
        if fetches > fetch_limit:
            raise RuntimeError("fetch limit exceeded")
        # The expensive step, done from scratch on every fetch.
        block = translate_block(prog, pc, decode_counter)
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
