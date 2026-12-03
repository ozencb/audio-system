CFLAGS = -std=c11 -Wall -Wextra -Werror -I../include
test: test_keys_logic
	./test_keys_logic
test_keys_logic: test_keys_logic.c ../keys_logic.c ../include/keys_logic.h
	$(CC) $(CFLAGS) -o $@ test_keys_logic.c ../keys_logic.c
clean:
	rm -f test_keys_logic
.PHONY: test clean
