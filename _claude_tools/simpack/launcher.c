/* ONI K800 HMI simulator launcher: starts FCS.exe (simulated controller) and FSGUI.exe (panel)
   from the folder of this exe; closing the panel window stops FCS.exe too. */
#include <windows.h>
#include <wchar.h>

static wchar_t D[MAX_PATH];

static void md(const wchar_t *rel)
{
    wchar_t p[MAX_PATH * 2];
    swprintf(p, MAX_PATH * 2, L"%ls%ls", D, rel);
    CreateDirectoryW(p, NULL);
}

int WINAPI wWinMain(HINSTANCE a, HINSTANCE b, PWSTR c, int d)
{
    static wchar_t fcs[8192], gui[8192], sim[MAX_PATH * 2];
    STARTUPINFOW si = { sizeof si };
    PROCESS_INFORMATION pf, pg;
    DWORD n = GetModuleFileNameW(NULL, D, MAX_PATH);
    (void)a; (void)b; (void)c; (void)d;
    while (n > 0 && D[n - 1] != L'\\') n--;
    D[n] = 0;
    md(L"data"); md(L"data\\disk"); md(L"data\\disk\\hmi"); md(L"data\\disk\\hmi\\rcp");
    md(L"data\\disk\\sd"); md(L"data\\disk\\usb1"); md(L"data\\ramdisk");
    swprintf(sim, MAX_PATH * 2, L"%lssim", D);
    swprintf(fcs, 8192,
             L"\"%lssim\\FCS.exe\" <PlcDrvDir>%lsprj\\Device</PlcDrvDir><RunMode>SimPlc</RunMode>"
             L"<RcpDir>%lsdata\\disk\\hmi\\rcp</RcpDir><MemFs>%lsdata\\ramdisk</MemFs><Debug>N</Debug>",
             D, D, D, D);
    swprintf(gui, 8192,
             L"\"%lssim\\FSGUI.exe\" <UserPrjDat>%lsprj\\fshmi.bin</UserPrjDat><PicResDir>%lsprj\\Images</PicResDir>"
             L"<TtfResDir>%lsprj\\Fonts</TtfResDir><SysFrmBuf><XPixs>800</XPixs><YPixs>480</YPixs><ColorBits>16</ColorBits></SysFrmBuf>"
             L"<HmiDir>%lsdata\\disk\\hmi</HmiDir><SdDir>%lsdata\\disk\\sd</SdDir><Usb1Dir>%lsdata\\disk\\usb1</Usb1Dir>"
             L"<MemFs>%lsdata\\ramdisk</MemFs><MacroDir>%lsprj\\Macro</MacroDir><RcpDir>%lsdata\\disk\\hmi\\rcp</RcpDir><Debug>N</Debug>"
             L"<SysFontDir>%lssim\\Fonts</SysFontDir><UICulture>ru-RU</UICulture><RunMode>SimPlc</RunMode>"
             L"<PlcDrvDir>%lsprj\\Device</PlcDrvDir><AudResDir>%lsprj\\Audio</AudResDir><SimRamSize>128</SimRamSize>"
             L"<SimExitTime>86400</SimExitTime><RcpInitDir>%lsprj\\Files\\</RcpInitDir>",
             D, D, D, D, D, D, D, D, D, D, D, D, D, D);
    if (!CreateProcessW(NULL, fcs, NULL, NULL, FALSE, 0, NULL, sim, &si, &pf)) {
        MessageBoxW(NULL, L"Не удалось запустить sim\\FCS.exe", L"ONI K800", MB_ICONERROR);
        return 1;
    }
    Sleep(1500);
    if (!CreateProcessW(NULL, gui, NULL, NULL, FALSE, 0, NULL, sim, &si, &pg)) {
        TerminateProcess(pf.hProcess, 0);
        MessageBoxW(NULL, L"Не удалось запустить sim\\FSGUI.exe", L"ONI K800", MB_ICONERROR);
        return 1;
    }
    WaitForSingleObject(pg.hProcess, INFINITE);
    TerminateProcess(pf.hProcess, 0);
    return 0;
}
