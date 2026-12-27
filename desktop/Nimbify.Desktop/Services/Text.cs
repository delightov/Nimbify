using System.Windows.Media;

namespace Nimbify.Desktop.Services;

internal static class Text
{
    /// <summary>Есть ли в Segoe UI глиф для кириллического символа (для защиты от "квадратиков").</summary>
    public static bool CanRenderCyrillic()
    {
        if (_canRender is bool v) return v;
        try
        {
            var glyphs = new System.Windows.Media.Typeface("Segoe UI").TryGetGlyphTypeface(out var g) ? g : null;
            if (glyphs is null) { _canRender = true; return true; }
            var probe = "Привет музыкант"; // сверим несколько букв
            int ok = 0;
            foreach (var ch in probe)
            {
                try { if (glyphs.CharacterToGlyphMap.ContainsKey(ch)) ok++; } catch { }
            }
            _canRender = ok == probe.Length;
        }
        catch { _canRender = true; }
        return _canRender.Value;
    }

    private static bool? _canRender;
}

/// <summary>
/// Иконки интерфейса из Segoe Fluent Icons / Segoe MDL2 Assets вместо эмодзи:
/// эмодзи рисуются цветными, разнокалиберными и чужеродно в нативной оболочке Windows
/// (правило better-ui: одно семейство иконок на поверхность, штрих в тон тексту).
/// </summary>
public static class Icons
{
    public const string Family = "Segoe Fluent Icons";
    public const string FallbackFamily = "Segoe MDL2 Assets";

    public static readonly string Home = Glyph(0xE80F);
    public static readonly string Library = Glyph(0xE8FD);
    public static readonly string Heart = Glyph(0xEB51);
    public static readonly string HeartOutline = Glyph(0xEB52);
    public static readonly string Rooms = Glyph(0xE716);
    public static readonly string Settings = Glyph(0xE713);
    public static readonly string Play = Glyph(0xE768);
    public static readonly string Pause = Glyph(0xE769);
    public static readonly string Previous = Glyph(0xE892);
    public static readonly string Next = Glyph(0xE893);
    public static readonly string Volume = Glyph(0xE767);
    public static readonly string VolumeLow = Glyph(0xE993);
    public static readonly string Muted = Glyph(0xE74F);
    public static readonly string Search = Glyph(0xE721);
    public static readonly string Download = Glyph(0xE896);
    public static readonly string Upload = Glyph(0xE898);
    public static readonly string Refresh = Glyph(0xE72C);
    public static readonly string Globe = Glyph(0xE774);
    public static readonly string Close = Glyph(0xE711);
    public static readonly string Stop = Glyph(0xE71A);
    public static readonly string Repeat = Glyph(0xE8EE);
    public static readonly string Music = Glyph(0xEC4F);
    public static readonly string Person = Glyph(0xE77B);

    private static string Glyph(int code) => char.ConvertFromUtf32(code);
}

/// <summary>true → Visible, false → Collapsed (для колец выбора и подсказок).</summary>
/// <summary>
/// Номер строки в гуттере — по позиции в списке, а не хранится в Track.
/// Раньше RowNumber жил в модели, и один и тот же трек в «Медиатеке» и в
/// «Истории» показывал номер из того списка, который пронумеровали последним.
/// </summary>
/// <summary>
/// CSS-градиент обложки → кисть WPF.
///
/// Часть треков приходит без картинки: сервер генерирует для них цветную
/// заглушку в виде строки CSS («linear-gradient(135deg, #a9de35, #cfc8ab)»).
/// Веб рисовал её, а каталог клиента — нет: там был просто серый круг с
/// буквами. Теперь цветная заглушка выглядит как обложка и не читается
/// как «сломанная картинка».
/// </summary>
public sealed class GradientConverter : System.Windows.Data.IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture)
    {
        if (value is not string css || string.IsNullOrWhiteSpace(css)) return null;

        // Достаём все HEX-цвета из строки — направление не критично, важен сам набор.
        var colors = System.Text.RegularExpressions.Regex
            .Matches(css, "#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})")
            .Select(m => m.Value)
            .Select(hex =>
            {
                try { return (Color)ColorConverter.ConvertFromString(hex); }
                catch { return Colors.Transparent; }
            })
            .Where(c => c != Colors.Transparent)
            .ToList();

        if (colors.Count == 0) return null;

        var brush = new System.Windows.Media.LinearGradientBrush
        {
            StartPoint = new System.Windows.Point(0, 0),
            EndPoint = new System.Windows.Point(1, 1)
        };
        for (var i = 0; i < colors.Count; i++)
            brush.GradientStops.Add(new System.Windows.Media.GradientStop(
                colors[i], colors.Count == 1 ? 0 : i / (double)(colors.Count - 1)));
        return brush;
    }

    public object ConvertBack(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        throw new NotSupportedException();
}

