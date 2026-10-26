#include <stdio.h>
#include <string.h>
unsigned short MEM[24][8000];
int GetWord(int a,int off){return MEM[a][off];}
void SetWord(int a,int off,unsigned short v){MEM[a][off]=v;}
void GetMem(void*d,int a,int off,int b){memcpy(d,&MEM[a][off],b);}
void SetMem(void*s,int a,int off,int b){memcpy(&MEM[a][off],s,b);}
int MacroMain();
static void pw(unsigned short *p,int w){int i;for(i=0;i<w&&p[i];i++){unsigned c=p[i];if(c<0x80)putchar(c);else if(c<0x800){putchar(0xC0|c>>6);putchar(0x80|(c&63));}else{putchar(0xE0|c>>12);putchar(0x80|((c>>6)&63));putchar(0x80|(c&63));}}putchar('\n');}
#define U(o) (&MEM[0][o])
#define R(i) MEM[7+(i)][0]
static FILE*DF; static void cmd(int c){MEM[0][0]=c;MacroMain();fwrite(MEM[0],2,3110,DF);}
static void dev(const char*t){int i;printf("=== DEV %s\n",t);for(i=0;i<4;i++){printf("  ");pw(U(1960+i*48),48);}printf("  msg: ");pw(U(2160),48);
 printf("  regs: VN=%u VC=%04X SV=%04X RS=%04X\n",R(0),R(1),R(2),R(3));}
static void an(const char*t){int r,l;printf("=== AN %s\n",t);for(r=0;r<2;r++)for(l=0;l<4;l++){printf("  r%d.%d ",r+1,l);pw(U(1220+r*120+l*30),30);}
 printf("  regs: P1=%u S1=%04X P2=%u S2=%04X RR=%u RC=%04X CR=%u CC=%04X\n",R(4),R(5),R(6),R(7),R(8),R(9),R(10),R(11));}
static void setname(int pos,const char*s){int i=0;unsigned short *d=&MEM[3][pos*16];
 const unsigned char*p=(const unsigned char*)s; while(*p){unsigned c=*p++; if(c>=0xC0){c=((c&0x1F)<<6)|(*p++&0x3F);} d[i++]=c;} d[i]=0;}
int main(){ DF=fopen("ui_dump.bin","wb");
 setname(0,"сульфат меди"); setname(1,"вода");
 cmd(1); cmd(12); dev("open");
 MEM[0][3]=1; cmd(4); cmd(13); dev("validate sel (P02)");
 printf("  dev block P02 cnt=%u type0=%u par0=%u\n",MEM[1][100],MEM[1][104],MEM[1][105]);
 R(1)=0x0732; cmd(12); dev("controller: VALIDATE err 7");
 R(1)=100; cmd(10); dev("save");
 R(2)=45; cmd(12); dev("save 45%");
 cmd(14); dev("validate all while busy");
 R(2)=100; cmd(15); dev("restore 1st press"); cmd(15); dev("restore confirmed");
 R(3)=0x167F; cmd(12); dev("restore err 22 (prog 127)");
 /* analysis */
 cmd(60); an("open");
 MEM[0][1200]=0; cmd(61); MEM[0][1204]=1; cmd(66); cmd(67); cmd(62); an("start rack1 P02 (may need 2nd press)"); cmd(62); an("start 2nd");
 R(5)=30; cmd(60); an("rack1 30%");
 R(5)=0x1010; cmd(60); an("rack1 paused err16");
 MEM[0][1200]=0; cmd(70); an("resume");
 R(9)=0x1010; R(5)=0x1010; cmd(60); an("resume failed err16");
 MEM[0][1200]=0; cmd(69); printf("ask: ");pw(U(1830),40); cmd(63); an("cancel");
 R(11)=0x007F; cmd(60); an("cancel running");
 R(11)=100; R(5)=0x0300; cmd(60); an("cancelled -> start err 3");
 R(5)=100; cmd(60); an("done");
 MEM[0][1200]=1; cmd(70); an("resume rack2 not paused");

 setname(1,"сульфат алюминия"); setname(2,"гематоксилин Майер");
 cmd(1); MEM[0][3]=3; cmd(4); cmd(5); MEM[0][15]=0; cmd(20); MEM[0][26]=2; cmd(41); cmd(42);
 cmd(27); MEM[0][25]=2; cmd(40); cmd(45); cmd(42); cmd(27); MEM[0][25]=1; cmd(40); cmd(42); cmd(31); cmd(32);
 MEM[0][3]=3; cmd(4); cmd(8); cmd(8); cmd(1); MEM[0][3]=0; cmd(4); cmd(7); cmd(9);
 cmd(60); MEM[0][1200]=1; cmd(61); MEM[0][1204]=2; cmd(66); cmd(67); cmd(62); cmd(62); cmd(69);
 R(7)=0x117F; cmd(60); R(7)=0x1B00; cmd(60); R(11)=0x1100; R(10)=2; R(7)=0x1132; cmd(60);
 for(int e=1;e<=28;e++){R(5)=(e<<8)|50; R(9)=(e<<8); R(8)=1; cmd(60); R(1)=e<<8; R(2)=e<<8; R(3)=(e<<8)|127; cmd(12);}
 fclose(DF); return 0;}
