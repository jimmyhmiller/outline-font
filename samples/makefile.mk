CC = clang

all: build

build:
	$(CC) -o app main.c
