"""vm.py - A small stack-based bytecode machine.

The machine plays the role of the "hardware" in this project. A
program is a flat list of (opcode, operand) pairs, and the machine
state is a program counter plus a value stack. The workload is a
countdown loop that runs a fixed amount of arithmetic on the
countdown value on every iteration, which is the kind of tight
inner loop that dominates a real workload.

The interesting part of the machine is the translation step. An
instruction is bytecode, and before it can run it has to be decoded
into a primitive operation the runner can execute. Decoding a whole
basic block is the expensive step, and both runners in this project
use the same translator. What differs is how often they call it.
"""

PUSH = 0x01   # PUSH n     push the immediate n onto the stack
ADD = 0x02    # ADD        pop a and b, push b + a
SUB = 0x03    # SUB        pop a and b, push b - a
MUL = 0x04    # MUL        pop a and b, push b * a
DUP = 0x05    # DUP        push a copy of the top of the stack
POP = 0x06    # POP        discard the top of the stack
CMP = 0x07    # CMP        pop a and b, push 1 if a < b else 0
JZ = 0x08     # JZ addr    pop, jump to addr if the value is 0
JMP = 0x09    # JMP addr   jump to addr unconditionally
HLT = 0x0A    # HLT        stop the machine

OPNAMES = {
    PUSH: "PUSH", ADD: "ADD", SUB: "SUB", MUL: "MUL",
    DUP: "DUP", POP: "POP", CMP: "CMP", JZ: "JZ",
    JMP: "JMP", HLT: "HLT",
}

BRANCH_OPS = {JZ, JMP, HLT}


def build_program(limit):
    """Build the workload program for a given countdown limit.

    The program counts down from limit to zero. On every iteration
    it decrements the countdown, tests it, and then does a fixed
    amount of arithmetic on it (a small polynomial that is
    computed and discarded). The loop body is the basic block that
    gets executed limit times, and it is the block whose repeated
    re-translation the project measures. The program ends with 0 on
    the stack, which both runners must produce.
    """
    prog = []

    # Prologue: stack = [countdown] with countdown = limit.
    prog.append((PUSH, limit))

    # Loop head. Decrement, then test.
    loop_head = len(prog)
    prog.append((PUSH, 1))           # stack = [countdown, 1]
    prog.append((SUB, 0))            # stack = [countdown - 1]
    prog.append((DUP, 0))            # stack = [countdown - 1, countdown - 1]
    prog.append((PUSH, 0))           # stack = [countdown - 1, countdown - 1, 0]
    prog.append((CMP, 0))            # pushes 1 if 0 < countdown - 1
    prog.append((JZ, 0))             # exit when countdown - 1 == 0

    # Loop body: compute 5 * (3 * (countdown - 1) + 7) and discard
    # it. The DUP keeps the countdown alive for the next round,
    # because the arithmetic consumes it.
    prog.append((DUP, 0))
    prog.append((PUSH, 3))
    prog.append((MUL, 0))
    prog.append((PUSH, 7))
    prog.append((ADD, 0))
    prog.append((PUSH, 5))
    prog.append((MUL, 0))
    prog.append((POP, 0))
    prog.append((JMP, loop_head))

    # Exit block.
    done = len(prog)
    prog.append((HLT, 0))

    # Patch the exit jump target.
    prog[6] = (JZ, done)
    return prog


def reference_run(limit):
    """Plain Python reference for the workload, no machine at all.

    Mirrors the loop body exactly so the runners can be checked
    against an independent implementation. Returns the final
    countdown value, which is 0 for every limit.
    """
    countdown = limit
    while True:
        countdown = countdown - 1
        if not (0 < countdown):
            break
        _ = 5 * (3 * countdown + 7)
    return countdown


def translate_block(prog, pc, decode_counter):
    """Translate the basic block starting at pc into primitive ops.

    A block runs from pc until the next branch or halt. Each
    instruction is decoded into a (name, operand) primitive that
    the runners execute directly. The decode counter records how
    many instructions were decoded so the cost is measurable.
    """
    block = []
    n = len(prog)
    while pc < n:
        op, arg = prog[pc]
        block.append((OPNAMES[op], arg))
        decode_counter[0] += 1
        pc += 1
        if op in BRANCH_OPS:
            break
    return block
