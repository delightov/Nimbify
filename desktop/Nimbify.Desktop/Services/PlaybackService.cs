using Nimbify.Desktop.Models;

namespace Nimbify.Desktop.Services;

public enum RepeatMode { None, All, One }

/// <summary>Очередь воспроизведения. MediaPlayer подключается из UI-слоя (PlayMedia).</summary>
public sealed class PlaybackService
{
    public List<Track> Queue { get; private set; } = new();
    public int CurrentIndex { get; private set; } = -1;
    public RepeatMode Repeat { get; set; } = RepeatMode.All;
    public Track? Current => CurrentIndex >= 0 && CurrentIndex < Queue.Count ? Queue[CurrentIndex] : null;

    /// <summary>Подставляется MainWindow: (uri, autoPlay).</summary>
    public Action<Track>? PlayMedia { get; set; }
    public event Action<Track?>? TrackChanged;
    public event Action<Track>? PlayReported;

    public void PlayQueue(IEnumerable<Track> tracks, int startIndex = 0)
    {
        Queue = tracks.ToList();
        if (Queue.Count == 0) { CurrentIndex = -1; TrackChanged?.Invoke(null); return; }
        PlayAt(Math.Clamp(startIndex, 0, Queue.Count - 1));
    }

    public void PlaySingle(Track t) => PlayQueue(new[] { t });

    public void PlayAt(int index)
    {
        if (index < 0 || index >= Queue.Count) return;
        CurrentIndex = index;
        var track = Queue[index];
        PlayMedia?.Invoke(track);
        PlayReported?.Invoke(track);
        TrackChanged?.Invoke(track);
    }

    /// <summary>Вызывается по окончании трека.</summary>
    public void Advance(bool auto)
    {
        if (Queue.Count == 0) return;
        if (auto && Repeat == RepeatMode.One) { PlayAt(CurrentIndex); return; }
        if (CurrentIndex + 1 < Queue.Count) PlayAt(CurrentIndex + 1);
        else if (Repeat == RepeatMode.All) PlayAt(0);
        else { TrackChanged?.Invoke(Current); }
    }

    public void Back()
    {
        if (Queue.Count == 0) return;
        PlayAt(CurrentIndex > 0 ? CurrentIndex - 1 : 0);
    }

    public string RepeatLabel => Repeat switch { RepeatMode.None => "Выкл", RepeatMode.All => "Все", _ => "Один" };

    public RepeatMode CycleRepeat()
    {
        Repeat = Repeat switch { RepeatMode.None => RepeatMode.All, RepeatMode.All => RepeatMode.One, _ => RepeatMode.None };
        return Repeat;
    }

    public void ReplaceTrack(Track old, Track updated)
    {
        var idx = Queue.FindIndex(t => t.Filename == old.Filename);
        if (idx >= 0) Queue[idx] = updated;
    }
}