#include <stdio.h>
#include <string.h>
unsigned short MEM[40][8000];
int GetWord(int a,int off){return MEM[a][off];}
void SetWord(int a,int off,unsigned short v){MEM[a][off]=v;}
void SetBit(int a,int off,int v){MEM[a][off]=(unsigned short)v;}
void GetMem(void*d,int a,int off,int b){memcpy(d,&MEM[a][off],b);}
void SetMem(void*s,int a,int off,int b){memcpy(&MEM[a][off],s,b);}
int MacroMain();
static void pw(unsigned short *p,int w){int i;for(i=0;i<w&&p[i];i++){unsigned c=p[i];if(c<0x80)putchar(c);else if(c<0x800){putchar(0xC0|c>>6);putchar(0x80|(c&63));}else{putchar(0xE0|c>>12);putchar(0x80|((c>>6)&63));putchar(0x80|(c&63));}}putchar('\n');}
#define U(o) (&MEM[0][o])
static void cmd(int c){MEM[0][0]=c;MacroMain();}
static void st(const char*t){int i;printf("--- STEP %s\n  hdr: ",t);pw(U(900),40);for(i=0;i<7;i++){printf("  cell%d: ",i+1);pw(U(990+i*30),30);}}
static void ids(){int i;printf("  4x40300..: ");for(i=0;i<7;i++)printf("%d ",MEM[20][i]);printf("\n");}
static void setname(int pos,const char*s){int i=0;unsigned short *d=&MEM[3][pos*16];
 const unsigned char*p=(const unsigned char*)s; while(*p){unsigned c=*p++; if(c>=0xD0||c>=0xC0){c=((c&0x1F)<<6)|(*p++&0x3F);} d[i++]=c;} d[i]=0;}
int main(){
 cmd(1); ids(); cmd(5); MEM[0][15]=0; cmd(20); st("no names");
 MEM[20][3]=99; setname(0,"сульфат меди"); setname(1,"сульфат алюминия"); setname(4,"сульфат меди");
 cmd(1); ids(); cmd(5); MEM[0][15]=0; cmd(20); st("names on 1,2,5");
 return 0;}
