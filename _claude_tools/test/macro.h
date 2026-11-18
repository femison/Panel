#include <string.h>
#include <stdio.h>
#include <stdlib.h>
int GetWord(int a, int off);
void SetWord(int a, int off, unsigned short v);
void SetBit(int a, int off, int v);
void GetMem(void *d, int a, int off, int bytes);
void SetMem(void *s, int a, int off, int bytes);
#define AN1_proto 10
#define AN1_cmd 11
#define AN1_state 12
#define AN1_step 13
#define AN1_left 14
#define AN2_proto 15
#define AN2_cmd 16
#define AN2_state 17
#define AN2_step 18
#define AN2_left 19
