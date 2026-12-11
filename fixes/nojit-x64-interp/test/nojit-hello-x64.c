/* Madeira no-JIT step B3 test program (Fix Book: nojit-x64-interp). GPL-3.0-or-later. Credits: camhawk.
 * A tiny x64 Windows GUI program for the FEX interpreter: a window, a click counter and a timer.
 * No C runtime (kernel32/user32/gdi32 only), so the first x64 code it runs is its own.
 * Build: x86_64-w64-mingw32-clang -O1 -nostdlib -mwindows -e start nojit-hello-x64.c -lkernel32 -luser32 -lgdi32 */
#include <windows.h>

static int Clicks, Ticks;

static LRESULT CALLBACK WndProc(HWND Wnd, UINT Msg, WPARAM W, LPARAM L) {
  switch (Msg) {
  case WM_LBUTTONDOWN:
    Clicks++;
    InvalidateRect(Wnd, NULL, TRUE);
    return 0;
  case WM_TIMER:
    Ticks++;
    InvalidateRect(Wnd, NULL, TRUE);
    return 0;
  case WM_PAINT: {
    PAINTSTRUCT Ps;
    HDC Dc = BeginPaint(Wnd, &Ps);
    WCHAR Line[128];
    int N = wsprintfW(Line, L"x64 without JIT: clicks %d, timer ticks %d", Clicks, Ticks);
    TextOutW(Dc, 20, 20, Line, N);
    N = wsprintfW(Line, L"Tap anywhere in this window to count a click.");
    TextOutW(Dc, 20, 50, Line, N);
    EndPaint(Wnd, &Ps);
    return 0;
  }
  case WM_DESTROY:
    PostQuitMessage(0);
    return 0;
  }
  return DefWindowProcW(Wnd, Msg, W, L);
}

void start(void) {
  HINSTANCE Inst = GetModuleHandleW(NULL);
  WNDCLASSW Wc = {0};
  Wc.lpfnWndProc = WndProc;
  Wc.hInstance = Inst;
  Wc.hCursor = LoadCursorW(NULL, (LPCWSTR)IDC_ARROW);
  Wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
  Wc.lpszClassName = L"MadeiraNoJitHello";
  RegisterClassW(&Wc);
  HWND Wnd = CreateWindowW(L"MadeiraNoJitHello", L"Madeira no-JIT x64 test", WS_OVERLAPPEDWINDOW | WS_VISIBLE,
                           40, 40, 520, 160, NULL, NULL, Inst, NULL);
  SetTimer(Wnd, 1, 500, NULL);
  MSG M;
  while (GetMessageW(&M, NULL, 0, 0) > 0) {
    TranslateMessage(&M);
    DispatchMessageW(&M);
  }
  ExitProcess((UINT)M.wParam);
}
