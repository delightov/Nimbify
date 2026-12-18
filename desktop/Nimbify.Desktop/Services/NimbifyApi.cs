using System.Globalization;
using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.Http.Json;
using System.Net.WebSockets;
using System.Text.Json;
using Nimbify.Desktop.Models;

namespace Nimbify.Desktop.Services;

public sealed class NimbifyApi
{
    private readonly HttpClient _http;

    /// <summary>
    /// Тот же HttpClient, что носит cookie сессии. Нужен MediaCache,
    /// чтобы скачивать аудио с авторизацией напрямую плееру.
    /// </summary>
    public HttpClient Http => _http;
    private readonly CookieContainer _cookies = new();
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);

    public string BaseUrl { get; private set; } = "http://127.0.0.1:5000";
    public CurrentUser? User { get; private set; }
    public bool IsAuthenticated => User is not null;

    public NimbifyApi(string baseUrl)
    {
        BaseUrl = Normalize(baseUrl);
        var handler = new HttpClientHandler { CookieContainer = _cookies, UseCookies = true };
        _http = new HttpClient(handler) { Timeout = TimeSpan.FromSeconds(60) };
    }

    public static string Normalize(string? url)
    {
        var u = (url ?? "").Trim();
        if (string.IsNullOrEmpty(u)) u = "http://127.0.0.1:5000";
        if (!u.StartsWith("http", StringComparison.OrdinalIgnoreCase)) u = "http://" + u;
        return u.TrimEnd('/');
    }

    public void Rebind(string baseUrl) => BaseUrl = Normalize(baseUrl);
    public string MusicUrl(string filename) => $"{BaseUrl}/music/{Uri.EscapeDataString(filename)}";

    /// <summary>Cookie сессии в виде заголовка — нужен для WebSocket-подключения к комнате.</summary>
    public string SessionCookieHeader()
    {
        try { return _cookies.GetCookieHeader(new Uri(BaseUrl)) ?? ""; }
        catch { return ""; }
    }

    /// <summary>Открывает WebSocket комнаты в том же сеансе (куки сессии).</summary>
    public async Task<ClientWebSocket> OpenRoomSocketAsync(string roomId, CancellationToken ct = default)
    {
        var baseUri = new Uri(BaseUrl);
        var uri = new Uri(baseUri, "/ws/rooms/" + Uri.EscapeDataString(roomId));
        var builder = new UriBuilder(uri)
        {
            Scheme = baseUri.Scheme == "https" ? "wss" : "ws",
            Port = uri.IsDefaultPort ? (baseUri.Scheme == "https" ? 443 : 80) : uri.Port
        };
        var ws = new ClientWebSocket();
        var cookies = SessionCookieHeader();
        if (!string.IsNullOrEmpty(cookies)) ws.Options.SetRequestHeader("Cookie", cookies);
        try
        {
            await ws.ConnectAsync(builder.Uri, ct).ConfigureAwait(false);
            return ws;
        }
        catch
        {
            ws.Dispose();
            throw;
        }
    }

    private async Task<string> SendRawAsync(HttpMethod method, string path, object? body, CancellationToken ct)
    {
        using var req = new HttpRequestMessage(method, BaseUrl + path);
        if (body is not null) req.Content = JsonContent.Create(body, options: Json);
        using var resp = await _http.SendAsync(req, ct);
        var raw = await resp.Content.ReadAsStringAsync(ct);
        if (!resp.IsSuccessStatusCode) throw new ApiException((int)resp.StatusCode, ExtractError(raw), raw);
        return raw;
    }

    private async Task<T> SendAsync<T>(HttpMethod method, string path, object? body = null, CancellationToken ct = default)
    {
        var raw = await SendRawAsync(method, path, body, ct);
        return JsonSerializer.Deserialize<T>(raw, Json) ?? throw new ApiException(500, "Пустой ответ сервера");
    }

    private static string ExtractError(string raw)
    {
        try
        {
            using var doc = JsonDocument.Parse(raw);
            if (doc.RootElement.TryGetProperty("error", out var e) && e.ValueKind == JsonValueKind.String)
                return e.GetString() ?? raw;
        }
        catch { }
        return string.IsNullOrWhiteSpace(raw) ? "Ошибка сервера" : raw;
    }

    // ---------- auth ----------
    public async Task<CurrentUser?> MeAsync(CancellationToken ct = default)
    {
        var r = await SendAsync<MeResponse>(HttpMethod.Get, "/api/auth/me", null, ct);
        User = r.Authenticated ? r.User : null;
        return User;
    }

    public async Task<CurrentUser> LoginAsync(string username, string password, CancellationToken ct = default)
    {
        var r = await SendAsync<AuthResponse>(HttpMethod.Post, "/api/auth/login", new { username, password }, ct);
        User = r.User ?? throw new ApiException(500, "Сервер не вернул пользователя");
        return User;
    }

    public async Task<CurrentUser> RegisterAsync(string username, string password, CancellationToken ct = default)
    {
        var r = await SendAsync<AuthResponse>(HttpMethod.Post, "/api/auth/register", new { username, password }, ct);
        User = r.User ?? throw new ApiException(500, "Сервер не вернул пользователя");
        return User;
    }

    public async Task LogoutAsync(CancellationToken ct = default)
    {
        await SendRawAsync(HttpMethod.Post, "/api/auth/logout", null, ct);
        User = null;
    }

    public Task<string> ChangePasswordAsync(string oldPw, string newPw, CancellationToken ct = default) =>
        SendRawAsync(HttpMethod.Post, "/api/auth/change-password", new { old_password = oldPw, new_password = newPw }, ct);

    public Task<string> ChangeUsernameAsync(string newName, CancellationToken ct = default) =>
        SendRawAsync(HttpMethod.Post, "/api/auth/change-username", new { new_username = newName }, ct);

    // ---------- library ----------
    public async Task<List<Track>> TracksAsync(CancellationToken ct = default)
    {
        var raw = await SendRawAsync(HttpMethod.Get, "/api/tracks", null, ct);
        return ParseTracks(raw);
    }

    public async Task<List<Track>> SearchAsync(string q, CancellationToken ct = default)
    {
        var raw = await SendRawAsync(HttpMethod.Get, "/api/search?q=" + Uri.EscapeDataString(q), null, ct);
        return ParseTracks(raw);
    }

    private List<Track> ParseTracks(string raw)
    {
        var list = new List<Track>();
        using var doc = JsonDocument.Parse(raw);
        if (doc.RootElement.ValueKind != JsonValueKind.Array) return list;
        foreach (var el in doc.RootElement.EnumerateArray())
        {
            var t = ParseTrack(el);
            if (t is not null) list.Add(t);
        }
        return list;
    }

    private Track? ParseTrack(JsonElement el)
    {
        if (el.ValueKind != JsonValueKind.Object) return null;
        var fn = GetString(el, "filename");
        if (string.IsNullOrEmpty(fn)) return null;
        var track = new Track
        {
            Filename = fn,
            Title = GetString(el, "title") ?? fn,
            Artist = GetString(el, "artist") ?? "",
            Album = GetString(el, "album"),
            // Обложка обязательна: без неё CoverUri пустой и все картинки в интерфейсе
            // оказываются заглушками, хотя сервер отдаёт их по /covers/.
            Cover = GetString(el, "cover"),
            Duration = GetDouble(el, "duration") ?? 0,
            PlayCount = GetInt(el, "playCount") ?? 0,
            Liked = el.TryGetProperty("liked", out var lk) && lk.ValueKind == JsonValueKind.True
        };
        track.Bind(BaseUrl);
        return track;
    }

    public async Task<DashboardData> DashboardAsync(CancellationToken ct = default)
    {
        var tracksTask = TracksAsync(ct);
        var playlistsTask = PlaylistsAsync(ct);
        await Task.WhenAll(tracksTask, playlistsTask);
        return new DashboardData(tracksTask.Result, playlistsTask.Result);
    }

    public Task<string> RecordPlayAsync(string filename, CancellationToken ct = default) =>
        SendRawAsync(HttpMethod.Post, "/api/play", new { filename }, ct);

    public async Task<bool> ToggleLikeAsync(string filename, CancellationToken ct = default) =>
        (await SendAsync<LikeResponse>(HttpMethod.Post, "/api/like", new { filename }, ct)).Liked;

    public async Task<int> UploadAsync(IEnumerable<string> files, CancellationToken ct = default)
    {
        using var form = new MultipartFormDataContent();
        foreach (var f in files)
        {
            var bytes = await File.ReadAllBytesAsync(f, ct);
            var part = new ByteArrayContent(bytes);
            part.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue("application/octet-stream");
            form.Add(part, "files", Path.GetFileName(f));
        }
        using var resp = await _http.PostAsync(BaseUrl + "/api/upload", form, ct);
        var raw = await resp.Content.ReadAsStringAsync(ct);
        if (!resp.IsSuccessStatusCode) throw new ApiException((int)resp.StatusCode, ExtractError(raw), raw);
        using var doc = JsonDocument.Parse(raw);
        return doc.RootElement.TryGetProperty("count", out var c) && c.TryGetInt32(out var n) ? n : 0;
    }

    // ---------- download ----------
    /// <summary>Скачивает файл трека с сервера и сохраняет по указанному пути.</summary>
    public async Task DownloadTrackAsync(string filename, string destinationPath, CancellationToken ct = default)
    {
        using var resp = await _http.GetAsync(BaseUrl + "/api/track/download/" + Uri.EscapeDataString(filename), ct);
        if (!resp.IsSuccessStatusCode)
        {
            var raw = await resp.Content.ReadAsStringAsync(ct);
            throw new ApiException((int)resp.StatusCode, ExtractError(raw), raw);
        }
        await using var file = File.Create(destinationPath);
        await resp.Content.CopyToAsync(file, ct);
    }

    // ---------- playlists ----------
    public async Task<List<PlaylistDto>> PlaylistsAsync(CancellationToken ct = default)
    {
        var raw = await SendRawAsync(HttpMethod.Get, "/api/playlists", null, ct);
        var list = new List<PlaylistDto>();
        using var doc = JsonDocument.Parse(raw);
        var root = doc.RootElement;
        var arr = root.ValueKind == JsonValueKind.Array ? root
            : root.ValueKind == JsonValueKind.Object && root.TryGetProperty("playlists", out var p) ? p : default;
        if (arr.ValueKind != JsonValueKind.Array) return list;
        foreach (var item in arr.EnumerateArray())
        {
            list.Add(new PlaylistDto
            {
                Id = GetString(item, "id") ?? GetString(item, "playlist_id") ?? "",
                Name = GetString(item, "name") ?? "Плейлист",
                Count = GetInt(item, "track_count") ?? GetInt(item, "count") ?? 0
            });
        }
        return list;
    }

    public Task<string> CreatePlaylistAsync(string name, CancellationToken ct = default) =>
        SendRawAsync(HttpMethod.Post, "/api/playlist/create", new { name }, ct);

    public async Task<PlaylistDetail> PlaylistAsync(string id, CancellationToken ct = default)
    {
        var raw = await SendRawAsync(HttpMethod.Get, $"/api/playlist/{Uri.EscapeDataString(id)}", null, ct);
        var detail = new PlaylistDetail();
        using var doc = JsonDocument.Parse(raw);
        var root = doc.RootElement;
        detail.Name = GetString(root, "name") ?? "";
        JsonElement items = default;
        if (root.ValueKind == JsonValueKind.Object)
        {
            if (root.TryGetProperty("tracks", out var tr)) items = tr;
            else if (root.TryGetProperty("items", out var it)) items = it;
        }
        if (items.ValueKind == JsonValueKind.Array)
        {
            foreach (var el in items.EnumerateArray())
            {
                var meta = el.ValueKind == JsonValueKind.Object && el.TryGetProperty("track", out var nested) && nested.ValueKind == JsonValueKind.Object ? nested : el;
                var fn = GetString(meta, "filename");
                if (string.IsNullOrEmpty(fn)) continue;
                var t = ParseTrack(meta);
                if (t is not null) detail.Tracks.Add(t);
            }
        }
        return detail;
    }

    public Task<string> AddToPlaylistAsync(string playlistId, Track track, CancellationToken ct = default) =>
        SendRawAsync(HttpMethod.Post, $"/api/playlist/{Uri.EscapeDataString(playlistId)}/add",
            new
            {
                track = new
                {
                    filename = track.Filename,
                    title = track.Title,
                    artist = track.Artist,
                    album = track.Album,
                    duration = track.Duration,
                    source = "local"
                }
            }, ct);

    public Task<string> RemoveFromPlaylistAsync(string playlistId, int index, CancellationToken ct = default) =>
        SendRawAsync(HttpMethod.Post, $"/api/playlist/{Uri.EscapeDataString(playlistId)}/remove", new { index }, ct);

    /// <summary>Импорт плейлиста из файла M3U/M3U8/PLS (то, что отдаёт AIMP, Winamp, foobar2000).</summary>
    public async Task<M3uImportResult> ImportM3uAsync(string filePath, string? name = null, CancellationToken ct = default)
    {
        using var form = new MultipartFormDataContent();
        var bytes = await File.ReadAllBytesAsync(filePath, ct);
        var part = new ByteArrayContent(bytes);
        part.Headers.ContentType = new System.Net.Http.Headers.MediaTypeHeaderValue("application/octet-stream");
        form.Add(part, "file", Path.GetFileName(filePath));
        if (!string.IsNullOrWhiteSpace(name))
            form.Add(new StringContent(name!), "name");

        using var resp = await _http.PostAsync(BaseUrl + "/api/playlist/import-m3u", form, ct);
        var raw = await resp.Content.ReadAsStringAsync(ct);
        if (!resp.IsSuccessStatusCode) throw new ApiException((int)resp.StatusCode, ExtractError(raw), raw);

        var result = new M3uImportResult();
        try
        {
            using var doc = JsonDocument.Parse(raw);
            var root = doc.RootElement;
            if (root.ValueKind != JsonValueKind.Object) return result;
            result.Message = GetString(root, "message") ?? "Импортировано";
            result.PlaylistId = GetString(root, "playlist_id") ?? "";
            result.Tracks = GetInt(root, "tracks_count") ?? GetInt(root, "tracks") ?? GetInt(root, "count") ?? 0;
            result.LocalMatched = GetInt(root, "matched") ?? GetInt(root, "matched_local") ?? 0;
            result.External = GetInt(root, "external") ?? GetInt(root, "total_external") ?? 0;
        }
        catch (JsonException) { result.Message = raw; }
        return result;
    }

    public async Task<List<RoomInfo>> PublicRoomsAsync(CancellationToken ct = default)
    {
        var list = new List<RoomInfo>();
        try
        {
            var raw = await SendRawAsync(HttpMethod.Get, "/api/v1/rooms/public", null, ct);
            using var doc = JsonDocument.Parse(raw);
            var root = doc.RootElement;
            var arr = root.ValueKind == JsonValueKind.Array ? root
                : root.ValueKind == JsonValueKind.Object && root.TryGetProperty("rooms", out var r) ? r : default;
            if (arr.ValueKind == JsonValueKind.Array)
                foreach (var el in arr.EnumerateArray())
                {
                    var room = JsonSerializer.Deserialize<RoomInfo>(el.GetRawText(), Json);
                    if (room is not null && !string.IsNullOrEmpty(room.Id)) list.Add(room);
                }
        }
        catch (ApiException) { }
        return list;
    }

    private static string? GetString(JsonElement e, string name) =>
        e.ValueKind == JsonValueKind.Object && e.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;

    private static int? GetInt(JsonElement e, string name) =>
        e.ValueKind == JsonValueKind.Object && e.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.Number && v.TryGetInt32(out var i) ? i : null;

    private static double? GetDouble(JsonElement e, string name) =>
        e.ValueKind == JsonValueKind.Object && e.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.Number && v.TryGetDouble(out var d) ? d : null;

    // ---------- rooms (v1) ----------
    public Task<RoomSnapshot> CreateRoomAsync(string name, bool isPublic, CancellationToken ct = default) =>
        SendAsync<RoomSnapshot>(HttpMethod.Post, "/api/v1/rooms", new { name, is_public = isPublic }, ct);

    public Task<RoomSnapshot> JoinRoomAsync(string roomId, CancellationToken ct = default) =>
        SendAsync<RoomSnapshot>(HttpMethod.Post, $"/api/v1/rooms/{Uri.EscapeDataString(roomId)}/join", null, ct);

    public Task<RoomSnapshot> GetRoomAsync(string roomId, CancellationToken ct = default) =>
        SendAsync<RoomSnapshot>(HttpMethod.Get, $"/api/v1/rooms/{Uri.EscapeDataString(roomId)}", null, ct);

    public Task<string> LeaveRoomAsync(string roomId, CancellationToken ct = default) =>
        SendRawAsync(HttpMethod.Post, $"/api/v1/rooms/{Uri.EscapeDataString(roomId)}/leave", null, ct);

    public Task<string> HeartbeatAsync(string roomId, CancellationToken ct = default) =>
        SendRawAsync(HttpMethod.Post, $"/api/v1/rooms/{Uri.EscapeDataString(roomId)}/heartbeat", null, ct);

    public async Task<RoomSnapshot> UpdateQueueAsync(string roomId, int queueVersion, IEnumerable<string> trackIds, CancellationToken ct = default)
    {
        var raw = await SendRawAsync(HttpMethod.Patch, $"/api/v1/rooms/{Uri.EscapeDataString(roomId)}/queue",
            new { queue_version = queueVersion, items = trackIds.Select(id => new { track_id = id }).ToArray() }, ct);
        return JsonSerializer.Deserialize<RoomSnapshot>(raw, Json) ?? throw new ApiException(500, "Пустой ответ сервера");
    }

    public Task<string> SendPlaybackAsync(string roomId, string status, string? trackId, long positionMs, CancellationToken ct = default) =>
        SendRawAsync(HttpMethod.Post, $"/api/v1/rooms/{Uri.EscapeDataString(roomId)}/playback",
            new { status, track_id = trackId, position_ms = positionMs }, ct);

    // ---------- online search ----------
    /// <summary>Внешний поиск треков (сервер ходит в iTunes — ключи не нужны).</summary>
    public async Task<List<OnlineTrack>> SearchOnlineAsync(string query, int limit = 20, CancellationToken ct = default)
    {
        var list = new List<OnlineTrack>();
        var q = (query ?? "").Trim();
        if (q.Length == 0) return list;
        var raw = await SendRawAsync(HttpMethod.Get,
            "/api/search/online?q=" + Uri.EscapeDataString(q) + "&limit=" + limit.ToString(CultureInfo.InvariantCulture), null, ct);
        using var doc = JsonDocument.Parse(raw);
        var root = doc.RootElement;
        var arr = root.ValueKind == JsonValueKind.Array ? root
            : root.ValueKind == JsonValueKind.Object && root.TryGetProperty("tracks", out var t) ? t : default;
        if (arr.ValueKind != JsonValueKind.Array) return list;
        foreach (var el in arr.EnumerateArray())
        {
            var item = JsonSerializer.Deserialize<OnlineTrack>(el.GetRawText(), Json);
            if (item is not null && !string.IsNullOrEmpty(item.Title)) list.Add(item);
        }
        return list;
    }

    /// <summary>Единый поиск: локальная медиатека + Deezer (артисты/треки/альбомы).</summary>
    public async Task<SearchAllResult> SearchAllAsync(string query, CancellationToken ct = default)
    {
        var result = new SearchAllResult { Query = (query ?? "").Trim() };
        if (result.Query.Length == 0) return result;
        var raw = await SendRawAsync(HttpMethod.Get, "/api/search/all?q=" + Uri.EscapeDataString(result.Query), null, ct);
        using var doc = JsonDocument.Parse(raw);
        var root = doc.RootElement;
        if (root.ValueKind != JsonValueKind.Object) return result;

        if (root.TryGetProperty("local", out var local) && local.ValueKind == JsonValueKind.Array)
            foreach (var el in local.EnumerateArray())
            {
                var t = ParseTrack(el);
                if (t is not null) result.Local.Add(t);
            }

        Collect(root, "tracks", result.Tracks);
        Collect(root, "albums", result.Albums);
        Collect(root, "artists", result.Artists);
        return result;

        static void Collect<T>(JsonElement root, string name, List<T> target)
        {
            if (!root.TryGetProperty(name, out var arr) || arr.ValueKind != JsonValueKind.Array) return;
            foreach (var el in arr.EnumerateArray())
            {
                var item = JsonSerializer.Deserialize<T>(el.GetRawText(), Json);
                if (item is not null) target.Add(item);
            }
        }
    }

    // ---------- releases (Deezer, читается сервером) ----------
    /// <summary>Новинки: релизы за последние 7 дней. Сервер сам ходит в Deezer и кэширует на 15 минут.</summary>
    public async Task<ReleasesWeek> ReleasesWeekAsync(CancellationToken ct = default)
    {
        var raw = await SendRawAsync(HttpMethod.Get, "/api/releases/week", null, ct);
        using var doc = JsonDocument.Parse(raw);
        var result = new ReleasesWeek();
        var root = doc.RootElement;
        if (root.ValueKind != JsonValueKind.Object) return result;
        result.Unavailable = root.TryGetProperty("unavailable", out var un) && un.ValueKind == JsonValueKind.True;
        result.WeekAgo = GetString(root, "week_ago") ?? "";
        Fill(root, "this_week", result.ThisWeek);
        Fill(root, "recent", result.Recent);
        return result;

        static void Fill(JsonElement root, string name, List<Release> target)
        {
            if (!root.TryGetProperty(name, out var arr) || arr.ValueKind != JsonValueKind.Array) return;
            foreach (var el in arr.EnumerateArray())
            {
                var r = JsonSerializer.Deserialize<Release>(el.GetRawText(), Json);
                if (r is not null && !string.IsNullOrEmpty(r.Title)) target.Add(r);
            }
        }
    }
}

