// Test source file for course-and-lab-shared's manual set tests.
#include "types.h"

static int counter;

int
next(void)
{
  return ++counter;   // a & b < c
}

void reset(int to) {
  counter = to;
}
