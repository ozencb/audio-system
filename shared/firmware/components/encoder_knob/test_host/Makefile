CFLAGS = -std=c11 -Wall -Wextra -Werror -I../include
test: test_enc_logic
	./test_enc_logic
test_enc_logic: test_enc_logic.c ../enc_logic.c ../include/enc_logic.h
	$(CC) $(CFLAGS) -o $@ test_enc_logic.c ../enc_logic.c
clean:
	rm -f test_enc_logic
.PHONY: test clean
