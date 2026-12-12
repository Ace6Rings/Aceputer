from ttboard.demoboard import DemoBoard
from ttboard.mode import RPMode
#OPCODES

OUT, ADD, SUB, ADDI, STORE, LOAD, SHL, SHR, LDI, XOR, MOV, COMP, AND, JZ, JNZ, HALT_OP = range(16)

HALT = HALT_OP << 12
HALT_WORD = HALT
CS_HIGH =0x10

#defines the bits of each thingy
def rr (op, rd= 0, rs1= 0,rs2= 0, c = 0):
    return (
        ((op & 0xf) << 12) |
        ((rd & 0x7) << 9)  |
        ((rs1 & 0x7) << 6) |
        ((rs2 & 0x7) << 3) |
        (c & 0x1)
    )

#immediates
def imm(op, rd, val):
    return (
        ((op & 0xF) << 12)  |
        ((rd & 0x7) << 9)   |
        ((val & 0xFF) << 1)
    )

#branching
def branch (op, rd, target):
    return (
        ((op & 0xF) << 12)   |
        ((rd & 0x7) << 9)    |
        ((target & 0x7F) <<2)
    )


tt = DemoBoard.get()
tt.mode = RPMode.ASIC_RP_CONTROL
tt.clock_project_stop()


def run_all(prog, max_cycles=4000):
    # Reset the project with CS deasserted.
    tt.ui_in = CS_HIGH #cs active when low
    tt.uio_in = 0
    tt.reset_project(True)
    for _ in range(5):
        tt.clock_project_once()
    tt.reset_project(False)

   #sends the instruction 4 bits at a time since it is QSPI
    for w in prog:
        for s in (12, 8, 4, 0):
            tt.ui_in = (w >> s) & 0xF
            tt.clock_project_once()

        # Return CS high and clock a few cycles between words.
        tt.ui_in = CS_HIGH
        for _ in range(5):
            tt.clock_project_once()

    outs = []
    # loops until bit 5 of uo_out is 1 to get outputs, and stops when bit 4 (halt) is 1.
    for _ in range(max_cycles):
        tt.clock_project_once()
        uo = int(tt.uo_out)
        if (uo >> 5) & 1:
            tt.ui_in = 0
            val = 0

            # Read 4-bit output
            while (int(tt.uo_out) >> 5) & 1:
                val = ((val << 4) | (int(tt.uo_out) & 0xF)) & 0xFFFF
                tt.clock_project_once()

            # Deselect and waits
            tt.ui_in = CS_HIGH
            for _ in range(15):
                tt.clock_project_once()

            outs.append(hex(val))
            uo = int(tt.uo_out)

        if (uo >> 4) & 1:
            return outs, 1

    halt = (int(tt.uo_out) >> 4) & 1
    return outs, halt


def run(prog, max_cycles=4000):
    outs, halt = run_all(prog, max_cycles=max_cycles)
    first = outs[0] if outs else None
    return first, halt