public sealed class PlaylistDto
{
    public string Id { get; set; } = "";
    public string Name { get; set; } = "";
    public int Count { get; set; }
    public override string ToString() => Count > 0 ? $"{Name} · {Count}" : Name;
}

public sealed class PlaylistDetail
{
    public string Name { get; set; } = "";
    public List<Track> Tracks { get; } = new();
}

public sealed record DashboardData(List<Track> Tracks, List<PlaylistDto> Playlists);

/// <summary>Итог импорта M3U: сколько треков распознано и сколько нашлось в своей медиатеке.</summary>
public sealed class M3uImportResult
{
    public string Message { get; set; } = "";
    public string PlaylistId { get; set; } = "";
    public int Tracks { get; set; }
    public int LocalMatched { get; set; }
    public int External { get; set; }
}

/// <summary>Ответ `/api/search/all`: локальные треки + внешние треки/альбомы/артисты Deezer.</summary>
public sealed class SearchAllResult
{
    public string Query { get; set; } = "";
    public List<Track> Local { get; } = new();
    public List<OnlineTrack> Tracks { get; } = new();
    public List<OnlineAlbum> Albums { get; } = new();
    public List<OnlineArtist> Artists { get; } = new();
    public bool IsEmpty => Local.Count == 0 && Tracks.Count == 0 && Albums.Count == 0 && Artists.Count == 0;
}

