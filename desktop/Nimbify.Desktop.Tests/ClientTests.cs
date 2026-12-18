using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text.Json;
using System.Windows.Media;
using Nimbify.Desktop.Models;
using Nimbify.Desktop.Services;
using Xunit;

namespace Nimbify.Desktop.Tests;

public class TrackParsingTests
{
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);

    [Fact]
    public void Track_DeserializesCompactPayload()
    {
        const string json = """
        {
          "filename": "song.mp3",
          "title": "Song",
          "artist": "Artist",
          "album": "Album",
          "year": "2024",
          "duration": 187,
          "liked": true,
          "playCount": 3,
          "cover": "/covers/abc.jpg",
          "coverGradient": null,
          "coverInitials": null
        }
        """;

        var track = JsonSerializer.Deserialize<Track>(json, Web)!;
        track.Bind("http://host:5000");

        Assert.Equal("song.mp3", track.Filename);
        Assert.Equal("Artist — Song", track.Display);
        Assert.Equal("3:07", track.DurationText);
        Assert.True(track.Liked);
        Assert.Equal(Icons.Heart, track.HeartIcon);
        Assert.Equal("http://host:5000/music/song.mp3", track.Uri.ToString());
        Assert.Equal("http://host:5000/covers/abc.jpg", track.CoverUri!.ToString());
    }

    [Fact]
    public void Track_WithoutCover_HasNoCoverUri()
    {
        var track = new Track { Filename = "a.mp3", Title = "a", Artist = "" };
        track.Bind("http://host");
        Assert.Null(track.CoverUri);
        Assert.Equal("a", track.Display);
    }

    [Fact]
    public void RoomSnapshot_DeserializesAndComputesEffectivePosition()
    {
        const string json = """
        {
          "room": { "id": "r1", "code": "AB12", "name": "Room", "owner_username": "u",
                    "is_public": 1, "max_members": 15, "status": "active", "queue_version": 4 },
          "members": [ { "username": "u", "role": "owner", "last_seen_at": 1 } ],
          "queue": [ { "id": "q1", "track_id": "a.mp3", "position": 0, "added_by": "u" } ],
          "playback": { "state_version": 2, "status": "playing", "track_id": "a.mp3",
                        "position_ms": 1000, "started_at_ms": 0, "updated_at": 0 }
        }
        """;

        var snap = JsonSerializer.Deserialize<RoomSnapshot>(json, Web)!;

        Assert.Equal("Room", snap.Room.Name);
        Assert.Equal(4, snap.Room.QueueVersion);
        Assert.Single(snap.Members);
        Assert.Equal("★ u", snap.Members[0].Display);
        Assert.Single(snap.Queue);
        var pos = snap.Playback.EffectivePositionMs();
        Assert.True(pos > 1000);
    }
    [Fact]
    public void Conflict409_CarriesSnapshotForRetry()
    {
        const string body = """
        {
          "error": "queue_conflict",
          "queue_version": 7,
          "snapshot": {
            "room": { "id": "r1", "code": "AB12", "name": "Room", "owner_username": "u",
                      "is_public": 1, "max_members": 15, "status": "active", "queue_version": 7 },
            "members": [],
            "queue": [ { "id": "q9", "track_id": "fresh.mp3", "position": 0, "added_by": "u" } ],
            "playback": { "state_version": 1, "status": "stopped", "track_id": null,
                          "position_ms": 0, "started_at_ms": 0, "updated_at": 0 }
          }
        }
        """;

        var ex = new ApiException(409, "queue_conflict", body);

        Assert.Equal(409, ex.StatusCode);
        Assert.NotNull(ex.Snapshot);
        Assert.Equal(7, ex.Snapshot!.Room.QueueVersion);
        Assert.Equal("fresh.mp3", Assert.Single(ex.Snapshot.Queue).TrackId);
    }

    [Fact]
    public void NonConflictError_HasNoSnapshot()
    {
        var ex = new ApiException(403, "owner_required", """{"error":"owner_required"}""");
        Assert.Null(ex.Snapshot);
    }
}

