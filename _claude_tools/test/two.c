int MacroMain_loc(); int MacroMain_dev();
static int isdev(int c){return c==10||c==11||(c>=12&&c<=15)||c==60||c==62||c==63||c==67||c==70||c==80||c==82||c==84||c==90||c==91||c==93||(c>=100&&c<=109&&c!=108)||(c>=110&&c<=114)||(c>=115&&c<=118)||c==71||c==135||c==136||c==139||c==140||c==145||c==141||c==142;}
extern unsigned short MEM[48][8000];
int MacroMain(){ int c=MEM[0][0]; return isdev(c)?MacroMain_dev():MacroMain_loc(); }