/// <summary>Ответ `/api/releases/week`: `this_week` — за 7 дней, `recent` — за 30 дней (запас).</summary>
public sealed class ReleasesWeek
{
    public List<Release> ThisWeek { get; } = new();
    public List<Release> Recent { get; } = new();
    public string WeekAgo { get; set; } = "";
    public bool Unavailable { get; set; }

    public IEnumerable<Release> All => ThisWeek.Concat(Recent);
    public bool IsEmpty => ThisWeek.Count == 0 && Recent.Count == 0;
}

public sealed class ApiException : Exception
{
    public int StatusCode { get; }
    /// <summary>Сырое тело ответа — нужно для обработки 409 queue_conflict (там лежит актуальный снимок комнаты).</summary>
    public string? Body { get; }

    /// <summary>Готовый снимок комнаты из тела 409 <c>queue_conflict</c>, если он там был.</summary>
    public RoomSnapshot? Snapshot { get; }

    public ApiException(int code, string message) : this(code, message, null) { }

    public ApiException(int code, string message, string? body) : base(message)
    {
        StatusCode = code;
        Body = body;
        Snapshot = code == 409 ? TryParseSnapshot(body) : null;
    }

    private static RoomSnapshot? TryParseSnapshot(string? body)
    {
        if (string.IsNullOrWhiteSpace(body)) return null;
        try
        {
            using var doc = JsonDocument.Parse(body);
            if (!doc.RootElement.TryGetProperty("snapshot", out var snap)) return null;
            return JsonSerializer.Deserialize<RoomSnapshot>(snap.GetRawText(),
                new JsonSerializerOptions(JsonSerializerDefaults.Web));
        }
        catch { return null; }
    }
}