#include <stdio.h>
#include <stdlib.h>

#define MAX_ITEMS 64

typedef struct {
    int count;
    char *items[MAX_ITEMS];
} Stack;

struct point {
    float x, y;
};

static int stack_push(Stack *s, char *item);
void stack_free(Stack *s);

static int stack_push(Stack *s, char *item) {
    if (s->count == MAX_ITEMS) {
        return -1;
    }
    s->items[s->count++] = item;
    return 0;
}

void stack_free(Stack *s)
{
    int i;
    for (i = 0; i < s->count; i++)
        free(s->items[i]);
    s->count = 0;
}

int main(int argc, char **argv) {
    Stack stack = {0};
    struct point origin = {0, 0};
    while (argc-- > 1) {
        stack_push(&stack, argv[argc]);
    }
    printf("%d\n", stack.count);
    return 0;
}
