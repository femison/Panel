#include <stdio.h>
#include <assert.h>
#include <string.h>
unsigned short MEM[48][8000];
int GetWord(int a,int off){return MEM[a][off];}
void SetWord(int a,int off,unsigned short v){MEM[a][off]=v;}
void SetBit(int a,int off,int v){MEM[a][off]=(unsigned short)v;}
void GetMem(void*d,int a,int off,int b){memcpy(d,&MEM[a][off],b);}
void SetMem(void*s,int a,int off,int b){memcpy(&MEM[a][off],s,b);}
int MacroMain();
static void pw(unsigned short *p,int w){int i;for(i=0;i<w&&p[i];i++){unsigned c=p[i];if(c<0x80)putchar(c);else if(c<0x800){putchar(0xC0|c>>6);putchar(0x80|(c&63));}else{putchar(0xE0|c>>12);putchar(0x80|((c>>6)&63));putchar(0x80|(c&63));}}putchar('\n');}
#define U(o) (&MEM[0][o])
#define R(i) MEM[7+(i)][0]
/* command register values, "Modbus Command Protocol" (modbus_command_logic.pdf): STATE 15..14, PROGRESS 12..6, ERROR 5..0 */
#define EXEC(p)    (0x4000|((p)<<6))
#define OK(p)      (0x8000|((p)<<6))
#define ERR(e,p)   (0xC000|((p)<<6)|(e))
#define PAUSE(e,p) (0x4000|((p)<<6)|(e))   /* assumption: executing + reason */
static void cmd(int c){MEM[0][0]=c;MacroMain();}
static void dev(const char*t){int i;printf("=== DEV %s\n",t);for(i=0;i<4;i++){printf("  ");pw(U(1960+i*48),48);}printf("  msg: ");pw(U(2160),48);
 printf("  regs: VN=%u VC=%04X SV=%04X RS=%04X\n",R(0),R(1),R(2),R(3));}
static void an(const char*t){int r,l;printf("=== AN %s\n",t);for(r=0;r<2;r++)for(l=0;l<4;l++){printf("  r%d.%d ",r+1,l);pw(U(1220+r*120+l*30),30);}for(r=0;r<2;r++){printf("  r%d.pct [",r+1);for(l=0;l<4;l++)putchar(MEM[0][4910+r*4+l]);printf("]\n");}
 printf("  regs: P1=%u S1=%04X P2=%u S2=%04X RR=%u RC=%04X CR=%u CC=%04X\n",R(4),R(5),R(6),R(7),R(8),R(9),R(10),R(11));}
static void rg(const char*t){int i;printf("=== RG %s\n",t);for(i=0;i<7;i++){printf("  [%u] ",MEM[0][2260+i]);pw(U(2270+i*56),28);printf("      ");pw(U(2270+i*56+28),28);}
 printf("  msg: ");pw(U(2670),40);}
static void ag(const char*t){int i;printf("=== AG %s\n",t);for(i=0;i<4;i++){printf("  ");pw(U(3120+i*40),40);}printf("  msg: ");pw(U(3280),40);}
static void ps(const char*t){int i;printf("=== PS %s\n  vals:",t);for(i=0;i<23;i++)printf(" %u",MEM[0][2800+i]);printf("\n  msg: ");pw(U(2840),40);}
static void lg(const char*t){int i;printf("=== LG %s  head=%u count=%u\n",t,MEM[26][1],MEM[26][2]);for(i=0;i<8;i++){printf("  ");pw(U(3330+i*40),40);}printf("  msg: ");pw(U(3650),40);}
static void ob(const char*t){printf("=== OB %s\n  name: ",t);pw(U(2970),20);printf("  edit X=%u Y=%u ID=%u  dev X=%u Y=%u ID=%u step=%u\n  msg: ",MEM[0][2961],MEM[0][2962],MEM[0][2963],MEM[0][2964],MEM[0][2965],MEM[0][2966],MEM[0][2968]);pw(U(2990),40);}
static void rk(const char*t){int i;printf("=== RK %s\n",t);for(i=0;i<10;i++){printf("  ");pw(U(3800+i*60),60);}printf("  msg: ");pw(U(4400),60);
 printf("  regs: 41091=%u 41092=%04X 41101=%u 41102=%u 41103=%04X 41111=%u 41112=%04X\n",MEM[30][0],MEM[30][1],MEM[30][10],MEM[30][11],MEM[30][12],MEM[30][20],MEM[30][21]);}
