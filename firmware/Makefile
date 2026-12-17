# Host tests. Use any C compiler:  make CC=gcc   (or: python -m ziglang cc)
CC ?= cc
test: tests/test_core.c core/moodband.c core/moodband.h
	$(CC) -std=c99 -Wall -Wextra -O2 -o test_core tests/test_core.c core/moodband.c -lm
	./test_core
