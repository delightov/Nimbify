using System.ComponentModel;
using System.Globalization;
using System.Runtime.CompilerServices;
using System.Text.Json.Serialization;

namespace Nimbify.Desktop.Models;

public abstract class Observable : INotifyPropertyChanged
{
    public event PropertyChangedEventHandler? PropertyChanged;
    protected bool Set<T>(ref T field, T value, [CallerMemberName] string? name = null)
    {
        if (EqualityComparer<T>.Default.Equals(field, value)) return false;
        field = value; PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name)); return true;
    }
    protected void Raise([CallerMemberName] string? name = null) => PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
}

public sealed class CurrentUser
{
    [JsonPropertyName("username")] public string Username { get; set; } = "";
    [JsonPropertyName("role")] public string Role { get; set; } = "user";
    [JsonPropertyName("avatar")] public string? Avatar { get; set; }
}

public sealed class MeResponse
{
    [JsonPropertyName("authenticated")] public bool Authenticated { get; set; }
    [JsonPropertyName("user")] public CurrentUser? User { get; set; }
}

public sealed class AuthResponse
{
    [JsonPropertyName("success")] public bool Success { get; set; }
    [JsonPropertyName("user")] public CurrentUser? User { get; set; }
}

public sealed class LikeResponse
{
    [JsonPropertyName("liked")] public bool Liked { get; set; }
}

public sealed class Track : Observable
{
    private bool _liked;
    private Uri? _uri;

    [JsonPropertyName("filename")] public string Filename { get; set; } = "";
    [JsonPropertyName("title")] public string Title { get; set; } = "";
    [JsonPropertyName("artist")] public string Artist { get; set; } = "";
    [JsonPropertyName("album")] public string? Album { get; set; }
    [JsonPropertyName("year")] public string? Year { get; set; }
    [JsonPropertyName("genre")] public string? Genre { get; set; }
    [JsonPropertyName("duration")] public double Duration { get; set; }
    [JsonPropertyName("playCount")] public int PlayCount { get; set; }
    [JsonPropertyName("liked")] public bool Liked { get => _liked; set { if (Set(ref _liked, value)) Raise(nameof(HeartIcon)); } }
    [JsonPropertyName("cover")] public string? Cover { get; set; }
    [JsonPropertyName("coverGradient")] public string? CoverGradient { get; set; }
    [JsonPropertyName("coverInitials")] public string? CoverInitials { get; set; }

    [JsonIgnore] public string BaseUrl { get; set; } = "";
    [JsonIgnore] public Uri Uri => _uri ??= new Uri($"{BaseUrl.TrimEnd('/')}/music/{Uri.EscapeDataString(Filename)}");
    /// <summary>
    /// Абсолютный URL обложки. Часть обложек приходит внешним адресом
    /// (iTunes / Deezer CDN), часть — относительным путём (/covers/…).
    /// Раньше адрес всегда склеивался с BaseUrl, и для внешних обложек
    /// получалось «http://серверhttps://cdn…» — Uri-конструктор падал,
    /// и в каталоге такие треки оставались без картинки, хотя в плеере
    /// обложка была (там её грузили по прямому адресу).
    /// </summary>
    [JsonIgnore]
    public Uri? CoverUri => string.IsNullOrEmpty(Cover) ? null : ToAbsolute(Cover!);

    private Uri? ToAbsolute(string cover)
    {
        if (Uri.TryCreate(cover, UriKind.Absolute, out var absolute) &&
            (absolute.Scheme == Uri.UriSchemeHttp || absolute.Scheme == Uri.UriSchemeHttps))
            return absolute;
        return Uri.TryCreate(BaseUrl.TrimEnd('/') + "/" + cover.TrimStart('/'), UriKind.Absolute, out var rel)
            ? rel
            : null;
    }
    [JsonIgnore] public string Initials => !string.IsNullOrEmpty(CoverInitials) ? CoverInitials! : Subtitle(Artist, Title);
    private System.Windows.Media.ImageSource? _coverImage;

    [JsonIgnore]
    public System.Windows.Media.ImageSource? CoverImage
    {
        get => _coverImage;
        set => Set(ref _coverImage, value);
    }

    [JsonIgnore] public string Display => string.IsNullOrEmpty(Artist) ? Title : $"{Artist} — {Title}";
    [JsonIgnore] public string DurationText => Duration > 0 ? TimeSpan.FromSeconds(Duration).ToString(@"m\:ss") : "";

