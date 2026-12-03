CFLAGS = -std=c11 -Wall -Wextra -Werror -I../include
test: test_knob_logic
	./test_knob_logic
test_knob_logic: test_knob_logic.c ../knob_logic.c ../include/knob_logic.h
	$(CC) $(CFLAGS) -o $@ test_knob_logic.c ../knob_logic.c -lm
clean:
	rm -f test_knob_logic
.PHONY: test clean
