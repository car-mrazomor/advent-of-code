/* Advent of Code 2026 Day 7: Lava Flows
 *
 * The instructions are a dependency graph: "Z is between X and Y" needs both
 * X and Y before Z can be resolved, "Y is dx,dy from X" needs X, and
 * "X is a,b" needs nothing. So resolve repeatedly until nothing new can be
 * worked out, then report SHOVEL.
 *
 * Build:  make            (or: cc -std=c11 -O2 -o aoc7 main.c)
 * Usage:  ./aoc7 example.txt
 */

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_LINES 20000
#define MAX_NAME 64

typedef struct {
    long x, y;
} Point;

typedef enum { UNKNOWN, ABSOLUTE, RELATIVE, MIDPOINT } Kind;

typedef struct {
    char name[MAX_NAME];
    Kind kind;
    Point point;      /* for ABSOLUTE: the coordinates */
    char a[MAX_NAME]; /* for RELATIVE: the reference location */
    long dx, dy;      /* for RELATIVE: the offset */
    char b[MAX_NAME], c[MAX_NAME]; /* for MIDPOINT: the two endpoints */
    int known;        /* 1 once point holds the real coordinates */
} Location;

static Location locs[MAX_LINES];
static int count;

/* Find (or create) the entry for a location name. */
static Location *get(const char *name)
{
    for (int i = 0; i < count; i++)
        if (strcmp(locs[i].name, name) == 0)
            return &locs[i];

    if (count == MAX_LINES) {
        fprintf(stderr, "too many locations\n");
        exit(1);
    }

    Location *l = &locs[count++];
    memset(l, 0, sizeof(*l));
    snprintf(l->name, sizeof(l->name), "%s", name);
    l->kind = UNKNOWN;
    return l;
}

static Location *find(const char *name)
{
    for (int i = 0; i < count; i++)
        if (strcmp(locs[i].name, name) == 0)
            return &locs[i];
    return NULL;
}

/* Read one word of capital letters into buf. Returns the new position. */
static const char *read_name(const char *p, char *buf, size_t size)
{
    size_t n = 0;
    while (isalpha((unsigned char)*p)) {
        if (n + 1 < size)
            buf[n++] = *p;
        p++;
    }
    buf[n] = '\0';
    return p;
}

/* Parse one instruction line and record what it says. */
static void parse(const char *line)
{
    char name[MAX_NAME];

    const char *p = read_name(line, name, sizeof(name));

    if (strncmp(p, " is at ", 7) == 0) {
        Location *l = get(name);
        l->kind = ABSOLUTE;
        l->point.x = strtol(p + 7, (char **)&p, 10);
        p++; /* skip ',' */
        l->point.y = strtol(p, NULL, 10);
        return;
    }

    if (strncmp(p, " is ", 4) == 0) {
        p += 4;

        if (strncmp(p, "between ", 8) == 0) {
            Location *l = get(name);
            l->kind = MIDPOINT;
            p = read_name(p + 8, l->b, sizeof(l->b));
            p += strlen(" and ");
            read_name(p, l->c, sizeof(l->c));
            return;
        }

        if (strncmp(p, "+", 1) == 0 || strncmp(p, "-", 1) == 0) {
            Location *l = get(name);
            l->kind = RELATIVE;
            l->dx = strtol(p, (char **)&p, 10);
            p++; /* skip ',' */
            l->dy = strtol(p, (char **)&p, 10);
            p += strlen(" from ");
            read_name(p, l->a, sizeof(l->a));
            return;
        }
    }

    fprintf(stderr, "unparsed line: %s\n", line);
    exit(1);
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: %s <input.txt>\n", argv[0]);
        return 1;
    }

    FILE *f = fopen(argv[1], "r");
    if (!f) {
        perror(argv[1]);
        return 1;
    }

    char line[256];
    while (fgets(line, sizeof(line), f)) {
        size_t n = strlen(line);
        while (n && (line[n - 1] == '\n' || line[n - 1] == '\r'))
            line[--n] = '\0';
        if (n)
            parse(line);
    }
    fclose(f);

    /* Resolve: keep going while any instruction becomes usable. */
    int progress = 1;
    while (progress) {
        progress = 0;
        for (int i = 0; i < count; i++) {
            Location *l = &locs[i];
            if (l->known)
                continue;

            if (l->kind == ABSOLUTE) {
                l->known = 1;
                progress = 1;
            } else if (l->kind == RELATIVE) {
                Location *ref = find(l->a);
                if (ref && ref->known) {
                    l->point.x = ref->point.x + l->dx;
                    l->point.y = ref->point.y + l->dy;
                    l->known = 1;
                    progress = 1;
                }
            } else if (l->kind == MIDPOINT) {
                Location *b = find(l->b);
                Location *c = find(l->c);
                if (b && c && b->known && c->known) {
                    /* halfway; integer division is exact here because the
                       puzzle guarantees an integer result */
                    l->point.x = (b->point.x + c->point.x) / 2;
                    l->point.y = (b->point.y + c->point.y) / 2;
                    l->known = 1;
                    progress = 1;
                }
            }
        }
    }

    Location *shovel = find("SHOVEL");
    if (!shovel || !shovel->known) {
        fprintf(stderr, "SHOVEL could not be resolved\n");
        for (int i = 0; i < count; i++)
            if (!locs[i].known)
                fprintf(stderr, "  unresolved: %s\n", locs[i].name);
        return 1;
    }

    printf("part one: SHOVEL is at %ld,%ld\n", shovel->point.x, shovel->point.y);

    /* Part two: the barrel is under the location named X. X is not part of
       the example chain, so it is created by get() and left unknown until the
       fixpoint reaches it. */
    Location *x = get("X");
    if (x->known) {
        printf("part two: X is at %ld,%ld\n", x->point.x, x->point.y);
    } else {
        /* X never becomes resolvable on its own; report what blocks it */
        fprintf(stderr, "part two: X is not in these instructions\n");
        return 1;
    }

    return 0;
}