    private string _rowNumber = "";
    /// <summary>Номер строки в том списке, где сейчас показан трек.</summary>
    [JsonIgnore]
    public string RowNumber
    {
        get => _rowNumber;
        set => Set(ref _rowNumber, value);
    }

    [JsonIgnore] public string HeartIcon => Liked ? "\uEB51" : "\uEB52";
    /// <summary>Счётчик прослушиваний для списков: цифра + подпись, без эмодзи.</summary>
    [JsonIgnore] public string PlayCountText => PlayCount > 0 ? PlayCount.ToString() : "";

    /// <summary>Альбом для списка: сервер иногда кладёт туда заглушку или подпись лайка.</summary>
    [JsonIgnore] public string AlbumText =>
        string.IsNullOrWhiteSpace(Album)
        || Album.Equals("Неизвестный альбом", StringComparison.OrdinalIgnoreCase)
        || Album.Equals("Мне нравится", StringComparison.OrdinalIgnoreCase)
            ? ""
            : Album;

    /// <summary>
    /// Подпись строки: «Артист · Альбом», но без прочерков и без повторов.
    /// Раньше в каждой строке стояло «Мне нравится» или «—» — шум, который
    /// читается как ошибка данных, а не как оформление.
    /// </summary>
    [JsonIgnore] public string Caption => BuildCaption(Artist, AlbumText);

    private static string BuildCaption(string? artist, string? album)
    {
        var a = (artist ?? "").Trim();
        var b = (album ?? "").Trim();
        if (a.Length == 0 && b.Length == 0) return "Неизвестный исполнитель";
        if (a.Length == 0) return b;
        if (b.Length == 0 || string.Equals(a, b, StringComparison.OrdinalIgnoreCase)) return a;
        return a + " · " + b;
    }

    private static string Subtitle(string artist, string title)
    {
        var a = string.IsNullOrWhiteSpace(artist) ? "" : artist.Trim()[0].ToString().ToUpperInvariant();
        var b = string.IsNullOrWhiteSpace(title) ? "" : title.Trim()[0].ToString().ToUpperInvariant();
        var result = (a + b).Trim();
        return result.Length == 0 ? "♪" : result;
    }

    /// <summary>Номер строки в полотне: заполняется при загрузке в список.</summary>

    /// <summary>
    /// Автоматизация и экранные дикторы читают ToString() элемента списка.
    /// Имя типа здесь бесполезно — возвращаем «Артист — Название».
    /// </summary>
    public override string ToString() => string.IsNullOrEmpty(Title) ? "" : Display;

    public void Bind(string baseUrl) { BaseUrl = baseUrl; _uri = null; Raise(nameof(CoverUri)); Raise(nameof(CoverImage)); }
}

public sealed class RoomMember
{
    [JsonPropertyName("username")] public string Username { get; set; } = "";
    [JsonPropertyName("role")] public string Role { get; set; } = "listener";
    [JsonPropertyName("last_seen_at")] public long LastSeenAt { get; set; }
    public bool IsOwner => Role == "owner";
    /// <summary>Глиф короны (Segoe Fluent Icons) вместо эмодзи.</summary>
    public string Glyph => IsOwner ? "\uE735" : "\uE77B";
    public string RoleLabel => IsOwner ? "владелец" : "слушатель";
    public string Display => IsOwner ? "\u2605 " + Username : Username;

    public override string ToString() => Display;
}

public sealed class RoomInfo
{
    [JsonPropertyName("id")] public string Id { get; set; } = "";
    [JsonPropertyName("code")] public string Code { get; set; } = "";
    [JsonPropertyName("name")] public string Name { get; set; } = "";
    [JsonPropertyName("owner_username")] public string OwnerUsername { get; set; } = "";
    [JsonPropertyName("is_public")] public int IsPublic { get; set; }
    [JsonPropertyName("max_members")] public int MaxMembers { get; set; }
    [JsonPropertyName("status")] public string Status { get; set; } = "active";
    [JsonPropertyName("queue_version")] public int QueueVersion { get; set; }
    [JsonPropertyName("member_count")] public int MemberCount { get; set; }
    // Глифы Segoe Fluent Icons вместо эмодзи: шрифт интерфейса (Segoe UI Variable)
    // не содержит цветных эмодзи, и 🌐/🔒 рисовались пустым квадратом.
    public string Display => (IsPublic == 1 ? "\uE774 " : "\uE72E ") + Name + " · " + Code + (MemberCount > 0 ? "  (" + MemberCount + ")" : "");

