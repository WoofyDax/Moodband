# make all   : train model, build CAD, render, generate PCB, run every check
CC ?= python -m ziglang cc
all: model test cad pcb
model:
	python ml/train.py
test:
	cd firmware && $(CC) -std=c99 -Wall -Wextra -O2 -o test_core tests/test_core.c core/moodband.c && ./test_core
cad:
	python cad/moodband_case.py && python cad/render.py
pcb:
	python pcb/generate.py && python pcb/verify.py