static void sj(const char*t){int i;printf("=== SJ %s  head=%u count=%u\n",t,MEM[33][1],MEM[33][2]);for(i=0;i<8;i++){printf("  ");pw(U(4470+i*48),48);}printf("  msg: ");pw(U(4860),48);}
static void setname(int pos,const char*s){int i=0;unsigned short *d=&MEM[3][pos*16];
 const unsigned char*p=(const unsigned char*)s; while(*p){unsigned c=*p++; if(c>=0xC0){c=((c&0x1F)<<6)|(*p++&0x3F);} d[i++]=c;} d[i]=0;}
int main(){
 MEM[24][0]=2026; MEM[24][1]=10; MEM[24][2]=28; MEM[24][3]=9; MEM[24][4]=5;
 setname(0,"сульфат меди"); setname(1,"вода");
 cmd(1); cmd(12); dev("open");
 MEM[0][3]=1; cmd(4); cmd(13); dev("validate sel (P02)");
 printf("  dev block P02 cnt=%u type0=%u par0=%u\n",MEM[1][100],MEM[1][104],MEM[1][105]);
 R(1)=ERR(7,127); cmd(12); dev("controller: VALIDATE err 7");
 R(1)=OK(127); cmd(10); dev("save");
 R(2)=EXEC(45); cmd(12); dev("save 45%");
 cmd(14); dev("validate all while busy");
 R(2)=OK(100); cmd(15); dev("restore 1st press"); cmd(15); dev("restore confirmed");
 R(3)=ERR(22,127); cmd(12); dev("restore err 22 (prog 127)");
 /* analysis */
 MEM[21][0]=1; MEM[21][4]=2; MEM[21][16]=1;
 cmd(60); an("open"); printf("  status bar: reagents=%u baths=%u (expect 2, 3)\n",MEM[0][2233],MEM[0][2234]);
 MEM[0][1200]=0; cmd(61); MEM[0][1204]=1; cmd(66); cmd(67); cmd(62); an("start rack1 P02 (may need 2nd press)"); cmd(62); an("start 2nd");
 R(5)=EXEC(30); cmd(60); an("rack1 30%");
 R(5)=PAUSE(16,30); cmd(60); an("rack1 paused err16");
 MEM[0][1200]=0; cmd(70); an("resume");
 R(9)=ERR(16,127); R(5)=PAUSE(16,30); cmd(60); an("resume failed err16");
 MEM[0][1200]=0; cmd(69); printf("ask: ");pw(U(1830),40); cmd(63); an("cancel");
 R(11)=EXEC(127); cmd(60); an("cancel running");
 R(11)=OK(127); R(5)=ERR(3,40); cmd(60); an("cancelled -> start err 3");
 R(5)=OK(100); cmd(60); an("done");
 MEM[0][1200]=1; cmd(70); an("resume rack2 not paused");
 /* reagent page: panel names on 1, 2; controller has 1, 0, 5 */
 memset(MEM[20],0,14); MEM[20][0]=1; MEM[20][2]=5;
 cmd(80); rg("open: pos2 and pos3 differ");
 cmd(83); printf("  ask: "); pw(U(2710),40); printf("       "); pw(U(2750),40);
 MEM[0][1200]=0; cmd(62); an("start with reagents not set (2nd press needed)");
 cmd(82); rg("set"); printf("  4x40300..: %u %u %u\n",MEM[20][0],MEM[20][1],MEM[20][2]);
 cmd(83); printf("  ask: "); pw(U(2710),40);
 setname(3,"эозин"); cmd(81); rg("back from window 4 after naming pos 4");
 cmd(84); rg("yes in popup"); printf("  4x40303=%u\n",MEM[20][3]);
 { int i; for(i=0;i<7;i++) setname(i,"реагент"); }
 memset(MEM[20],0,14); R(5)=OK(100); cmd(60); MEM[0][1200]=0; cmd(62); an("all named, controller IDs 0 -> 'ID не в приборе'");
 MEM[0][1200]=0; cmd(62); an("2nd press -> sent");
 /* service pages: 4x40000 + offset in bank 22 */
 { int i; for(i=0;i<200;i++) MEM[22][i]=1000+i; }
 MEM[0][2832]=1; cmd(90); ps("params open");
 cmd(92); printf("  ask: "); pw(U(2880),40); printf("       "); pw(U(2920),40);
 MEM[0][2800+4]=77; MEM[0][2800+13]=555; cmd(92); printf("  ask: "); pw(U(2880),40); printf("       "); pw(U(2920),40);
 cmd(91); ps("save"); printf("  4x40014=%u 4x40094=%u 4x40013=%u\n",MEM[22][14],MEM[22][94],MEM[22][13]);
 /* object window: bath 6 = object 5 (4x40050/51, ID 4x40205), rack 2 = object 18 (4x40032/33) */
 MEM[22][50]=1200; MEM[22][51]=340; MEM[22][205]=3; MEM[23][0]=1000; MEM[23][1]=500; MEM[23][2]=80;
 MEM[0][2960]=5; cmd(100); ob("bath 6 open");
 MEM[0][2968]=25; cmd(103); ob("X+ step 2.5 mm"); printf("  mv: %u %u %u cmd=%04X\n",MEM[19][0],MEM[19][1],MEM[19][2],MEM[19][3]);
 cmd(102); printf("  X-: mv %u\n",MEM[19][0]); MEM[23][1]=10; cmd(105); printf("  Y- below 0: mv Y %u\n",MEM[19][1]); MEM[23][2]=100; cmd(141); printf("  Z+: mv %u %u %u\n",MEM[19][0],MEM[19][1],MEM[19][2]); MEM[23][2]=10; cmd(142); printf("  Z- below 0: mv Z %u\n",MEM[19][2]);
 cmd(107); ob("teach"); printf("  4x40050=%u 4x40051=%u ID=%u\n",MEM[22][50],MEM[22][51],MEM[22][205]);
 MEM[0][2961+2]=7; cmd(108); printf("  ask: "); pw(U(3030),40); cmd(109); printf("  yes: ID 4x40205=%u\n",MEM[22][205]);
 MEM[0][2960]=18; cmd(100); ob("rack 2 open"); MEM[0][2961]=4321; cmd(101); printf("  save: 4x40032=%u 4x40033=%u 4x40217=%u\n",MEM[22][32],MEM[22][33],MEM[22][217]);
 cmd(106); printf("  goto: mv %u %u %u\n",MEM[19][0],MEM[19][1],MEM[19][2]);
 /* algorithms page: command registers R(0..3), move 4x41001.. = bank 19 (+3 = command) */
 R(1)=OK(127); R(2)=EXEC(60); R(3)=0; MEM[19][3]=ERR(18,127); cmd(110); ag("open");
 MEM[0][3110]=7; cmd(111); ag("validate P07 while save runs -> busy");
 R(2)=OK(100); cmd(111); ag("validate P07"); printf("  41021=%u 41022=%04X\n",R(0),R(1));
 R(1)=OK(127); R(5)=0; R(7)=0; cmd(113); ag("restore 1st press"); cmd(113); ag("restore 2nd press"); printf("  41040=%04X\n",R(3));
 MEM[0][3111]=1200; MEM[0][3112]=300; MEM[0][3113]=50; cmd(114); ag("move"); printf("  mv %u %u %u cmd=%04X\n",MEM[19][0],MEM[19][1],MEM[19][2],MEM[19][3]);
 MEM[19][3]=EXEC(40); cmd(114); ag("move while moving -> busy");
 MEM[0][2832]=0; cmd(90); ps("settings open"); MEM[0][2800+9]=650; cmd(93); printf("  yes: 4x40090=%u 4x40100=%u\n",MEM[22][90],MEM[22][100]);
 /* rack state registers 3x30300.. (bank 27) / 3x30316.. (bank 28) */
 MEM[0][1201]=2; MEM[27][0]=1; MEM[27][1]=2; MEM[27][2]=3; MEM[27][3]=5; MEM[27][4]=105; MEM[27][5]=135; R(5)=EXEC(30); cmd(60); an("state regs: running step 3 soak 2:15 in bath 5");
 MEM[27][0]=3; MEM[27][6]=16; cmd(60); an("state regs: paused, reason 16");
 MEM[0][1200]=0; R(9)=0; cmd(70); an("resume while paused (state regs)");
 MEM[27][0]=7; MEM[27][7]=12; R(5)=ERR(9,40); cmd(60); an("state regs: error 9, reagent 12");
 MEM[27][0]=5; R(5)=OK(100); cmd(60); an("state regs: complete");
 /* start with another version of P02 in the controller: written before the start */
 MEM[1][100]=99; MEM[27][0]=0; MEM[28][0]=1; MEM[28][1]=2; R(5)=OK(100); MEM[0][1200]=0; cmd(62); an("rack2 runs P02, rack1 start P02 differing -> refused");
 printf("  dev block P02 cnt=%u (expect 99, not written)\n",MEM[1][100]);
 MEM[28][0]=0; MEM[0][1200]=0; cmd(62); an("rack1 start P02 differing -> written + started"); cmd(62);
 printf("  dev block P02 cnt=%u (expect panel count)  START1=%04X\n",MEM[1][100],R(5));
 cmd(120); lg("journal after the auto write");

 MEM[28][0]=6; cmd(60); an("rack 2 cancelled");
 MEM[29][0]=5; MEM[29][1]=3; MEM[29][2]=4; cmd(12); dev("validation error P05 step 3 field TIME");
 MEM[29][0]=7; MEM[29][1]=0; MEM[29][2]=1; cmd(12); dev("validation error P07 step count");
 MEM[29][0]=0; cmd(12); dev("no validation error");
 /* racks page: rack state, validation error, load / unload commands (4x41091.. = bank 30) */
 MEM[27][0]=3; MEM[27][1]=5; MEM[27][2]=3; MEM[27][3]=5; MEM[27][4]=105; MEM[27][5]=135; MEM[27][6]=14; MEM[27][7]=12; MEM[27][8]=106; MEM[27][9]=PAUSE(14,40);
 MEM[28][0]=0; MEM[28][4]=2; MEM[29][0]=5; MEM[29][1]=3; MEM[29][2]=4; cmd(115); rk("open: rack 1 paused, rack 2 idle, validation error");
 MEM[0][3750]=1; cmd(116); rk("load from place 1");
 MEM[30][1]=EXEC(127); cmd(116); rk("load again while executing");
 MEM[0][3751]=1234; MEM[0][3752]=567; cmd(117); rk("unload at X 123.4 Y 56.7");
 MEM[0][3753]=15; cmd(118); rk("unload into bath 15 (out of range)");
 MEM[0][3753]=14; MEM[30][1]=OK(127); cmd(118); rk("unload into bath 14");
 MEM[29][0]=0; MEM[27][0]=0; cmd(115); rk("refresh");
 /* login / logout entries (SRW434 = bank 31, 2 single-byte chars a word) and the journal on the USB stick */
 MEM[31][0]=0x7669; MEM[31][1]=0x6E61; MEM[31][2]=0; MEM[0][4945]=0; cmd(124); printf("  login ok: switch=%u (expect 1)\n",MEM[0][4945]); MEM[0][4945]=0; cmd(125); printf("  logout: SRW434=%04X (expect 0)\n",MEM[31][0]); cmd(124); printf("  wrong password: switch=%u (expect 0)\n",MEM[0][4945]); /* slow login: the name appears after the button; the page timer (pr_main, LW3000 = 0) opens the menu */ MEM[31][0]=0; MEM[0][4945]=0; MEM[0][4946]=1; cmd(124); printf("  slow login, press: switch=%u (expect 0)\n",MEM[0][4945]); cmd(0); printf("  tick 1, no name yet: switch=%u req=%u (expect 0, 2)\n",MEM[0][4945],MEM[0][4946]); MEM[31][0]=0x7669; cmd(0); printf("  tick 2, logged in: switch=%u req=%u (expect 1, 0)\n",MEM[0][4945],MEM[0][4946]); MEM[0][4945]=0; MEM[31][0]=0; MEM[0][4946]=1; { int k; for (k = 0; k < 10; k++) cmd(0); } printf("  wrong password, 10 ticks: switch=%u req=%u (expect 0, 0)\n",MEM[0][4945],MEM[0][4946]);
 cmd(120); lg("journal open");
 cmd(128); sj("service journal open");
 cmd(131); sj("filter: alarms"); cmd(131); sj("filter: changes"); cmd(131);
 cmd(132); sj("service journal to USB");
 cmd(133); cmd(133); sj("service journal cleared");
 cmd(126); lg("to USB");
 { FILE *f=fopen("usb_test/ONI_journal_20261028_0905.csv","rb"); int c,l=0; printf("  csv:"); if(!f) printf(" (no file)"); else { while((c=fgetc(f))!=EOF && l<6){ putchar(c); if(c=='\n') l++; } fclose(f);} printf("\n"); }
 cmd(127); lg("to USB + clear, 1st press"); cmd(127); lg("to USB + clear, 2nd press");
 cmd(122); lg("older page");
 { int k; for(k=0;k<130;k++){ MEM[24][4]=k%60; R(5)=k%2?OK(100):ERR(5,40); cmd(60);} }
 cmd(120); lg("after 130 rack results (ring of 100)");
 cmd(123); lg("clear 1st press"); cmd(123); lg("clear 2nd press");
 /* bath lists: only named positions; item <-> ID on open / back */ memset(MEM[3], 0, 7*16*2); MEM[3][0] = 0x0410; MEM[3][2*16] = 0x0412; MEM[3][2*16+1] = 0x043E; MEM[21][0] = 3; MEM[21][1] = 2; cmd(135); printf("=== BT open: count=%u map=%u,%u,%u  bath1 item=%u (expect 2: ID 3)  bath2 item=%u (expect 0: ID 2 not named)\n", MEM[0][4984], MEM[0][4985], MEM[0][4986], MEM[0][4987], MEM[0][4950], MEM[0][4951]); MEM[0][4950] = 1; cmd(136); printf("  back: bath1 ID=%u (expect 1)  bath2 ID=%u (expect 2, untouched)\n", MEM[21][0], MEM[21][1]);
 { int k;
 #define UR(t) do { printf("=== UR %s\n", t); for (k = 0; k < 4; k++) { printf("  "); pw(U(5000 + k*30), 30); } printf("  msg: "); pw(U(5300), 40); } while (0)
 memset(MEM[35], 0, 600); MEM[0][4947] = 0; MEM[38][0] = 0; cmd(0); UR("seeded");
 memset(MEM[36], 0, 32); MEM[36][0] = 'o' | ('p' << 8); MEM[36][1] = 'e' | ('r' << 8); MEM[37][0] = 0x0001;
 MEM[38][0] = 0; MEM[0][4947] = 1; cmd(0); printf("  pending after 1 tick: %04X (expect 0101)\n", MEM[0][4947]);
 MEM[38][0] = 3; cmd(0); UR("add oper (operator), system says 3");
 MEM[37][0] = 0x8001; MEM[38][0] = 3; MEM[0][4947] = 3; MEM[39][0] = 0; cmd(0); printf("  role step 1 (deleted): pending %04X SRW70 %u SRB32 %u (expect 0004 0 1)\n", MEM[0][4947], MEM[38][0], MEM[39][0]); { int t; for (t = 0; t < 7; t++) cmd(0); } UR("role of oper -> Admin (no code from the system, 7 ticks)");
 MEM[38][0] = 12; MEM[0][4947] = 1; cmd(0); UR("add again: system says 12 (conflict)");
 MEM[38][0] = 3; MEM[0][4947] = 2; cmd(0); UR("delete oper");
 }
 { int r; cmd(1); printf("=== columns: protocol list\n");
   for (r = 0; r < 4; r++) { printf("  ["); pw(U(100+r*40),4); printf("  |"); pw(U(104+r*40),18); printf("  |"); pw(U(122+r*40),6); printf("  |"); pw(U(128+r*40),12); }
   MEM[0][3] = 1; cmd(4); printf("=== columns: editor of P02\n");
   for (r = 0; r < 3; r++) { printf("  ["); pw(U(500+r*40),4); printf("  |"); pw(U(504+r*40),10); printf("  |"); pw(U(514+r*40),26); } }
 MEM[24][2] = 29; MEM[31][0] = 'x'; MEM[31][1] = 0; cmd(124); cmd(124);   /* two entries of 29.10 */
 MEM[0][3321] = 29; MEM[0][3322] = 10; cmd(138); lg("filter 29.10"); cmd(126); printf("  usb of the selection: "); pw(U(3650), 40);
 MEM[0][3321] = 28; MEM[0][3322] = 0; cmd(138); lg("filter 28.**");
 MEM[0][3321] = 1; MEM[0][3322] = 1; cmd(138); lg("filter 01.01 (nothing)");
 cmd(120); lg("all again");
 memset(MEM[31], 0, 32); MEM[31][0] = 'A' | ('d' << 8); MEM[31][1] = 'm' | ('i' << 8); MEM[31][2] = 'n'; MEM[0][4945] = 0; cmd(144); printf("=== service mode, Admin: window %u (expect 8)\n", MEM[0][4945]);
 memset(MEM[31], 0, 32); MEM[31][0] = 'u' | ('s' << 8); MEM[31][1] = 'e' | ('r' << 8); MEM[31][2] = '2'; MEM[0][4945] = 0; cmd(144); printf("  user2 (operator): window %u, msg: ", MEM[0][4945]); pw(U(5400), 40);
 cmd(123); printf("  journal clear by user2: "); pw(U(3650), 40); cmd(146); printf("  manipulator by user2: window %u, msg: ", MEM[0][4945]); pw(U(5450), 40); cmd(145); printf("  fill: "); pw(U(5350), 40); { extern int MacroMain_dev(void); MEM[27][0] = 1; MEM[0][3700] = 0; MEM[0][0] = 0; MacroMain_dev(); printf("=== analysis tick (pr_dev, no code): rack 1 state %u (expect 1), LW3000 %u\n", MEM[0][3700], MEM[0][0]); MEM[27][0] = 0; }
 cmd(139); printf("=== drain: "); pw(U(5350), 40); cmd(140); printf("=== wash: "); pw(U(5350), 40); cmd(135); printf("  after reopening: ["); pw(U(5350), 40);
 { int k; printf("=== bath reagent list (RW1300)\n"); for (k = 0; k < 8; k++) { printf("  %d: ", k); pw(&MEM[34][k*16], 16); } }
 /* Per-step tolerance travels with the step, including through Modbus. */
 memset(MEM, 0, sizeof MEM);
 MEM[20][4]=65535; cmd(135);
 MEM[0][4993]=15; MEM[0][4964]=1; cmd(145);
 assert(MEM[41][20]==14 && MEM[41][21]==65535 && MEM[41][22]==65535);
 cmd(140); assert(MEM[41][1]==0);
 MEM[41][22]=OK(127); MEM[20][4]=0; cmd(145); assert(MEM[41][22]==OK(127));
 cmd(140); assert(MEM[41][0]==14 && MEM[41][1]==65535);
 MEM[41][1]=OK(127); MEM[0][4993]=16; cmd(139); assert(MEM[41][11]==0);
 MEM[0][4993]=1; MEM[41][10]=8; cmd(139); assert(MEM[41][10]==0 && MEM[41][11]==65535);
 memset(MEM, 0, sizeof MEM);
 cmd(1); cmd(5); cmd(20);
 MEM[0][20]=2; MEM[0][23]=673; MEM[0][22]=65535; MEM[0][28]=65535;
 cmd(42); cmd(27);
 assert(MEM[0][28]==0);
 MEM[0][28]=17; cmd(42); cmd(29);
 assert(MEM[0][407]==17 && MEM[0][411]==65535);
 cmd(28); cmd(34);
 assert(MEM[0][405]==673 && MEM[0][406]==65535 && MEM[0][407]==65535);
 {
   int slot=MEM[0][10];
   MEM[0][2]=slot;
   MEM[27][0]=3; cmd(13);
   assert(MEM[1][slot*100]==0);
   MEM[27][0]=0; cmd(13);
   assert(MEM[1][slot*100+5]==673 && MEM[1][slot*100+7]==65535);
   assert(R(0)==slot+1 && R(1)==65535);
 }
 return 0;}