    // --- поля для карточки в списке комнат (ItemTemplate) ---
    public string VisibilityGlyph => IsPublic == 1 ? "\uE774" : "\uE72E";
    public string VisibilityLabel => IsPublic == 1 ? "публичная" : "по приглашению";
    public string MembersLabel => MemberCount + " " + Plural(MemberCount, "участник", "участника", "участников");
    public string OwnerLabel => "владелец: " + OwnerUsername;
    public string CodeLabel => "код " + Code;

    private static string Plural(int n, string one, string few, string many)
    {
        var m100 = n % 100; var m10 = n % 10;
        if (m100 >= 11 && m100 <= 14) return many;
        if (m10 == 1) return one;
        if (m10 >= 2 && m10 <= 4) return few;
        return many;
    }

    /// <summary>
    /// Без этого ListBox рисовал имя типа: «Nimbify.Desktop.Models.RoomInfo».
    /// Список без ItemTemplate показывает ToString(), а не Display.
    /// </summary>
    public override string ToString() => Display;
}

public sealed class QueueItem
{
    [JsonPropertyName("id")] public string Id { get; set; } = "";
    [JsonPropertyName("track_id")] public string TrackId { get; set; } = "";
    [JsonPropertyName("position")] public int Position { get; set; }
    [JsonPropertyName("added_by")] public string AddedBy { get; set; } = "";
    public string Display { get; set; } = "";
    /// <summary>Номер в очереди: 01, 02… (Position с сервера 0-based).</summary>
    public string Number => (Position + 1).ToString("00");
    /// <summary>«добавил uidemo» — пустая строка, если автор не пришёл.</summary>
    public string AddedByLabel => string.IsNullOrWhiteSpace(AddedBy) ? "" : "добавил " + AddedBy;
    public bool HasAddedBy => !string.IsNullOrWhiteSpace(AddedBy);
    public override string ToString() => Display;
}

public sealed class PlaybackState
{
    [JsonPropertyName("state_version")] public int StateVersion { get; set; }
    [JsonPropertyName("status")] public string Status { get; set; } = "stopped";
    [JsonPropertyName("track_id")] public string? TrackId { get; set; }
    [JsonPropertyName("position_ms")] public long PositionMs { get; set; }
    [JsonPropertyName("started_at_ms")] public long? StartedAtMs { get; set; }
    [JsonPropertyName("updated_at")] public long UpdatedAt { get; set; }

    public long EffectivePositionMs()
    {
        if (Status != "playing" || StartedAtMs is null) return PositionMs;
        return Math.Max(0, PositionMs + (DateTimeOffset.UtcNow.ToUnixTimeMilliseconds() - StartedAtMs.Value));
    }
}

public sealed class RoomSnapshot
{
    [JsonPropertyName("room")] public RoomInfo Room { get; set; } = new();
    [JsonPropertyName("members")] public List<RoomMember> Members { get; set; } = new();
    [JsonPropertyName("queue")] public List<QueueItem> Queue { get; set; } = new();
    [JsonPropertyName("playback")] public PlaybackState Playback { get; set; } = new();
}

/// <summary>Трек из внешнего каталога (`/api/search/online`, iTunes). Только предпрослушивание, не скачивается.</summary>
public sealed class OnlineTrack : Observable
{
    private System.Windows.Media.ImageSource? _coverImage;

    [JsonPropertyName("title")] public string Title { get; set; } = "";
    [JsonPropertyName("artist")] public string Artist { get; set; } = "";
    [JsonPropertyName("album")] public string? Album { get; set; }
    [JsonPropertyName("cover")] public string? Cover { get; set; }
    [JsonPropertyName("preview")] public string? Preview { get; set; }
    [JsonPropertyName("duration")] public double Duration { get; set; }
    [JsonPropertyName("external_id")] public long? ExternalId { get; set; }