public class ApiContractTests
{
    [Theory]
    [InlineData("127.0.0.1:5000", "http://127.0.0.1:5000")]
    [InlineData("http://127.0.0.1:5000/", "http://127.0.0.1:5000")]
    [InlineData("", "http://127.0.0.1:5000")]
    [InlineData("https://music.example.com/", "https://music.example.com")]
    public void Normalize_ProducesStableBaseUrl(string input, string expected)
    {
        Assert.Equal(expected, NimbifyApi.Normalize(input));
    }
}

public class RoomSocketFrameTests
{
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);

    private sealed class RoomSyncMessageDto
    {
        [System.Text.Json.Serialization.JsonPropertyName("type")] public string? Type { get; set; }
        [System.Text.Json.Serialization.JsonPropertyName("snapshot")] public RoomSnapshot? Snapshot { get; set; }
        [System.Text.Json.Serialization.JsonPropertyName("error")] public string? Error { get; set; }
    }

    [Fact]
    public void SnapshotFrame_CarriesVersionedRoomAndQueue()
    {
        const string json = """
        {"type":"snapshot","snapshot":{"room":{"id":"room_1","code":"ABC","name":"R","owner_username":"u",
          "is_public":1,"max_members":15,"status":"active","queue_version":7,"member_count":2},
          "members":[{"username":"u","role":"owner","last_seen_at":1}],
          "queue":[{"id":"q1","track_id":"a.mp3","position":0,"added_by":"u"}],
          "playback":{"state_version":3,"status":"playing","track_id":"a.mp3","position_ms":1000,
            "started_at_ms":null,"updated_at":5}}}
        """;

        var msg = JsonSerializer.Deserialize<RoomSyncMessageDto>(json, Web)!;

        Assert.Equal("snapshot", msg.Type);
        Assert.Equal(7, msg.Snapshot!.Room.QueueVersion);
        Assert.Equal(2, msg.Snapshot.Room.MemberCount);
        Assert.Equal("a.mp3", Assert.Single(msg.Snapshot.Queue).TrackId);
        Assert.Equal("owner", Assert.Single(msg.Snapshot.Members).Role);
        Assert.Equal("playing", msg.Snapshot.Playback.Status);
    }

    [Fact]
    public void HeartbeatAck_And_Error_HaveNoSnapshot()
    {
        var ack = JsonSerializer.Deserialize<RoomSyncMessageDto>("{\"type\":\"heartbeat_ack\"}", Web)!;
        Assert.Equal("heartbeat_ack", ack.Type);
        Assert.Null(ack.Snapshot);

        var err = JsonSerializer.Deserialize<RoomSyncMessageDto>("{\"type\":\"error\",\"error\":\"unsupported_event\"}", Web)!;
        Assert.Equal("unsupported_event", err.Error);
        Assert.Null(err.Snapshot);
    }
}

