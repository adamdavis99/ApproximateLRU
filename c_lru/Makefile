CC = gcc
CFLAGS = -O3 -Wall -Wextra -std=c11
LDFLAGS = -lm

SRCS = lru.c benchmark.c
OBJS = $(SRCS:.c=.o)
TARGET = benchmark

.PHONY: all clean

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

%.o: %.c lru.h
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	rm -f $(OBJS) $(TARGET)

# Run a quick test
test: $(TARGET)
	./$(TARGET) 50000 200000 5000 5
