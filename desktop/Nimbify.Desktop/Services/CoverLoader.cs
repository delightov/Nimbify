using System.Collections.Concurrent;
using System.IO;
using System.Net.Http;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Nimbify.Desktop.Models;

namespace Nimbify.Desktop.Services;

/// <summary>Асинхронно скачивает обложки и отдаёт уменьшенные BitmapSource в UI.</summary>
public sealed class CoverLoader
{
    private readonly HttpClient _http;
    private readonly ConcurrentDictionary<string, ImageSource?> _cache = new();
    private readonly ConcurrentDictionary<string, byte> _inFlight = new();
    private readonly SemaphoreSlim _gate = new(4, 4);

    /// <summary>
    /// Загрузчик обложек. Http-клиент передаётся снаружи и обязан быть тем же,
    /// что носит cookie сессии: сервер отдаёт /covers/ только авторизованным,
    /// поэтому анонимный HttpClient молча получал 401 и обложки оставались пустыми.
    /// </summary>
    public CoverLoader(HttpClient http) => _http = http;

    public ImageSource? Cached(string? url) =>
        url is not null && _cache.TryGetValue(url, out var img) ? img : null;

    /// <summary>Возвращает кэш-хит сразу или null и запускает фоновую загрузку.</summary>
    public ImageSource? GetOrStart(Uri? uri, Action<ImageSource?> onLoaded)
    {
        if (uri is null) return null;
        var key = uri.ToString();
        if (_cache.TryGetValue(key, out var cached)) return cached;
        if (!_inFlight.TryAdd(key, 0)) return null;

        _ = Task.Run(async () =>
        {
            await _gate.WaitAsync();
            ImageSource? image = null;
            try
            {
                var bytes = await _http.GetByteArrayAsync(uri);
                image = Decode(bytes);
            }
            catch { image = null; }
            finally
            {
                _gate.Release();
                _inFlight.TryRemove(key, out _);
                _cache[key] = image;
            }
            onLoaded(image);
        });
        return null;
    }

    /// <summary>Полная ссылка на обложку (внешний каталог) — тот же кэш, без базового URL сервера.</summary>
    public ImageSource? GetOrStartUrl(string? url, Action<ImageSource?> onLoaded) =>
        string.IsNullOrEmpty(url) ? null : GetOrStart(new Uri(url), onLoaded);

    private static ImageSource? Decode(byte[] bytes)
    {
        using var stream = new MemoryStream(bytes);
        var decoder = BitmapDecoder.Create(stream, BitmapCreateOptions.PreservePixelFormat, BitmapCacheOption.OnLoad);
        var frame = decoder.Frames[0];
        BitmapSource result = frame;
        if (frame.PixelWidth > 120)
        {
            var scale = 120.0 / frame.PixelWidth;
            result = new TransformedBitmap(frame, new ScaleTransform(scale, scale));
        }
        result.Freeze();
        return result;
    }
}