public class OnlineSearchParsingTests
{
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);

    [Fact]
    public void OnlineTrack_DeserializesItunesItem()
    {
        const string json = """
        {"album":"Discovery","artist":"Daft Punk",
         "cover":"https://is1-ssl.mzstatic.com/image/thumb/x/500x500bb.jpg",
         "duration":320,"external":true,"external_id":697195462,
         "preview":"https://audio-ssl.itunes.apple.com/x.m4a",
         "title":"One More Time"}
        """;

        var t = JsonSerializer.Deserialize<OnlineTrack>(json, Web)!;

        Assert.Equal("Daft Punk — One More Time", t.Display);
        Assert.Equal("5:20", t.DurationText);
        Assert.True(t.HasPreview);
        Assert.Equal(697195462, t.ExternalId);
    }

    [Fact]
    public void OnlineTrack_WithoutPreview_IsNotPlayable()
    {
        var t = JsonSerializer.Deserialize<OnlineTrack>("""{"title":"X","artist":"Y"}""", Web)!;
        Assert.False(t.HasPreview);
        Assert.Empty(t.DurationText);
    }

    [Fact]
    public void OnlineAlbum_And_Artist_MapDeezerFields()
    {
        var a = JsonSerializer.Deserialize<OnlineAlbum>(
            """{"id":13580509,"title":"Love & Hate","artist":"Michael Kiwanuka","tracks_count":10,"release_date":"2016-07-15"}""", Web)!;
        Assert.Equal("Michael Kiwanuka — Love & Hate", a.Display);
        Assert.Equal(10, a.TrackCount);

        var ar = JsonSerializer.Deserialize<OnlineArtist>("""{"id":230798675,"name":"Love & Pop"}""", Web)!;
        Assert.Equal("Love & Pop", ar.ToString());
    }
}

public class ReleasesWeekTests
{
    private static readonly JsonSerializerOptions Web = new(JsonSerializerDefaults.Web);

    [Fact]
    public void Release_DeserializesDeezerItemAndFormatsMeta()
    {
        const string json = """
        {"id":960734581,"title":"BERNARR.","artist":"Durand Bernarr","artist_id":1124585,
         "cover":"https://cdn-images.dzcdn.net/images/cover/x/1000x1000.jpg",
         "release_date":"2026-05-01","nb_tracks":12,"record_type":"album",
         "source":"deezer","external":true}
        """;

        var r = JsonSerializer.Deserialize<Release>(json, Web)!;

        Assert.Equal(960734581, r.Id);
        Assert.Equal("Durand Bernarr — BERNARR.", r.Display);
        Assert.Equal("01.05.2026 · 12 трек(ов)", r.Meta);
        Assert.Equal("D", r.Initials);
        Assert.Equal("2026-05-01", r.ReleaseDate);
        Assert.Equal(12, r.TrackCount);
    }

    [Fact]
    public void Release_SingleWithoutTrackCount_KeepsShortMeta()
    {
        const string json = """{"id":1,"title":"X","artist":"Y","release_date":"2026-12-04","record_type":"single"}""";
        var r = JsonSerializer.Deserialize<Release>(json, Web)!;
        Assert.Equal("04.12.2026 · сингл", r.Meta);
        Assert.Null(r.CoverUri);
    }

    [Fact]
    public void RoomSyncMessage_StillParsesAfterModelChanges()
    {
        const string json = """
        {"room":{"id":"r","code":"c","name":"n","owner_username":"u","is_public":0,"max_members":15,
          "status":"active","queue_version":1,"member_count":1},"members":[],"queue":[],"playback":{}}
        """;
        var snap = JsonSerializer.Deserialize<RoomSnapshot>(json, Web)!;
        Assert.Equal("r", snap.Room.Id);
        Assert.Equal(1, snap.Room.QueueVersion);
    }
}

public class ThemeAndSettingsTests
{
    [Theory]
    [InlineData("#6C5CE7", true)]
    [InlineData("6C5CE7", true)]
    [InlineData("#00B3A4", true)]
    [InlineData("", false)]
    [InlineData("не-цвет", false)]
    [InlineData(null, false)]
    public void TryParse_AcceptsHexWithAndWithoutHash(string? input, bool expected)
    {
        Assert.Equal(expected, ThemePalette.TryParse(input, out _));
    }

    [Fact]
    public void Presets_AreValidAndUnique()
    {
        Assert.NotEmpty(ThemePalette.Presets);
        Assert.All(ThemePalette.Presets, p => Assert.True(ThemePalette.TryParse(p.Hex, out _)));
        Assert.Equal(ThemePalette.Presets.Length, ThemePalette.Presets.Select(p => p.Hex.ToLowerInvariant()).Distinct().Count());
        Assert.Equal(ThemePalette.Presets.Length, ThemePalette.Presets.Select(p => p.Name).Distinct().Count());
    }

