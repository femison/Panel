/* count macro I/O calls per command */
#include <stdio.h>
#include <string.h>
unsigned short MEM[48][8000]; int NC=0;
int GetWord(int a,int off){NC++;return MEM[a][off];}
void SetWord(int a,int off,unsigned short v){NC++;MEM[a][off]=v;}
void SetBit(int a,int off,int v){MEM[a][off]=(unsigned short)v;}
void GetMem(void*d,int a,int off,int b){NC++;memcpy(d,&MEM[a][off],b);}
void SetMem(void*s,int a,int off,int b){NC++;memcpy(&MEM[a][off],s,b);}
int MacroMain();
static void cmd(int c,const char*t){NC=0;MEM[0][0]=c;MacroMain();printf("%-22s calls=%d\n",t,NC);}
int main(){cmd(1,"list open");cmd(4,"list sel");cmd(5,"create");cmd(20,"open step");cmd(42,"step ok");cmd(32,"save exit");
 cmd(6,"edit");cmd(60,"analysis open");cmd(61,"chooser");cmd(66,"chooser row");cmd(12,"device page");return 0;}
