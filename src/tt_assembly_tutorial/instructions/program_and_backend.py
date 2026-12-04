from framework.pe.tensix.tensix import TensixCoProcessor
from framework.device.clock import Clock
from framework.memory.memory import MemoryStall
from framework.util.conversion import conv_to_float
from dataclasses import dataclass, field
from tt_assembly_tutorial.instructions.blackhole_instructions import Instruction


@dataclass
class Program:
    instructions: list[Instruction] = field(default_factory=list)

    def append(self, instruction: Instruction):
        self.instructions.append(instruction)

    def assemble(self) -> list[int]:
        return [instruction.assemble() for instruction in self.instructions]

    def to_bytes(self) -> bytes:
        return b"".join(word.to_bytes(4, "little") for word in self.assemble())

class WolfpineBackend:
    def __init__(self):
        self.coprocessor = TensixCoProcessor(
            blackhole=True,
            cfg_state_size=56,
            thd_state_size=68,
        )

        self.clock = Clock(self.coprocessor.getClocks())

    def tick(self, cycles: int = 1):
        self.clock.run(cycles)

    def run(self, program: Program, thread_id: int = 1, max_cycles: int = 100_000):
        frontend = self.coprocessor.getThread(thread_id)
        start_cycle = self.clock.clock_tick_num

        def advance():
            if self.clock.clock_tick_num - start_cycle >= max_cycles:
                raise TimeoutError("Tensix execution stalled")
            self.tick()

        for word in program.assemble():
            while frontend.write(0, word.to_bytes(4, "little")) is MemoryStall:
                advance()

        # Drain the instruction pipeline.
        while self.coprocessor.CoprocessorDoneCheck(thread_id):
            advance()

    def read_lreg(self, register: int, as_float: bool = True) -> list[int | float]:
        lreg = (self.coprocessor.getBackend().vector_unit.lregs[register])
        return [conv_to_float(lreg[lane]) if as_float else lreg[lane] for lane in range(32)]
