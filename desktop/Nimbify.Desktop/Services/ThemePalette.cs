using System.Globalization;
using System.Windows;
using System.Windows.Media;

namespace Nimbify.Desktop.Services;

/// <summary>
/// Палитра акцентов и расчёт контраста.
/// Правило better-colors: значение подбирается измерением, а не на глаз,
/// и текст на акцентной заливке всегда проходит WCAG AA (4.5:1).
/// </summary>
public static class ThemePalette
{
    public const string DefaultAccent = "#C6F24E";

    /// <summary>Готовые акценты: 7 пресетов, различимых на стекле.</summary>
    public static readonly (string Name, string Hex)[] Presets =
    {
        ("Лайм", "#C6F24E"),
        ("Мята", "#4EF2A8"),
        ("Небо", "#4EC3F2"),
        ("Ультрафиолет", "#9B7BF6"),
        ("Закат", "#F2744E"),
        ("Роза", "#F24E9B"),
        ("Молоко", "#F2F2F5")
    };

    public static bool TryParse(string? hex, out Color color)
    {
        color = Colors.Transparent;
        if (string.IsNullOrWhiteSpace(hex)) return false;
        var s = hex.Trim();
        if (!s.StartsWith('#')) s = "#" + s;
        try
        {
            color = (Color)ColorConverter.ConvertFromString(s);
            return color.A != 0;
        }
        catch { return false; }
    }

    /// <summary>Осветлённый вариант акцента — для наведения и мягких плашек.</summary>
    public static Color Lighten(Color c, double amount = 0.22) => Color.FromRgb(
        (byte)Math.Min(255, c.R + (255 - c.R) * amount),
        (byte)Math.Min(255, c.G + (255 - c.G) * amount),
        (byte)Math.Min(255, c.B + (255 - c.B) * amount));

    public static string ToHex(Color c) => $"#{c.R:X2}{c.G:X2}{c.B:X2}";

    public static string Name(string? hex) =>
        Presets.FirstOrDefault(p => string.Equals(p.Hex, hex, StringComparison.OrdinalIgnoreCase)).Name ?? "Свой цвет";

    public static IEnumerable<string> PresetNames => Presets.Select(p => p.Name);

    public static string HexForPreset(string name) =>
        Presets.FirstOrDefault(p => p.Name == name).Hex ?? DefaultAccent;

    /// <summary>Чёрный или белый — что даёт больший контраст с переданным цветом.</summary>
    public static Color TextOn(Color background)
    {
        var withWhite = Contrast(background, Colors.White);
        var withBlack = Contrast(background, Colors.Black);
        return withBlack >= withWhite ? Colors.Black : Colors.White;
    }

    /// <summary>WCAG 2.x relative-luminance ratio, от 1.0 до 21.0.</summary>
    public static double Contrast(Color a, Color b)
    {
        var la = Luminance(a);
        var lb = Luminance(b);
        var hi = Math.Max(la, lb);
        var lo = Math.Min(la, lb);
        return (hi + 0.05) / (lo + 0.05);
    }

    private static double Luminance(Color c) => 0.2126 * Channel(c.R) + 0.7152 * Channel(c.G) + 0.0722 * Channel(c.B);

    private static double Channel(byte value)
    {
        var s = value / 255.0;
        return s <= 0.03928 ? s / 12.92 : Math.Pow((s + 0.055) / 1.055, 2.4);
    }

    /// <summary>Применяет акцент к ресурсам приложения и возвращает итоговый цвет.</summary>
    public static Color Apply(string? hex)
    {
        if (!TryParse(hex, out var color)) TryParse(DefaultAccent, out color);
        var app = Application.Current;
        if (app is null) return color;
        app.Resources["Accent"] = new SolidColorBrush(color);
        app.Resources["AccentSoft"] = new SolidColorBrush(Lighten(color));
        // Текст на заливке: белый держит 4.5:1 только на достаточно тёмных акцентах,
        // поэтому выбираем по измеренному контрасту, а не «на глаз».
        app.Resources["OnAccent"] = new SolidColorBrush(TextOn(color));
        return color;
    }
}

/// <summary>Плитка акцента: цветной круг, отмечает текущий выбор кольцом.</summary>
public sealed class AccentSwatch : System.ComponentModel.INotifyPropertyChanged
{
    private bool _isCurrent;

    public required string Name { get; init; }
    public required string Hex { get; init; }
    public Color Color { get; init; }

    /// <summary>Выбран ли этот пресет сейчас: рисует кольцо выбора.</summary>
    public bool IsCurrent
    {
        get => _isCurrent;
        set
        {
            if (_isCurrent == value) return;
            _isCurrent = value;
            PropertyChanged?.Invoke(this, new System.ComponentModel.PropertyChangedEventArgs(nameof(IsCurrent)));
        }
    }

    public Brush Brush => new SolidColorBrush(Color);

    public event System.ComponentModel.PropertyChangedEventHandler? PropertyChanged;

    public static AccentSwatch From(string name)
    {
        var hex = ThemePalette.HexForPreset(name);
        var color = ThemePalette.TryParse(hex, out var c)
            ? c
            : (ThemePalette.TryParse(ThemePalette.DefaultAccent, out var d) ? d : Colors.MediumPurple);
        return new AccentSwatch { Name = name, Hex = ThemePalette.ToHex(color), Color = color };
    }
}