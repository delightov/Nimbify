using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Nimbify.Desktop.Services;

/// <summary>
/// Средний цвет обложки — основа тонирования поверхности.
///
/// Зачем: когда весь фон окна окрашивается цветом играющего альбома, интерфейс
/// перестаёт быть «списком в тёмной теме» и становится продолжением обложки.
/// Это одна из трёх вещей, которые отличают плеер от таблицы с кнопками.
///
/// Цвет не настоящий средний по пикселям (он даёт грязь): берётся самый насыщенный
/// кластер и подтягивается к приятной светлоте, чтобы текст оставался читаемым.
/// </summary>
public static class PaletteExtractor
{
    public static Color? FromImage(ImageSource? image)
    {
        if (image is not BitmapSource source) return null;
        try
        {
            // Маленькая выборка: 16×16 достаточно, а 200×200 считается мгновенно.
            var small = new TransformedBitmap(source, new ScaleTransform(16.0 / source.PixelWidth, 16.0 / source.PixelHeight));
            var converted = new FormatConvertedBitmap(small, PixelFormats.Bgr32, null, 0);

            var stride = converted.PixelWidth * 4;
            var pixels = new byte[stride * converted.PixelHeight];
            converted.CopyPixels(pixels, stride, 0);

            double bestScore = -1;
            Color best = Colors.Gray;
            for (var i = 0; i < pixels.Length; i += 4)
            {
                var b = pixels[i]; var g = pixels[i + 1]; var r = pixels[i + 2];
                var max = Math.Max(r, Math.Max(g, b));
                var min = Math.Min(r, Math.Min(g, b));
                var saturation = max == 0 ? 0 : (max - min) / (double)max;
                var lightness = max / 255.0;

                // Ищем насыщенный, но не выбеленный и не чёрный цвет.
                var score = saturation * 0.85 + lightness * 0.15;
                if (score > bestScore) { bestScore = score; best = Color.FromRgb(r, g, b); }
            }

            return bestScore <= 0 ? null : Adjust(best);
        }
        catch { return null; }
    }

    /// <summary>
    /// Подтягивает цвет к целевой светлоте: тёмные обложки иначе дают чёрный фон,
    /// а светлые — нечитаемый текст.
    /// </summary>
    private static Color Adjust(Color c)
    {
        var h = ColorToHsv(c, out var s, out var v);
        s = Math.Clamp(s * 1.15, 0.10, 0.62);      // приглушаем кричащие цвета
        v = Math.Clamp(v, 0.28, 0.52);             // держим в тёмном диапазоне
        return HsvToColor(h, s, v);
    }

    private static double ColorToHsv(Color c, out double s, out double v)
    {
        double r = c.R / 255.0, g = c.G / 255.0, b = c.B / 255.0;
        var max = Math.Max(r, Math.Max(g, b));
        var min = Math.Min(r, Math.Min(g, b));
        var delta = max - min;

        double h = 0;
        if (delta > 0)
        {
            if (max == r) h = 60 * (((g - b) / delta) % 6);
            else if (max == g) h = 60 * (((b - r) / delta) + 2);
            else h = 60 * (((r - g) / delta) + 4);
        }
        if (h < 0) h += 360;

        s = max <= 0 ? 0 : delta / max;
        v = max;
        return h;
    }

    private static Color HsvToColor(double h, double s, double v)
    {
        var c = v * s;
        var x = c * (1 - Math.Abs((h / 60 % 2) - 1));
        var m = v - c;
        double r, g, b;
        if (h < 60) { r = c; g = x; b = 0; }
        else if (h < 120) { r = x; g = c; b = 0; }
        else if (h < 180) { r = 0; g = c; b = x; }
        else if (h < 240) { r = 0; g = x; b = c; }
        else if (h < 300) { r = x; g = 0; b = c; }
        else { r = c; g = 0; b = x; }

        return Color.FromRgb((byte)((r + m) * 255), (byte)((g + m) * 255), (byte)((b + m) * 255));
    }
}