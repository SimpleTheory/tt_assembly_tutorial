# # <editor-fold desc="First Gen">
# # from framework.arch.blackhole import BLACKHOLE_PROFILE
# # from framework.pe.tensix.tensix import TensixCoProcessor
# #
# # chip = TensixCoProcessor(
# #     cfg_state_size=BLACKHOLE_PROFILE.tensix_cfg_state_size,
# #     thd_state_size=BLACKHOLE_PROFILE.tensix_thd_state_size,
# #     blackhole=True,
# # )
# #
# # backend = chip.getBackend()
# #
# # print(backend.vector_unit)
# import sys
# from pathlib import Path
# from framework.arch.blackhole import BLACKHOLE_PROFILE
# from framework.pe.tensix.tensix import TensixCoProcessor
# from framework.pe.tensix.util import TensixInstructionDecoder
# from framework.util.conversion import conv_to_float
# from tt_assembly_tutorial import project_root
# from dataclasses import dataclass
# from abc import ABC
#
#
# # Initialize the Blackhole coprocessor
# chip = TensixCoProcessor(
#     cfg_state_size=BLACKHOLE_PROFILE.tensix_cfg_state_size,
#     thd_state_size=BLACKHOLE_PROFILE.tensix_thd_state_size,
#     blackhole=True,
# )
#
# backend = chip.getBackend()
# sfpu = backend.vector_unit
#
# TensixInstructionDecoder.init()
# instructions = TensixInstructionDecoder.tensix_instructions
#
#
# # Define positional operand ordering
# operand_order = {
#     "SFPLOADI": ["lreg_ind", "instr_mod0", "imm16"],
#     "SFPADDI":  ["imm16_math", "lreg_dest", "instr_mod1"],
#     "SFPMULI":  ["imm16_math", "lreg_dest", "instr_mod1"],
#     "SFPNOP":   [],
# }
#
#
# def assemble(line):
#     # Parse the mnemonic and operands
#     parts = line.replace(",", " ").split()
#     mnemonic = parts[0].upper()
#     operands = [int(x, 0) for x in parts[1:]]
#
#     spec = instructions[mnemonic]
#     names = operand_order[mnemonic]
#
#     if len(operands) != len(names):
#         raise ValueError(f"Invalid operands: {line}")
#
#     values = dict(zip(names, operands))
#
#     # Encode the opcode in the highest 8 bits
#     word = spec["op_binary"] << 24
#
#     # Encode the operand fields
#     fields = spec.get("arguments") or []
#
#     for i, field in enumerate(fields):
#         start = field["start_bit"]
#         end = (
#             fields[i + 1]["start_bit"]
#             if i + 1 < len(fields)
#             else 24
#         )
#
#         value = values[field["name"]]
#
#         if not 0 <= value < (1 << (end - start)):
#             raise ValueError(f"Operand out of range: {line}")
#
#         word |= value << start
#
#     return word
#
#
# def read_register(index):
#     return [
#         conv_to_float(sfpu.lregs[index][lane])
#         for lane in range(32)
#     ]
#
#
# def run(filename):
#     cycle = 0
#
#     for line in Path(filename).read_text().splitlines():
#         # Ignore comments and empty lines
#         line = line.split(";")[0].strip()
#
#         if not line:
#             continue
#
#         # Assemble the instruction
#         word = assemble(line)
#
#         # Issue the machine instruction
#         if not backend.issueInstruction(word, 1):
#             raise RuntimeError("Instruction rejected")
#
#         # Advance the simulator
#         sfpu.clock_tick(cycle)
#         cycle += 1
#
#         print(f"{line:30} | 0x{word:08X}")
#         print(f"LReg[0]: {read_register(0)[:4]} ...")
#
#     print("\nFinal result:")
#     print(read_register(0))
#
#
# if __name__ == "__main__":
#     # run(sys.argv[1])
#     run(project_root() / 'assembly/generated.asm')
# # </editor-fold>

import tt_assembly_tutorial.instructions.blackhole_instructions as inst
from tt_assembly_tutorial.instructions.program_and_backend import WolfpineBackend, Program
from tt_assembly_tutorial.instructions.num_types import bf16


program = Program([
    # LReg[0] = 2.0
    inst.SFPLOADI(
        imm16=bf16(2.0),
        instr_mod0=0,
        lreg_ind=0,
    ),

    # LReg[1] = 3.0
    inst.SFPLOADI(
        imm16=bf16(3.0),
        instr_mod0=0,
        lreg_ind=1,
    ),

    # LReg[2] = LReg[0] + LReg[1]
    inst.SFPMAD(
        instr_mod1=0,
        lreg_dest=2,
        lreg_src_a=0,
        lreg_src_b=1,
        lreg_src_c=3
    ),
])

if __name__ == '__main__':
    emulator = WolfpineBackend()
    emulator.run(program)

    print(emulator.read_lreg(2))
