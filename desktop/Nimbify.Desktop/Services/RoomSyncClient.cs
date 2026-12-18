using System.IO;
using System.Net.WebSockets;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using Nimbify.Desktop.Models;

namespace Nimbify.Desktop.Services;

/// <summary>
/// Клиент комнаты. Основной канал — WebSocket <c>/ws/rooms/&lt;id&gt;</c> (сервер сам пушит снимок при
/// изменениях), резервный — опрос REST-снимка, если сокет не поднялся или оборвался.
/// </summary>
public sealed class RoomSyncClient : IDisposable
{
    private static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web);
    private static readonly TimeSpan PollInterval = TimeSpan.FromSeconds(3);
    private static readonly TimeSpan ReconnectDelay = TimeSpan.FromSeconds(5);
    private static readonly TimeSpan HeartbeatInterval = TimeSpan.FromSeconds(20);

    private readonly NimbifyApi _api;
    private CancellationTokenSource? _cts;
    private volatile bool _realtime;

    public event Action<RoomSnapshot>? SnapshotReceived;
    public event Action<string>? StatusChanged;
    public string RoomId { get; private set; } = "";
    public DateTime LastUpdateUtc { get; private set; } = DateTime.MinValue;
    /// <summary>true, пока жив WebSocket; false — идёт опрос.</summary>
    public bool RealtimeConnected => _realtime;

    public RoomSyncClient(NimbifyApi api) => _api = api;

    public void Start(string roomId)
    {
        Stop();
        RoomId = roomId;
        _cts = new CancellationTokenSource();
        StatusChanged?.Invoke("подключение…");
        var ct = _cts.Token;
        _ = Task.Run(() => SyncLoopAsync(roomId, ct), ct);
    }

    public void Stop()
    {
        _cts?.Cancel();
        _cts?.Dispose();
        _cts = null;
        _realtime = false;
        RoomId = "";
    }

    /// <summary>Серверный heartbeat: продлевает присутствие и подчищает выбывших.</summary>
    public async Task HeartbeatAsync(CancellationToken ct = default)
    {
        if (string.IsNullOrEmpty(RoomId)) return;
        try { await _api.HeartbeatAsync(RoomId, ct); } catch { }
    }

    /// <summary>WS-сеанс; пока сокет не поднят/упал — опрос REST.</summary>
    private async Task SyncLoopAsync(string roomId, CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            try
            {
                await RunSocketAsync(roomId, ct).ConfigureAwait(false);
            }
            catch (OperationCanceledException) { return; }
            catch (Exception ex)
            {
                _realtime = false;
                StatusChanged?.Invoke("🟡 опрос — WS недоступен (" + Describe(ex) + ")");
            }

            if (ct.IsCancellationRequested) return;
            await PollUntilReconnectAsync(roomId, ct).ConfigureAwait(false);
        }
    }

    private async Task RunSocketAsync(string roomId, CancellationToken ct)
    {
        using var ws = await _api.OpenRoomSocketAsync(roomId, ct).ConfigureAwait(false);
        _realtime = true;
        StatusChanged?.Invoke("🟢 синхронизировано");

        var buffer = new byte[16 * 1024];
        var pending = new MemoryStream();
        var heartbeat = SocketHeartbeatLoopAsync(ws, ct);

        try
        {
            while (ws.State == WebSocketState.Open && !ct.IsCancellationRequested)
            {
                var result = await ws.ReceiveAsync(new ArraySegment<byte>(buffer), ct).ConfigureAwait(false);
                if (result.MessageType == WebSocketMessageType.Close)
                {
                    _realtime = false;
                    StatusChanged?.Invoke("🟡 WS закрыт сервером ("
                        + (result.CloseStatusDescription ?? result.CloseStatus?.ToString() ?? "?") + ")");
                    return;
                }

                pending.Write(buffer, 0, result.Count);
                if (!result.EndOfMessage) continue;

                var payload = Encoding.UTF8.GetString(pending.GetBuffer(), 0, (int)pending.Length);
                pending.SetLength(0);
                HandleFrame(payload);
            }
        }
        finally
        {
            _realtime = false;
            ws.Abort();
            try { await heartbeat.ConfigureAwait(false); } catch { }
        }
    }

    private void HandleFrame(string payload)
    {
        RoomSyncMessage? msg;
        try { msg = JsonSerializer.Deserialize<RoomSyncMessage>(payload, Json); }
        catch (JsonException) { return; }

        switch (msg?.Type)
        {
            case "snapshot" when msg.Snapshot is not null:
                LastUpdateUtc = DateTime.UtcNow;
                StatusChanged?.Invoke("🟢 синхронизировано " + LastUpdateUtc.ToLocalTime().ToString("HH:mm:ss"));
                SnapshotReceived?.Invoke(msg.Snapshot);
                break;
            case "heartbeat_ack":
                LastUpdateUtc = DateTime.UtcNow;
                break;
            case "error":
                StatusChanged?.Invoke("WS: " + (msg.Error ?? "ошибка"));
                break;
        }
    }

    /// <summary>Heartbeat по сокету: сервер продлевает присутствие и закрывает комнату, если она исчезла.</summary>
    private static async Task SocketHeartbeatLoopAsync(ClientWebSocket ws, CancellationToken ct)
    {
        var frame = Encoding.UTF8.GetBytes("{\"type\":\"heartbeat\"}");
        while (ws.State == WebSocketState.Open && !ct.IsCancellationRequested)
        {
            try { await Task.Delay(HeartbeatInterval, ct).ConfigureAwait(false); }
            catch (OperationCanceledException) { return; }
            if (ws.State != WebSocketState.Open) return;
            try
            {
                await ws.SendAsync(new ArraySegment<byte>(frame), WebSocketMessageType.Text, true, ct).ConfigureAwait(false);
            }
            catch { return; }
        }
    }

    /// <summary>Опрос REST, пока не истечёт пауза перед следующей попыткой WS.</summary>
    private async Task PollUntilReconnectAsync(string roomId, CancellationToken ct)
    {
        var deadline = DateTime.UtcNow + ReconnectDelay;
        while (!ct.IsCancellationRequested && DateTime.UtcNow < deadline)
        {
            await PollOnceAsync(roomId, ct).ConfigureAwait(false);
            var remaining = deadline - DateTime.UtcNow;
            if (remaining <= TimeSpan.Zero) return;
            try { await Task.Delay(remaining < PollInterval ? remaining : PollInterval, ct).ConfigureAwait(false); }
            catch (OperationCanceledException) { return; }
        }
    }

    private async Task PollOnceAsync(string roomId, CancellationToken ct)
    {
        try
        {
            var snap = await _api.GetRoomAsync(roomId, ct).ConfigureAwait(false);
            LastUpdateUtc = DateTime.UtcNow;
            StatusChanged?.Invoke("🟡 опрос " + LastUpdateUtc.ToLocalTime().ToString("HH:mm:ss"));
            SnapshotReceived?.Invoke(snap);
        }
        catch (OperationCanceledException) { throw; }
        catch (Exception ex)
        {
            StatusChanged?.Invoke("нет связи: " + Describe(ex));
        }
    }

    private static string Describe(Exception ex) =>
        ex is ApiException api ? $"{api.StatusCode} {api.Message}" : ex.Message;

    public void Dispose() => Stop();

    private sealed class RoomSyncMessage
    {
        [JsonPropertyName("type")] public string? Type { get; set; }
        [JsonPropertyName("snapshot")] public RoomSnapshot? Snapshot { get; set; }
        [JsonPropertyName("error")] public string? Error { get; set; }
    }
}
