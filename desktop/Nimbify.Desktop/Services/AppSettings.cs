using System.IO;
using System.Text.Json;
using System.Text.Json.Serialization;
using Nimbify.Desktop.Models;

namespace Nimbify.Desktop.Services;

public sealed class AppSettings
{
    public string ServerUrl { get; set; } = "http://127.0.0.1:5000";
    public double Volume { get; set; } = 0.8;
    public string LastRoomId { get; set; } = "";
    /// <summary>Последний открытый раздел — чтобы вернуться туда же при следующем запуске.</summary>
    public string LastView { get; set; } = "home";
    /// <summary>Акцентный цвет интерфейса в формате #RRGGBB.</summary>
    public string AccentColor { get; set; } = ThemePalette.DefaultAccent;
    public double WindowWidth { get; set; } = 1220;
    public double WindowHeight { get; set; } = 760;
    public double WindowLeft { get; set; } = double.NaN;
    public double WindowTop { get; set; } = double.NaN;
    public bool WindowMaximized { get; set; }
    [JsonIgnore] public string FilePath { get; private set; } = "";

    private static JsonSerializerOptions Json => new() { WriteIndented = true };

    public static AppSettings Load()
    {
        var dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Nimbify");
        var path = Path.Combine(dir, "settings.json");
        var s = new AppSettings { FilePath = path };
        try
        {
            if (File.Exists(path))
            {
                var loaded = JsonSerializer.Deserialize<AppSettings>(File.ReadAllText(path), Json);
                if (loaded is not null)
                {
                    s.ServerUrl = string.IsNullOrWhiteSpace(loaded.ServerUrl) ? s.ServerUrl : loaded.ServerUrl;
                    s.Volume = loaded.Volume <= 0 || loaded.Volume > 1 ? 0.8 : loaded.Volume;
                    s.LastRoomId = loaded.LastRoomId ?? "";
                    s.LastView = string.IsNullOrWhiteSpace(loaded.LastView) ? "home" : loaded.LastView;
                    s.AccentColor = ThemePalette.TryParse(loaded.AccentColor, out _) ? loaded.AccentColor : ThemePalette.DefaultAccent;
                    s.WindowWidth = loaded.WindowWidth < 900 ? 1220 : loaded.WindowWidth;
                    s.WindowHeight = loaded.WindowHeight < 560 ? 760 : loaded.WindowHeight;
                    s.WindowLeft = loaded.WindowLeft;
                    s.WindowTop = loaded.WindowTop;
                    s.WindowMaximized = loaded.WindowMaximized;
                }
            }
        }
        catch { }
        return s;
    }

    public void Save()
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(FilePath)!);
            File.WriteAllText(FilePath, JsonSerializer.Serialize(this, Json));
        }
        catch { }
    }
    public AppSettings Clone() => new()
    {
        ServerUrl = ServerUrl, Volume = Volume, LastRoomId = LastRoomId, LastView = LastView,
        AccentColor = AccentColor, WindowWidth = WindowWidth, WindowHeight = WindowHeight,
        WindowLeft = WindowLeft, WindowTop = WindowTop, WindowMaximized = WindowMaximized,
        FilePath = FilePath
    };
}