#include <assert.h>
#include <string.h>
unsigned short MEM[48][8000];
int GetWord(int a,int off){return MEM[a][off];}
void SetWord(int a,int off,unsigned short v){MEM[a][off]=v;}
void SetBit(int a,int off,int v){MEM[a][off]=(unsigned short)v;}
void GetMem(void*d,int a,int off,int b){memcpy(d,&MEM[a][off],b);}
void SetMem(void*s,int a,int off,int b){memcpy(&MEM[a][off],s,b);}
int MacroMain(void);
static void cmd(int c){MEM[0][0]=c; MacroMain();}
int main(void)
{
    unsigned short *ui=MEM[0], *slot=MEM[2]+300, saved[100];
    cmd(1); cmd(148);
    assert(ui[2]==3 && ui[5500]=='A');
    cmd(149);
    assert(ui[4945]==74 && ui[400]==3 && slot[1]==0);
    assert(ui[405]==3 && ui[407]==5 && ui[408]==1 && ui[412]==2 && ui[413]==520);
    cmd(33);
    assert(slot[1]==0);
    cmd(148); assert(ui[5500]=='B');
    ui[4945]=0; cmd(149);
    assert(ui[4945]==0 && slot[1]==0 && ui[340]!=0);
    cmd(148); cmd(149); cmd(34);
    assert(slot[0]==3 && slot[1]==1 && slot[84]=='A' && slot[15]==10);
    memcpy(saved,slot,sizeof(saved));
    cmd(33); cmd(148); cmd(148);
    ui[2]=0; ui[4945]=0; cmd(149); assert(ui[4945]==0);
    ui[2]=3; cmd(149); assert(ui[4945]==0);
    cmd(149); assert(ui[4945]==74);
    cmd(33); assert(memcmp(saved,slot,sizeof(saved))==0);
    return 0;
}