    [Fact]
    public void HexForPreset_RoundTripsAndFallsBackToDefault()
    {
        var hex = ThemePalette.HexForPreset(ThemePalette.Presets[2].Name);
        Assert.Equal(ThemePalette.Presets[2].Hex, hex);
        Assert.Equal(ThemePalette.Presets[2].Name, ThemePalette.Name(hex));
        Assert.Equal(ThemePalette.DefaultAccent, ThemePalette.HexForPreset("нет-такого"));
        Assert.Equal("Свой цвет", ThemePalette.Name("#123456"));
    }

    // === контраст (better-colors / WCAG 2.x) ===

    [Fact]
    public void Contrast_SameColor_IsOne()
    {
        Assert.Equal(1.0, ThemePalette.Contrast(Colors.White, Colors.White), 3);
        Assert.Equal(1.0, ThemePalette.Contrast(Colors.Black, Colors.Black), 3);
    }

    [Fact]
    public void Contrast_BlackOnWhite_IsTwentyOne()
    {
        Assert.Equal(21.0, ThemePalette.Contrast(Colors.Black, Colors.White), 1);
    }

    [Fact]
    public void Contrast_BodyTextOnDarkSurface_PassesAa()
    {
        // Text #EDF1F7 на Bg #0B0E14 — основной цвет текста в приложении.
        Assert.True(ThemePalette.TryParse("#0B0E14", out var bg));
        Assert.True(ThemePalette.TryParse("#EDF1F7", out var text));
        Assert.True(ThemePalette.Contrast(bg, text) >= 4.5);

        // MutedBrush #98A3B5 — вторичный текст, тоже ≥ 4.5:1.
        Assert.True(ThemePalette.TryParse("#98A3B5", out var muted));
        Assert.True(ThemePalette.Contrast(bg, muted) >= 4.5);
    }

    [Fact]
    public void Contrast_SeparatorIsNotText()
    {
        // Line #242B38 — разделитель. Он не должен случайно использоваться как текст:
        // контраст намеренно низкий, и это защищённое правилом «токен = роль».
        Assert.True(ThemePalette.TryParse("#242B38", out var line));
        Assert.True(ThemePalette.TryParse("#0B0E14", out var bg));
        Assert.True(ThemePalette.Contrast(bg, line) < 3.0);
    }

    [Fact]
    public void TextOn_PicksReadableForegroundForEveryPreset()
    {
        foreach (var preset in ThemePalette.Presets)
        {
            Assert.True(ThemePalette.TryParse(preset.Hex, out var accent));
            var on = ThemePalette.TextOn(accent);
            // Текст на заливке обязан читаться: минимум 4.5:1 (WCAG 1.4.3 AA).
            Assert.True(ThemePalette.Contrast(accent, on) >= 4.5, $"{preset.Name}: {ThemePalette.Contrast(accent, on):F2}");
        }
    }

    [Fact]
    public void TextOn_ContrastsWithDefaultAccent()
    {
        // Дефолтный акцент — светлый лайм, поэтому текст на нём должен быть тёмным.
        // Проверяем не конкретный цвет, а требование: читаемый контраст.
        Assert.True(ThemePalette.TryParse(ThemePalette.DefaultAccent, out var accent));
        var onAccent = ThemePalette.TextOn(accent);
        Assert.True(ThemePalette.Contrast(accent, onAccent) >= 4.5,
            $"Контраст текста на акценте ниже 4.5: {ThemePalette.Contrast(accent, onAccent):F2}");
    }

    [Fact]
    public void ToHex_IsUpperCaseSixDigits()
    {
        Assert.True(ThemePalette.TryParse("#6c5ce7", out var c));
        Assert.Equal("#6C5CE7", ThemePalette.ToHex(c));
    }

