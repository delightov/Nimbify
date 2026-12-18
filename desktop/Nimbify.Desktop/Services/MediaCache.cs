using System.IO;
using System.Net.Http;

namespace Nimbify.Desktop.Services;

/// <summary>
/// Отдаёт плееру локальную копию трека.
/// Причина: <c>/music/&lt;file&gt;</c> на сервере закрыт авторизацией и требует cookie сессии,
/// а MediaPlayer открывает URI напрямую, без cookie — поэтому сервер отвечал 401
/// и воспроизведение молча не начиналось. Скачиваем файл через HttpClient,
/// который cookie уже держит, и отдаём плееру путь к файлу.
/// </summary>
public sealed class MediaCache : IDisposable
{
    private readonly HttpClient _http;
    private readonly string _folder;
    private readonly object _gate = new();
    private readonly Dictionary<string, Task<string>> _inFlight = new(StringComparer.OrdinalIgnoreCase);
    private readonly Queue<string> _order = new();
    private const int MaxCachedFiles = 40;

    public MediaCache(HttpClient http)
    {
        _http = http;
        _folder = Path.Combine(Path.GetTempPath(), "Nimbify", "media");
        Directory.CreateDirectory(_folder);
    }

    /// <summary>Возвращает локальный путь с расширением исходного файла (для MediaPlayer важны кодек-хинты).</summary>
    public async Task<string> GetLocalPathAsync(string remoteUrl, string fileName, CancellationToken ct = default)
    {
        var originalExt = Path.GetExtension(fileName);
        var ext = string.IsNullOrEmpty(originalExt) ? ".mp3" : originalExt;
        var safeName = SafeName(fileName) + ext;
        var path = Path.Combine(_folder, safeName);

        Task<string>? running;
        lock (_gate)
        {
            if (File.Exists(path) && new FileInfo(path).Length > 0) return path;
            _inFlight.TryGetValue(path, out running);
        }
        if (running is not null) return await running.ConfigureAwait(false);

        var task = DownloadAsync(remoteUrl, path, ct);
        lock (_gate)
        {
            _inFlight[path] = task;
            _order.Enqueue(path);
            while (_order.Count > MaxCachedFiles)
            {
                var old = _order.Dequeue();
                if (old != path) TryDelete(old);
            }
        }

        try { return await task.ConfigureAwait(false); }
        finally { lock (_gate) _inFlight.Remove(path); }
    }

    private async Task<string> DownloadAsync(string remoteUrl, string path, CancellationToken ct)
    {
        using var response = await _http.GetAsync(remoteUrl, HttpCompletionOption.ResponseHeadersRead, ct).ConfigureAwait(false);
        if (!response.IsSuccessStatusCode)
            throw new InvalidOperationException(
                $"Сервер вернул {(int)response.StatusCode} {response.ReasonPhrase} для файла «{Path.GetFileName(remoteUrl)}».");

        var temp = path + ".part";
        await using (var file = File.Create(temp))
            await response.Content.CopyToAsync(file, ct).ConfigureAwait(false);

        // Пишем во временный файл и подменяем атомарно: плеер никогда не увидит недокачанный трек.
        File.Move(temp, path, overwrite: true);
        return path;
    }

    private static string SafeName(string fileName)
    {
        var hash = Convert.ToHexString(System.Security.Cryptography.SHA1.HashData(
            System.Text.Encoding.UTF8.GetBytes(fileName))).Substring(0, 16);
        return hash;
    }

    private static void TryDelete(string path)
    {
        try { if (File.Exists(path)) File.Delete(path); } catch { /* файл занят плеером — удалится позже */ }
    }

    public void Clear()
    {
        lock (_gate)
        {
            foreach (var p in _order) TryDelete(p);
            _order.Clear();
        }
    }

    public void Dispose() => Clear();
}