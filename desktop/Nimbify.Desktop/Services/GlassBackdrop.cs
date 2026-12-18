using System;
using System.Runtime.InteropServices;

namespace Nimbify.Desktop.Services;

/// <summary>
/// Настоящее стекло Windows 11 («liquid glass»), а не полупрозрачная плашка.
///
/// Ключевой момент: <c>AllowsTransparency="True"</c> переводит WPF в режим слоёного окна
/// (UpdateLayeredWindow) и ПОЛНОСТЬЮ отключает композитор DWM — акрил в этом режиме
/// не работает, остаётся только «просвечивающий» фон. Поэтому окно непрозрачное,
/// а стекло даёт система:
///
/// 1. <c>DWMWA_SYSTEMBACKDROP_TYPE</c> = TransientWindow — акрил DWM: выборка цвета
///    рабочего стола + гауссово размытие + шум. Это и есть стекло.
/// 2. <c>DWMWA_WINDOW_CORNER_PREFERENCE</c> = Round — система сама скругляет окно.
/// 3. <c>DwmExtendFrameIntoClientArea(-1)</c> — растягивает рамку на клиентскую область,
///    чтобы стекло было видно за содержимым WPF.
/// </summary>
public static class GlassBackdrop
{
    [DllImport("dwmapi.dll")]
    private static extern int DwmSetWindowAttribute(IntPtr hwnd, int attribute, ref int value, int size);

    [DllImport("dwmapi.dll")]
    private static extern int DwmExtendFrameIntoClientArea(IntPtr hwnd, ref Margins margins);

    [DllImport("user32.dll", SetLastError = true)]
    private static extern int SetWindowCompositionAttribute(IntPtr hwnd, ref WindowCompositionAttributeData data);

    [StructLayout(LayoutKind.Sequential)]
    private struct Margins { public int Left, Top, Right, Bottom; }

    [StructLayout(LayoutKind.Sequential)]
    private struct AccentPolicy { public int AccentState, AccentFlags, GradientColor, AnimationId; }

    [StructLayout(LayoutKind.Sequential)]
    private struct WindowCompositionAttributeData { public int Attribute; public IntPtr Data; public int SizeOfData; }

    private const int DWMWA_USE_IMMERSIVE_DARK_MODE = 20;
    private const int DWMWA_WINDOW_CORNER_PREFERENCE = 33;
    private const int DWMWA_SYSTEMBACKDROP_TYPE = 38;
    private const int DWMSBT_TRANSIENTWINDOW = 3;   // акрил
    private const int DWMWCP_ROUND = 2;
    private const int WCA_ACCENT_POLICY = 19;
    private const int ACCENT_ENABLE_ACRYLICBLURBEHIND = 4;

    /// <summary>Включает стекло. Возвращает уровень, который реально применился.</summary>
    public static GlassLevel Enable(IntPtr hwnd)
    {
        if (hwnd == IntPtr.Zero) return GlassLevel.None;

        // Тёмная тема заголовка — иначе система рисует светлую полосу.
        var dark = 1;
        DwmSetWindowAttribute(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, ref dark, sizeof(int));

        // Скругление углов делает система: у прозрачного окна WPF этого не выйдет красиво.
        var corner = DWMWCP_ROUND;
        DwmSetWindowAttribute(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, ref corner, sizeof(int));

        // Рамка растянута на всю клиентскую область — стекло видно за содержимым.
        var margins = new Margins { Left = -1, Top = -1, Right = -1, Bottom = -1 };
        DwmExtendFrameIntoClientArea(hwnd, ref margins);

        // Уровень 1: системный акрил.
        var backdrop = DWMSBT_TRANSIENTWINDOW;
        if (DwmSetWindowAttribute(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, ref backdrop, sizeof(int)) == 0)
            return GlassLevel.Acrylic;

        // Уровень 2: старый акрил через композиционные атрибуты (Windows 10).
        if (TryAccent(hwnd, ACCENT_ENABLE_ACRYLICBLURBEHIND, TintAbgr(0x30, 0x10, 0x10, 0x14)))
            return GlassLevel.Blur;

        return GlassLevel.None;
    }

    private static bool TryAccent(IntPtr hwnd, int state, int gradient)
    {
        var policy = new AccentPolicy { AccentState = state, AccentFlags = 2, GradientColor = gradient };
        var size = Marshal.SizeOf<AccentPolicy>();
        var buffer = Marshal.AllocHGlobal(size);
        try
        {
            Marshal.StructureToPtr(policy, buffer, false);
            var data = new WindowCompositionAttributeData
            {
                Attribute = WCA_ACCENT_POLICY, SizeOfData = size, Data = buffer
            };
            return SetWindowCompositionAttribute(hwnd, ref data) != 0;
        }
        catch { return false; }
        finally { Marshal.FreeHGlobal(buffer); }
    }

    private static int TintAbgr(int a, int r, int g, int b) => (a << 24) | (b << 16) | (g << 8) | r;
}

public enum GlassLevel { None = 0, Blur = 1, Acrylic = 2 }