    [Fact]
    public void Lighten_MovesTowardsWhiteAndClamps()
    {
        Assert.True(ThemePalette.TryParse("#000000", out var black));
        var soft = ThemePalette.Lighten(black);
        Assert.True(soft.R > 0 && soft.R < 255);

        Assert.True(ThemePalette.TryParse("#FFFFFF", out var white));
        var lifted = ThemePalette.Lighten(white);
        Assert.Equal(255, lifted.R);
        Assert.Equal(255, lifted.G);
        Assert.Equal(255, lifted.B);
    }

    [Fact]
    public void Settings_DefaultAccentIsValidAndLastViewIsHome()
    {
        var s = new AppSettings();
        Assert.Equal(ThemePalette.DefaultAccent, s.AccentColor);
        Assert.Equal("home", s.LastView);
        Assert.True(ThemePalette.TryParse(s.AccentColor, out _));
        Assert.True(double.IsNaN(s.WindowLeft) && double.IsNaN(s.WindowTop));
    }
}

public class M3uImportParsingTests
{
    [Fact]
    public void ImportResult_ReadsServerSummary()
    {
        using var doc = JsonDocument.Parse("""
        {"message":"Импортировано 12 треков (8 из библиотеки, 4 внешние)","playlist_id":"m3u123",
         "tracks":12,"local":8,"external":4}
        """);
        var root = doc.RootElement;
        Assert.Equal(12, root.GetProperty("tracks").GetInt32());
        Assert.Equal("m3u123", root.GetProperty("playlist_id").GetString());
        Assert.Equal(8, root.GetProperty("local").GetInt32());
        Assert.Equal(4, root.GetProperty("external").GetInt32());
    }

    [Fact]
    public void CyrillicFilename_KeepsExtensionAndDisplay()
    {
        var t = new Track { Filename = "Кино - Группа крови.mp3", Title = "Группа крови", Artist = "Кино" };
        Assert.Equal(".mp3", Path.GetExtension(t.Filename));
        Assert.Equal("Кино — Группа крови", t.Display);
    }
}

public class PlaybackServiceTestsRestored
{
    private static Track T(string name) => new() { Filename = name, Title = name, BaseUrl = "http://host" };

    [Fact]
    public void PlayQueue_ReportsFirstTrackAndAdvances()
    {
        var service = new PlaybackService { Repeat = RepeatMode.None };
        var played = new List<string>();
        service.PlayMedia = t => played.Add(t.Filename);
        service.PlayQueue(new[] { T("a"), T("b"), T("c") });

        Assert.Equal("a", service.Current!.Filename);
        service.Advance(auto: false);
        Assert.Equal("b", service.Current!.Filename);
        service.Advance(auto: false);
        Assert.Equal("c", service.Current!.Filename);
        Assert.Equal(3, played.Count);
    }

    [Fact]
    public void RepeatOne_ReplaysSameTrack()
    {
        var service = new PlaybackService { Repeat = RepeatMode.One };
        var calls = 0;
        service.PlayMedia = _ => calls++;
        service.PlayQueue(new[] { T("a"), T("b") });
        service.Advance(auto: true);
        Assert.Equal("a", service.Current!.Filename);
        Assert.Equal(2, calls);
    }

    [Fact]
    public void RepeatAll_WrapsAround()
    {
        var service = new PlaybackService { Repeat = RepeatMode.All };
        service.PlayMedia = _ => { };
        service.PlayQueue(new[] { T("a"), T("b") });
        service.Advance(auto: true);
        service.Advance(auto: true);
        Assert.Equal("a", service.Current!.Filename);
    }

    [Fact]
    public void CycleRepeat_GoesAllToOneToNone()
    {
        var service = new PlaybackService { Repeat = RepeatMode.All };
        Assert.Equal(RepeatMode.One, service.CycleRepeat());
        Assert.Equal(RepeatMode.None, service.CycleRepeat());
        Assert.Equal(RepeatMode.All, service.CycleRepeat());
    }
}