    [JsonIgnore] public System.Windows.Media.ImageSource? CoverImage { get => _coverImage; set => Set(ref _coverImage, value); }
    [JsonIgnore] public Uri? CoverUri => string.IsNullOrEmpty(Cover) ? null : new Uri(Cover!);
    [JsonIgnore] public Uri? PreviewUri => string.IsNullOrEmpty(Preview) ? null : new Uri(Preview!);
    [JsonIgnore] public bool HasPreview => PreviewUri is not null;
    [JsonIgnore] public string Display => string.IsNullOrEmpty(Artist) ? Title : $"{Artist} — {Title}";
    [JsonIgnore] public string DurationText => Duration > 0 ? TimeSpan.FromSeconds(Duration).ToString(@"m\:ss") : "";
    [JsonIgnore] public string Initials => string.IsNullOrWhiteSpace(Artist) ? "♪" : Artist.Trim()[0].ToString().ToUpperInvariant();
}

/// <summary>Альбом внешнего каталога (Deezer).</summary>
public sealed class OnlineAlbum : Observable
{
    private System.Windows.Media.ImageSource? _coverImage;

    [JsonPropertyName("id")] public long Id { get; set; }
    [JsonPropertyName("title")] public string Title { get; set; } = "";
    [JsonPropertyName("artist")] public string Artist { get; set; } = "";
    [JsonPropertyName("cover")] public string? Cover { get; set; }
    [JsonPropertyName("release_date")] public string? ReleaseDate { get; set; }
    [JsonPropertyName("tracks_count")] public int? TrackCount { get; set; }

    [JsonIgnore] public System.Windows.Media.ImageSource? CoverImage { get => _coverImage; set => Set(ref _coverImage, value); }
    [JsonIgnore] public string Display => string.IsNullOrEmpty(Artist) ? Title : $"{Artist} — {Title}";
    public override string ToString() => Display;
}

/// <summary>Исполнитель внешнего каталога (Deezer).</summary>
public sealed class OnlineArtist
{
    [JsonPropertyName("id")] public long Id { get; set; }
    [JsonPropertyName("name")] public string Name { get; set; } = "";
    [JsonPropertyName("picture")] public string? Picture { get; set; }
    public override string ToString() => Name;
}

/// <summary>Релиз из внешнего каталога Deezer (`/api/releases/week`).</summary>
public sealed class Release : Observable
{
    private System.Windows.Media.ImageSource? _coverImage;

    [JsonPropertyName("id")] public long Id { get; set; }
    [JsonPropertyName("title")] public string Title { get; set; } = "";
    [JsonPropertyName("artist")] public string Artist { get; set; } = "";
    [JsonPropertyName("artist_id")] public long? ArtistId { get; set; }
    [JsonPropertyName("cover")] public string? Cover { get; set; }
    [JsonPropertyName("release_date")] public string? ReleaseDate { get; set; }
    [JsonPropertyName("nb_tracks")] public int? TrackCount { get; set; }
    [JsonPropertyName("record_type")] public string? RecordType { get; set; }
    [JsonPropertyName("source")] public string? Source { get; set; }

    [JsonIgnore] public System.Windows.Media.ImageSource? CoverImage { get => _coverImage; set => Set(ref _coverImage, value); }
    [JsonIgnore] public string Display => string.IsNullOrEmpty(Artist) ? Title : $"{Artist} — {Title}";
    [JsonIgnore] public string Meta => string.Join(" · ",
        new[]
        {
            string.IsNullOrEmpty(ReleaseDate) ? null : ShortDate(ReleaseDate),
            RecordType == "single" ? "сингл" : RecordType == "ep" ? "EP" : (TrackCount is > 0 ? TrackCount + " трек(ов)" : null)
        }.Where(x => x is not null));
    [JsonIgnore] public string Initials => string.IsNullOrWhiteSpace(Artist) ? "♪" : Artist.Trim()[0].ToString().ToUpperInvariant();

    public Uri? CoverUri => string.IsNullOrEmpty(Cover) ? null : new Uri(Cover!);

    private static string ShortDate(string iso) =>
        DateTime.TryParse(iso, CultureInfo.InvariantCulture, DateTimeStyles.None, out var d) ? d.ToString("dd.MM.yyyy") : iso;

    /// <summary>Год релиза: в узкой карточке дата целиком не читается, а год — да.</summary>
    [JsonIgnore] public string Year =>
        DateTime.TryParse(ReleaseDate, CultureInfo.InvariantCulture, DateTimeStyles.None, out var y)
            ? y.Year.ToString()
            : "";
}
