CFLAGS = -std=c11 -Wall -Wextra -Werror -I../include
test: test_led_logic
	./test_led_logic
test_led_logic: test_led_logic.c ../led_logic.c ../include/led_logic.h
	$(CC) $(CFLAGS) -o $@ test_led_logic.c ../led_logic.c -lm
clean:
	rm -f test_led_logic
.PHONY: test clean