public sealed class RowNumberConverter : System.Windows.Data.IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture)
    {
        var index = value is int i ? i : -1;
        return index < 0 ? "" : (index + 1).ToString("00");
    }

    public object ConvertBack(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        throw new NotSupportedException();
}

public sealed class EnergyConverter : System.Windows.Data.IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture)
    {
        var seconds = value is double d ? d : 0;
        if (seconds <= 0) return "";
        // Пять ступеней по минутам: моноширинная шкала вместо отдельного столбца времени
        var step = Math.Clamp((int)Math.Ceiling(seconds / 60.0), 1, 5);
        return new string('━', step) + new string('─', 5 - step);
    }

    public object ConvertBack(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        throw new NotSupportedException();
}

public sealed class BoolToVisibleConverter : System.Windows.Data.IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        value is true ? System.Windows.Visibility.Visible : System.Windows.Visibility.Collapsed;

    public object ConvertBack(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        value is System.Windows.Visibility.Visible;
}

/// <summary>
/// Признак активного сектора навигации. Отдельное присоединённое свойство вместо
/// перегрузки Tag: Tag хранит код раздела и не должен меняться при переключении.
/// </summary>
public static class NavState
{
    public static readonly System.Windows.DependencyProperty IsActiveProperty =
        System.Windows.DependencyProperty.RegisterAttached(
            "IsActive", typeof(bool), typeof(NavState),
            new System.Windows.PropertyMetadata(false));

    public static bool GetIsActive(System.Windows.DependencyObject o) =>
        (bool)o.GetValue(IsActiveProperty);

    public static void SetIsActive(System.Windows.DependencyObject o, bool value) =>
        o.SetValue(IsActiveProperty, value);
}

/// <summary>Код раздела (home…account) → номер сектора в навигации.</summary>
public sealed class NavIndexConverter : System.Windows.Data.IValueConverter
{
    private static readonly string[] Order = { "home", "library", "favorites", "playlists", "rooms", "account" };

    public object Convert(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture)
    {
        var idx = Array.IndexOf(Order, value as string);
        return idx < 0 ? "—" : (idx + 1).ToString("00");
    }

    public object ConvertBack(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        throw new NotSupportedException();
}

/// <summary>Код раздела → глиф иконки.</summary>
public sealed class NavIconConverter : System.Windows.Data.IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        (value as string) switch
        {
            "NavHome" or "home" => Icons.Home,
            "NavLibrary" or "library" => Icons.Library,
            "NavFavorites" or "favorites" => Icons.HeartOutline,
            "NavPlaylists" or "playlists" => Icons.Music,
            "NavRooms" or "rooms" => Icons.Rooms,
            "NavAccount" or "account" => Icons.Settings,
            _ => Icons.Music
        };

    public object ConvertBack(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        throw new NotSupportedException();
}

/// <summary>HasItems → Visibility: пустой список показывает подсказку вместо пустоты.</summary>
public sealed class EmptyToVisibleConverter : System.Windows.Data.IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        value is bool hasItems && hasItems
            ? System.Windows.Visibility.Collapsed
            : System.Windows.Visibility.Visible;

    public object ConvertBack(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        throw new NotSupportedException();
}

/// <summary>Первый символ (или пара) имени артиста/альбома для заглушки обложки.</summary>
public sealed class InitialsConverter : System.Windows.Data.IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture)
    {
        var s = value as string;
        if (string.IsNullOrWhiteSpace(s)) return "♪";
        var trimmed = s.Trim();
        var words = trimmed.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        if (words.Length >= 2)
            return (words[0][0].ToString() + words[1][0].ToString()).ToUpperInvariant();
        return trimmed[0].ToString().ToUpperInvariant();
    }

    public object ConvertBack(object value, Type targetType, object parameter, System.Globalization.CultureInfo culture) =>
        throw new NotSupportedException();
}