![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# INTRODUCTION

### WHAT IS THIS PROJECT?
Aceputer is a simple 8 bit CPU using 16 bit wide instructions. I made this project to further my understanding of how CPUs work and also because I find computers fascinating.

This is my first project written in verilog and also my first cpu. I also have limited coding experience, so there's that too.

This project was initially built in one big module, you can see that in the commits history before the merge on 11/27. Now, it is split into three different modules. One top module with all the actual logic, a QSPI module (didn't exist before the merge in the main branch), and a SRAM controller module. More details later.

This is sponsored by Hackclub ASIC (a program that helps teens to manufacture their own chips through TinyTapeout) and made for Stuy CEC (Computer Engineering Club)

Note: to avoid rambling, the things I will be discussing will be more conceptual rather than saying more specific things about how the code works. I think I did a pretty good job at commenting the code, so just look at that. This also means that the explanations of the cpu, including the tests and explanation of the waveform is simplified for clarity's sake.

<img width="7112" height="3254" alt="gds_render" src="https://github.com/user-attachments/assets/0e126025-125c-4f87-87eb-575285621acd" />

# SPECS

This CPU uses a SRAM macro, the [repository](https://github.com/RTimothyEdwards/gf180mcu_ocd_ip_sram/tree/d41c7447d34d0c298158094378c8268560941724) is/will also be linked in the resources tab.
It has 256 cells, and each cell is a byte long.

This CPU features a QSPI module, a custom SRAM controller that is made specifically to the CPU's architecture, and some speed optimizations such as prefetching instructions.

## OPCODES
|Instruction|OPCODE |RD     |RS1  |RS2  |DATA/ADDRESS/ETC.      |
|-----------|-------|-------|-----|-----|-----------------------|
|OUT        |[15:12]|NONE   |[8:6]|[5:3]|NONE                   |
|ADD        |[15:12]|[11:9] |[8:6]|[5:3]|[0] (carry select)     |
|SUB        |[15:12]|[11:9] |[8:6]|[5:3]|NONE                   |
|ADDI       |[15:12]|[11:9] |NONE |NONE |[8:1] (8-bit immediate)|
|STORE      |[15:12]|[11:9] |NONE |NONE |[8:1] (8-bit SRAM addr)|
|LOAD       |[15:12]|[11:9] |NONE |NONE |[8:1] (8-bit SRAM addr)|
|SHL        |[15:12]|[11:9] |NONE |NONE |NONE                   |
|SHR        |[15:12]|[11:9] |NONE |NONE |NONE                   |
|LDI        |[15:12]|[11:9] |NONE |NONE |[8:1] (8-bit immediate)|
|XOR        |[15:12]|[11:9] |[8:6]|[5:3]|NONE                   |
|MOV        |[15:12]|[11:9] |[8:6]|NONE |NONE                   |
|COMP       |[15:12]|[11:9] |[8:6]|[5:3]|NONE                   |
|AND        |[15:12]|[11:9] |[8:6]|[5:3]|NONE                   |
|JZ         |[15:12]|[11:9] |NONE |NONE |[8:2] (7-bit PC)       |
|JNZ        |[15:12]|[11:9] |NONE |NONE |[8:2] (7-bit PC)       |
|HALT       |[15:12]|NONE   |NONE |NONE |NONE                   |

The instructions are pretty straight forward. Each opcode takes the 4 most significant bits, then RD (destination register), and rs1/rs2 (source registers) take 3 bits each. Some opcodes don't have source registers, and instead uses [8:1] as part of the computation. For ADDI, it was supposed to have a RD and one RS, but i didn't have enough space, so RD and RS is the same.

ADD also have a carry option, which is enabled by the least significant bit of the instruction.

This CPU does not have a full sign, carry, zero, etc flags because I didn't have enough time to implement it. 

Lastly, there is one specialish features in this CPU, prefetching. To optimize the speed of the CPU, I put in two instruction registers, both 16 bits wide. Instruction_reg[0] is the instruction that the CPU actually executes, and instruction_reg[1] is the next instruction. Instruction_reg[1] updates while the cpu is executing the current instruction so that when it completes, the next instruction is already ready to be moved into instruction_reg[0] to be executed. There are some limitations, such as it still being pretty slow and that it cannot prefetch while the current instruction does anything with the RAM (since the instructions and the general memory pool comes from the same place)

# Modules
## Top Module
The top module is "project.v" under the source folder.

Since this CPU started off as just one big module, I didn't have an actual top module that connects everything cleanly like how I was supposed to. But since there isn't much going on, I think its fine.

### Finite State machine
It is built around one finite state machine with 7 states: PROGRAM, EXECUTE, HALT, MEM_WAIT, OUTPUT, PROGRAM_WRITE, and PROGRAM_READ.

PROGRAM: state where the CPU is currently being programmed. In this version, PROGRAM is just a state where it configures a bunch of stuff before it hands it to PROGRAM_WRITE (I'm not going to be super specific since you could just look at the code, hopefully you can read it). The last instruction MUST be a HALT instruction, meaning that it stops the CPU. I used to have it display the output register, but that job is done by OP_OUT now.

EXECUTE: Does the computation. Importantly, whether the CPU actually does anything is determined by the "instruction_complete" register so that the cpu doesn't execute the same instruction twice while it is still fetching the next instruction.

HALT: it just does nothing

MEM_WAIT: It is when the cpu waits for the sram controller to finish getting the relevant data and send it to the top module.

OUTPUT: outputs whatever the cpu wants. Though it does not support outputing more than 16 bits of data in one instruction.

PROGRAM_WRITE: writing the program to the SRAM. Basically the top module takes the 16 bit instruction from the QSPI module, tells the sram controller that it has the 16 bit instruction ready for writing. Once the sram controller is ready for the request, it writes and the top module takes the next 16 bit instruction. Once a halt instruction is detected, it enters program read.

PROGRAM_READ: Reads the first instruction, after that, the prefetcher logic does the rest.

## QSPI 
QSPI is pretty straight forward. It receives four bits at a time during programming. The four bits are put into a register that shifts by four for every new nibble. Once it is full, the word_valid flag is raised and the cpu can then take that data. The cpu gives back an ack signal, which tells it to start loading the next instruction.

## SRAM Controller
The SRAM Controller have its own finite state machine.

READ_WAIT: Wait for the sram to return the requested byte

READ_CAPTURE: Takes the outputted byte

WRITE: Writes stuff

IDLE: does nothing

RESP_WAIT: Once the sram have the data, it waits for the cpu to take that value before returning to IDLE.

The states might seem to be simple (or at least its description is). But that is because the real things are done by the req_type, or request type.
The CPU always send a 2 bit wide signal that tells the SRAM Controller what kind of request it is.

READ_BYTE

WRITE_BYTE

READ_WORD

WRITE_WORD

It is important to note that state transitions are done completely sequentially. The IDLE state does all of the state transitioning logic and also enables SRAM read/write. This is to make the code cleaner (albeit slower, prolly). I tried to optimize this, and I think it worked pretty well.

# TESTS

## QSPI 

### QSPI MOSI
(ignore the miso lol)
<img width="1920" height="1009" alt="qspi_waves_real" src="https://github.com/user-attachments/assets/79678626-e517-45b1-9dba-f17b8b917747" />

This is pretty straight forward. 

Look at the MOSI signal (3rd one from the top). We can see that there are 4 signals before the "word_valid" and "ack" signal pulls high. That is because 4 signals make a full 16 bit instruction (cuz 4 * 4 is 16). ACK is pulled high with word_valid because ACK is determined combinationally in the top module. You can look at the code for more details.

Take notice of the RX_counter. It also updates four times (as expected), and pulls word_valid high (as expected) aswell.

Notice how the req_rdy pulls low for a few cycles before it goes up again. That is the sram writing to memory, which is also expected behavior.


### QSPI MISO

MISO will have two waveforms to look at. The first one is just a regular output.

<img width="1920" height="1009" alt="qspi_waves_real_out" src="https://github.com/user-attachments/assets/4cb80c1f-5659-444b-98eb-319a32d98bc1" />

Note: there is a rx counter getting triggered because it always triggers when !cs, !word_valid, and !req_out are all true. It is harmless for this application since the cpu would've been out of the program state (mosi only matters during programming). Note also exists in the code.

Like MOSI, this is also pretty straight forward. req_out is pulled high when the cpu is in the output state, and receives a 16 bit word to output (not in the waveform for clarity's sake). Then, the tx counter increments, and miso start working. Pretty simple!

<img width="1920" height="1009" alt="qspi_out_consecutive" src="https://github.com/user-attachments/assets/be24955f-c415-44c3-b316-13176d3bfd24" />

State 100 means output, while state 001 means execute.

This test isn't so much more different than the last one. This time, the cpu have two consecutive output instructions. Notice that MISO sends two signals each time after every output state, and qspi_dat_sent is pulled high at the end. 
The PC doesn't increment by one because it is jumping.

## RAM

### Read

<img width="1920" height="1009" alt="ram_read" src="https://github.com/user-attachments/assets/856e0eb0-18ae-48e9-a523-f9d31bac850d" />

The image might look overwhelming, but it isn't so bad.
Lets start at the very beginning (left of the red line). The state is 100, which is IDLE. Remember that the IDLE state handles most of the state transitions, requests data for the first byte, and switches the state to the relevant one. Here, we are looking at reading ram. 

Notice that the states follow a common pattern: It starts at IDLE, then READ_WAIT, then READ_CAPTTURE, then RESP_WAIT, then it goes back to IDLE.
Note: currently, for reading, resp_wait actually doesn't do much because it auto acknowledges in the top module. It is just there ig. 

Notice how sram_out combines the two signals of sram_dout, and on the same edge, out_rdy is pulled high. This is done again and again!

### Write
<img width="1920" height="1009" alt="ram_write" src="https://github.com/user-attachments/assets/d17b96e1-53fd-4a23-b893-2851e3b6a645" />

Now that you have some idea how read works, write should also come naturally. req_valid and req_valid are both high on the red line, which initiates a write. On the next edge, sram_addr, sram_din (data in), and sram_wdata_reg are all updated. Notice how the two signals of sram_din is the same as req_wdata_reg? Thats because the data are latched into that register, which is then split apart and updated in two clock cycles. when it is done, it transitions to resp_wait, then idle. The cycle repeats beautifully (imo).

# FPGA Tests

Note: The test file in under FPGATest (its not under test because I don't want to break anything accidentally)

To see if my cpu works on a FPGA, we will use some simple test cases (one for each opcode)

<img width="586" height="102" alt="test1" src="https://github.com/user-attachments/assets/1094abf8-f0db-4c7c-80ae-54ce54c4b8c2" />

This test just concatenates two registers. Looks like it works.

<img width="582" height="105" alt="test2" src="https://github.com/user-attachments/assets/dec8144e-40b3-42f3-a8ac-cfd1ebfd216c" />

This one is 10 + 25. As you can see, it works.

<img width="596" height="83" alt="Screenshot 2026-11-28 221342" src="https://github.com/user-attachments/assets/2cd18db1-a858-4835-a914-f7785aaeb1e5" />

40 - 12. It works.

<img width="590" height="72" alt="test4" src="https://github.com/user-attachments/assets/b0f965de-e948-45b9-9a8a-77b3e34e7b51" />

20 + 6. Works aswell.

<img width="579" height="55" alt="test5" src="https://github.com/user-attachments/assets/3cd11122-f59f-4d22-bb1b-7c812a3d89db" />

It stores a value, it appears to work.

<img width="584" height="72" alt="test6" src="https://github.com/user-attachments/assets/6b3bc263-110d-42e5-951d-25628491efd9" />

Loads a value, works too.

<img width="589" height="66" alt="test7" src="https://github.com/user-attachments/assets/54f52f6d-a28a-48cd-b37a-b6fcf6ef787f" />

Shift left. 5 is 00000101. When shifted left, the value doubles, which is 10 or 00001010.

<img width="584" height="76" alt="test8" src="https://github.com/user-attachments/assets/04ac79e9-755e-4878-aff2-fc1d0abd0d65" />

Same here, but divide by two since its shift right.

<img width="594" height="69" alt="test9" src="https://github.com/user-attachments/assets/fc078bed-5217-405b-b06a-bbd86ba92320" />

Load immediate. Not much to say here lol.

<img width="591" height="73" alt="test10" src="https://github.com/user-attachments/assets/8dec1a46-f24d-4f04-8313-69430698519b" />

XOR. It is a bitwise XOR. The values of each bit must always be different to the one it is compared to. In this case, we have 0xF0 and 0x3C, which ends up to be

11110000

00111100

11001100 which is 0xCC

Looks like it works!

<img width="580" height="77" alt="test11" src="https://github.com/user-attachments/assets/08629349-0fd9-4d5b-9e4d-694183be533d" />

Move. Nothing much to say here.

<img width="585" height="66" alt="test12" src="https://github.com/user-attachments/assets/49557a9b-4636-4c84-ae8f-b7149321724f" />

Comparison. Not much to say here, all it does is to see if two registers are equal.

<img width="585" height="71" alt="test 13" src="https://github.com/user-attachments/assets/a98b1b3c-3f9d-4af8-83af-85c9038b0737" />

And. The values must be the 1.

11110000

00111100

00110000 which is 0x30, which works!

<img width="590" height="71" alt="test14" src="https://github.com/user-attachments/assets/427c22f4-b72f-4459-8ac4-50e52f228e15" />

Jump zero. This skips the LDI 1, 0x99. So this works.

<img width="582" height="89" alt="test15" src="https://github.com/user-attachments/assets/a39572b7-b18f-4ac2-9a71-8b308c6cb654" />

Jump not zero. This loops 3 + 2 + 1, so it works.

<img width="461" height="70" alt="test16" src="https://github.com/user-attachments/assets/2bf7a748-2e1f-4f59-8861-d56930c9cd69" />

Halt.

Seems like everything is good.

We can do one final test with the Fibonacci sequence. Here is a simple little test.

<img width="589" height="277" alt="fibo" src="https://github.com/user-attachments/assets/35d3acc6-2475-4d6c-bd81-68ab74900568" />

Looks like it works. If you don't know what this means, search up what the Fibonacci sequence is.



# Conclusion

For the next cpu, I will make it have a 16 bit datapath with a 32 bit wide instruction set, and have two sram instances both 8 bits wide (or 1 sram instance 16 bits wide). I will use the same qspi module and maybe even the same sram controller module since they both are good. The main changes will be how I structure my code and make the top module logic cleaner and better. I will also probably add uart, and properly support overflow, negatives, etc.











