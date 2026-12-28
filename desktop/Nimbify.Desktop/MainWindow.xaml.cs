using System.Collections.ObjectModel;
using System.Globalization;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;
using Microsoft.Win32;
using Nimbify.Desktop.Models;
using Nimbify.Desktop.Services;

namespace Nimbify.Desktop;

public partial class MainWindow : Window
{
    private readonly AppSettings _settings;
    private readonly NimbifyApi _api;
    private readonly MediaCache _media;
    private GlassLevel _glassLevel;
    private System.Windows.Media.Animation.DoubleAnimation? _vinylAnimation;
    private readonly MediaPlayer _player = new();
    private readonly PlaybackService _playback = new();
    private readonly CoverLoader _covers;
    private readonly ObservableCollection<Track> _library = new();
    private readonly ObservableCollection<Track> _filtered = new();
    private readonly ObservableCollection<Track> _favorites = new();
    private readonly ObservableCollection<Track> _history = new();
    private readonly ObservableCollection<PlaylistDto> _playlists = new();
    private readonly ObservableCollection<Track> _playlistTracks = new();
    private readonly List<RoomInfo> _allRooms = new();
    private readonly ObservableCollection<RoomInfo> _roomsView = new();
    private readonly ObservableCollection<QueueItem> _roomQueue = new();
    private readonly ObservableCollection<RoomMember> _roomMembers = new();
    private readonly ObservableCollection<Release> _releases = new();
    private readonly ObservableCollection<OnlineTrack> _onlineTracks = new();
    private readonly ObservableCollection<OnlineAlbum> _onlineAlbums = new();
    private readonly MediaPlayer _onlinePlayer = new() { Volume = 0.9 };
    private string _lastOnlineQuery = "";
    private readonly DispatcherTimer _ticker;
    private readonly DispatcherTimer _roomTicker;

    private RoomSyncClient? _roomSync;
    private RoomSnapshot? _roomSnapshot;
    private string? _pendingQueueAdd;
    private string? _pendingQueueRemove;
    private PlaylistDto? _selectedPlaylist;
    private string _currentView = "home";
    private bool _loggedIn;
    private bool _paused = true;
    private bool _seeking;
    private bool _restoringWindow;
    private string _accentHex = ThemePalette.DefaultAccent;
    private string _currentUsername = "";

    public MainWindow()
    {
        InitializeComponent();
        _settings = AppSettings.Load();
        _api = new NimbifyApi(_settings.ServerUrl);
        _media = new MediaCache(_api.Http);
        // Обложки тоже отдаются только по сессии — тот же HttpClient, что и у API.
        _covers = new CoverLoader(_api.Http);
        RestoreWindowAndTheme();

        TrackList.ItemsSource = _filtered;
        OnlineTracks.ItemsSource = _onlineTracks;
        OnlineAlbums.ItemsSource = _onlineAlbums;
        ReleaseList.ItemsSource = _releases;
        RecentList.ItemsSource = _history;
        FavoriteList.ItemsSource = _favorites;
        PlaylistList.ItemsSource = _playlists;
        PlaylistTracks.ItemsSource = _playlistTracks;
        HistoryList.ItemsSource = _history;
        RoomList.ItemsSource = _roomsView;
        RoomQueue.ItemsSource = _roomQueue;
        RoomMembers.ItemsSource = _roomMembers;

        // Пустые состояния реагируют на состав коллекций, а не на ручные вызовы:
        // так подсказка не может разойтись с реальным содержимым.
        _history.CollectionChanged += (_, _) => UpdateEmptyStates();
        _releases.CollectionChanged += (_, _) => UpdateEmptyStates();
        _favorites.CollectionChanged += (_, _) => UpdateEmptyStates();
        UpdateEmptyStates();

        VolumeSlider.Value = _settings.Volume;
        _player.Volume = _settings.Volume;

        _player.MediaEnded += (_, _) => _playback.Advance(auto: true);
        _player.MediaFailed += (_, e) => SetStatus("Ошибка воспроизведения: " + (e.ErrorException?.Message ?? "неизвестно"));
        _player.MediaOpened += (_, _) =>
        {
            var d = _player.NaturalDuration.HasTimeSpan ? _player.NaturalDuration.TimeSpan : TimeSpan.Zero;
            DurationText.Text = d.ToString(@"m\:ss");
            PositionSlider.Maximum = Math.Max(1, d.TotalSeconds);
        };

        _playback.PlayMedia = track =>
        {
            // Плееру нужен локальный файл: /music закрыт сессией, а MediaPlayer не носит cookie.
            _ = OpenTrackAsync(track);
            NowTitle.Text = track.Title;
            NowArtist.Text = track.Artist;
            TransportTitle.Text = track.Title;
            TransportArtist.Text = track.Artist;
            UpdateNowPlayingCover(track);
            UpdatePlayPauseButton();
            UpdateVinylSpin();
            UpdateTransportVisibility();
        };
        _playback.PlayReported += track => _ = ReportPlayAsync(track);
        _playback.TrackChanged += _ => { UpdatePlayPauseButton(); UpdateVinylSpin(); };

        _ticker = new DispatcherTimer(TimeSpan.FromMilliseconds(400), DispatcherPriority.Normal, (_, _) => OnTick(), Dispatcher);
        _ticker.Start();

        _roomTicker = new DispatcherTimer(TimeSpan.FromSeconds(20), DispatcherPriority.Normal, (_, _) => SendHeartbeat(), Dispatcher);
        _roomTicker.Start();

        Loaded += async (_, _) => await BootAsync();

        // Настоящее размытие подложки: пока окно рисует прозрачный фон, DWM показывает
        // рабочий стол за панелями стекла. Без этого вызова панели были бы просто
        // полупрозрачными — «стекло» стало бы имитацией.
        SourceInitialized += (_, _) =>
        {
            var hwnd = new System.Windows.Interop.WindowInteropHelper(this).Handle;
            _glassLevel = GlassBackdrop.Enable(hwnd);

            // Ключевой шаг без которого акрила не видно: WPF-композитор заливает
            // свою поверхность НЕПРОЗРАЧНЫМ цветом (по умолчанию чёрным), и это
            // перекрывает стекло DWM. Прозрачный BackgroundColor композиции
            // открывает акрил под контентом.
            if (PresentationSource.FromVisual(this) is System.Windows.Interop.HwndSource source
                && source.CompositionTarget is not null)
            {
                source.CompositionTarget.BackgroundColor = System.Windows.Media.Colors.Transparent;
            }

            // Диагностика уровня: «стекло не включилось» иначе неотличимо от тёмной темы.
            StatusBarVersion.ToolTip = $"Стекло: {_glassLevel}";
            System.Diagnostics.Debug.WriteLine($"glass level = {_glassLevel}");
        };
        LocationChanged += (_, _) => SaveWindowState();
        SizeChanged += (_, _) => SaveWindowState();
        Closed += (_, _) => { SaveWindowState(); _roomSync?.Stop(); _player.Close(); _onlinePlayer.Close(); };
    }

    // ================= boot / auth =================

    /// <summary>Восстанавливает геометрию окна и акцент из настроек.</summary>
    private void RestoreWindowAndTheme()
    {
        _restoringWindow = true;
        try
        {
            _accentHex = ThemePalette.ToHex(ThemePalette.Apply(_settings.AccentColor));
            AccentPicker.ItemsSource = ThemePalette.PresetNames.Select(AccentSwatch.From).ToList();
            foreach (var item in AccentPicker.Items.OfType<AccentSwatch>())
                item.IsCurrent = string.Equals(item.Hex, _accentHex, StringComparison.OrdinalIgnoreCase);

            var area = SystemParameters.WorkArea;
            var w = Math.Clamp(_settings.WindowWidth, MinWidth, area.Width);
            var h = Math.Clamp(_settings.WindowHeight, MinHeight, area.Height);
            Width = w; Height = h;
            if (!double.IsNaN(_settings.WindowLeft) && !double.IsNaN(_settings.WindowTop))
            {
                var left = Math.Clamp(_settings.WindowLeft, area.Left, Math.Max(area.Left, area.Right - w));
                var top = Math.Clamp(_settings.WindowTop, area.Top, Math.Max(area.Top, area.Bottom - h));
                WindowStartupLocation = WindowStartupLocation.Manual;
                Left = left; Top = top;
            }
            if (_settings.WindowMaximized)
                WindowState = WindowState.Maximized;
        }
        finally { _restoringWindow = false; }
    }

    private void SaveWindowState()
    {
        if (_restoringWindow) return;
        try
        {
            _settings.WindowMaximized = WindowState == WindowState.Maximized;
            var bounds = WindowState == WindowState.Normal ? new Rect(Left, Top, Width, Height) : RestoreBounds;
            if (bounds.Width > 0 && bounds.Height > 0)
            {
                _settings.WindowWidth = bounds.Width;
                _settings.WindowHeight = bounds.Height;
                _settings.WindowLeft = bounds.X;
                _settings.WindowTop = bounds.Y;
            }
            _settings.AccentColor = _accentHex;
            _settings.Save();
        }
        catch { }
    }

    /// <summary>Перетаскивание окна за верхнюю ленту: окно без системной рамки.</summary>
    private void TitleBar_MouseLeftButtonDown(object sender, System.Windows.Input.MouseButtonEventArgs e)
    {
        if (e.ClickCount == 2) { MaximizeWindow_Click(sender, e); return; }
        try { DragMove(); } catch { /* отпустили кнопку до начала перетаскивания */ }
    }

    private void MinimizeWindow_Click(object sender, RoutedEventArgs e) => WindowState = WindowState.Minimized;

    private void MaximizeWindow_Click(object sender, RoutedEventArgs e) =>
        WindowState = WindowState == WindowState.Maximized ? WindowState.Normal : WindowState.Maximized;

    private void CloseWindow_Click(object sender, RoutedEventArgs e) => Close();

    /// <summary>Выбор акцентного цвета одним нажатием по образцу.</summary>
    private void AccentSwatch_Click(object sender, RoutedEventArgs e)
    {
        if (_restoringWindow || sender is not Button b || b.Tag is not string hex) return;
        _accentHex = ThemePalette.ToHex(ThemePalette.Apply(hex));
        _settings.AccentColor = _accentHex;
        _settings.Save();
        // Обновляем кольцо выбора: ItemsControl не перерисовывает контейнеры сам.
        foreach (var item in AccentPicker.Items.OfType<AccentSwatch>())
            item.IsCurrent = string.Equals(item.Hex, _accentHex, StringComparison.OrdinalIgnoreCase);
        SetStatus("Акцентный цвет: " + ThemePalette.Name(_accentHex));
    }

    private async Task BootAsync()
    {
        SetStatus("Подключение к Nimbify …");
        try
        {
            var user = await _api.MeAsync();
            if (user is not null) { ApplyUser(user); await AfterLoginAsync(); }
            else ShowAuth(null);
        }
        catch (Exception ex)
        {
            ShowAuth("Не удалось связаться с сервером: " + ex.Message + "\nПроверьте адрес и что Flask/Gunicorn запущен.");
        }
    }

    private void ApplyUser(CurrentUser user)
    {
        _loggedIn = true;
        _currentUsername = user.Username;
        UserLabel.Text = user.Username;
        AuthButton.Visibility = Visibility.Collapsed;
        LogoutButton.Visibility = Visibility.Visible;
        AccountName.Text = user.Username;
        AccountRole.Text = "Роль: " + user.Role;
        HomeTitle.Text = "Привет, " + user.Username + "!";
        // Возвращаем рабочую оболочку после входа.
        NavPanel.Visibility = Visibility.Visible;
        TransportPanel.Visibility = Visibility.Visible;
        AuthError.Text = "";
    }

    private async Task AfterLoginAsync()
    {
        var last = _settings.LastView;
        ShowView(string.IsNullOrEmpty(last) ? "home" : last);
        // Статус «Подключение…» не должен висеть после успешного входа:
        // строка обратной связи всегда отражает последнее завершённое действие.
        SetStatus("Готово");
        await ReloadLibraryAsync();
        await ReloadPlaylistsAsync();
    }

    private void ShowAuth(string? error)
    {
        _loggedIn = false;
        ViewAuth.Visibility = Visibility.Visible;
        ViewHome.Visibility = ViewLibrary.Visibility = ViewFavorites.Visibility =
            ViewPlaylists.Visibility = ViewRooms.Visibility = ViewAccount.Visibility = Visibility.Collapsed;
        UserLabel.Text = "Гость";
        AuthButton.Visibility = Visibility.Collapsed;
        LogoutButton.Visibility = Visibility.Collapsed;
        // На экране входа рельс и пульт не имеют смысла: убираем мёртвые зоны,
        // остаётся одна стеклянная карточка с единственным действием.
        NavPanel.Visibility = Visibility.Collapsed;
        TransportPanel.Visibility = Visibility.Collapsed;
        AuthError.Text = error ?? "";
    }

    private void AuthButton_Click(object sender, RoutedEventArgs e) => ShowAuth(null);

    private async void Login_Click(object sender, RoutedEventArgs e) => await DoAuthAsync(register: false);
    private async void Register_Click(object sender, RoutedEventArgs e) => await DoAuthAsync(register: true);

    private void LoginPass_KeyDown(object sender, System.Windows.Input.KeyEventArgs e)
    {
        if (e.Key == System.Windows.Input.Key.Enter) _ = DoAuthAsync(false);
    }

    private async Task DoAuthAsync(bool register)
    {
        var name = LoginUser.Text.Trim();
        var pass = LoginPass.Password;
        if (name.Length == 0 || pass.Length == 0) { AuthError.Text = "Введите имя и пароль"; return; }
        LoginButton.IsEnabled = RegisterButton.IsEnabled = false;
        AuthError.Text = "";
        try
        {
            var user = register ? await _api.RegisterAsync(name, pass) : await _api.LoginAsync(name, pass);
            ApplyUser(user);
            LoginPass.Password = "";
            await AfterLoginAsync();
        }
        catch (Exception ex) { AuthError.Text = ex.Message; }
        finally { LoginButton.IsEnabled = RegisterButton.IsEnabled = true; }
    }

    private async void LogoutButton_Click(object sender, RoutedEventArgs e)
    {
        try { await _api.LogoutAsync(); } catch { }
        _roomSync?.Stop(); _roomSync = null; _roomSnapshot = null;
        LeaveRoomUiSilently();
        _library.Clear(); _filtered.Clear(); _favorites.Clear(); _history.Clear(); _playlists.Clear(); _playlistTracks.Clear();
        StatTracks.Text = StatLiked.Text = StatPlaylists.Text = "—";
        ShowAuth("Вы вышли из аккаунта.");
    }

    private void Reconnect_Click(object sender, RoutedEventArgs e) => ReconnectToSavedServer();

    /// <summary>
    /// Переподключение без выбора адреса: адрес берётся из настроек,
    /// пользователь не должен видеть и редактировать endpoint сервера.
    /// </summary>
    private void ReconnectToSavedServer()
    {
        _api.Rebind(_settings.ServerUrl);
        _ = BootAsync();
    }

    // ================= navigation =================

    private void Nav_Click(object sender, RoutedEventArgs e)
    {
        if (sender is Button b && b.Tag is string code && !string.IsNullOrEmpty(code))
            ShowView(code);
    }

    private void ShowView(string view)
    {
        _currentView = view;
        if (!_loggedIn && view != "auth") { ShowAuth(AuthError.Text); return; }

        ViewAuth.Visibility = view == "auth" ? Visibility.Visible : Visibility.Collapsed;
        ViewHome.Visibility = view == "home" ? Visibility.Visible : Visibility.Collapsed;
        ViewLibrary.Visibility = view == "library" ? Visibility.Visible : Visibility.Collapsed;
        ViewFavorites.Visibility = view == "favorites" ? Visibility.Visible : Visibility.Collapsed;
        ViewPlaylists.Visibility = view == "playlists" ? Visibility.Visible : Visibility.Collapsed;
        ViewRooms.Visibility = view == "rooms" ? Visibility.Visible : Visibility.Collapsed;
        ViewAccount.Visibility = view == "account" ? Visibility.Visible : Visibility.Collapsed;
        // «Войти» нужно только гостю; вошедшему показываем «Выйти» (одно действие).
        AuthButton.Visibility = _loggedIn ? Visibility.Collapsed : Visibility.Visible;
        LogoutButton.Visibility = _loggedIn ? Visibility.Visible : Visibility.Collapsed;
        if (_settings.ServerUrl != _api.BaseUrl) { _settings.ServerUrl = _api.BaseUrl; _settings.Save(); }

        HighlightNav(view);
        if (_loggedIn && _settings.LastView != view) { _settings.LastView = view; _settings.Save(); }
        if (view == "home") _ = LoadReleasesAsync();
        if (view == "favorites") ApplyFavoritesFilter();
        if (view == "library") RefreshFiltered();
        if (view == "playlists") _ = ReloadPlaylistsAsync();
        if (view == "rooms") _ = RefreshRoomsListAsync();
        RenumberVisibleList(view);
    }

    /// <summary>
    /// Номер строки — часть показа, а не свойство трека: один и тот же объект
    /// виден и в «Медиатеке», и в «Истории», и в избранном. Поэтому номера
    /// пересчитываются в момент, когда раздел становится видимым, — иначе
    /// список получал номера из чужой последовательности (в медиатеке
    /// появлялись 01, 11, 12, 08… — остатки от нумерации истории).
    /// </summary>
    private void RenumberVisibleList(string view)
    {
        switch (view)
        {
            case "library": NumberRows(_filtered); break;
            case "favorites": NumberRows(_favorites); break;
            case "playlists": NumberRows(_playlistTracks); break;
            case "home": NumberRows(_history); break;   // «Слушали недавно» и «История»
        }
    }

    /// <summary>Проставляет номера строк для гуттера полотна по порядку списка.</summary>
    private static void NumberRows(IEnumerable<Track> rows)
    {
        var i = 0;
        foreach (var t in rows) t.RowNumber = (++i).ToString("00");
    }

    private void HighlightNav(string view)
    {
        // Активный сектор определяется присоединённым свойством NavState.IsActive:
        // стиль NavButton сам заливает его акцентом. Tag хранит код раздела и не меняется.
        var map = new Dictionary<string, Button>
        {
            ["home"] = NavHome, ["library"] = NavLibrary, ["favorites"] = NavFavorites,
            ["playlists"] = NavPlaylists, ["rooms"] = NavRooms, ["account"] = NavAccount
        };
        foreach (var kv in map)
            NavState.SetIsActive(kv.Value, kv.Key == view);
    }

    /// <summary>
    /// Показывает подсказку только там, где список действительно пуст.
    /// Правило better-layout: пустая область без объяснения читается как поломка.
    /// </summary>
    private void UpdateEmptyStates()
    {
        if (ReleaseEmpty is not null) ReleaseEmpty.Visibility = _releases.Count == 0 ? Visibility.Visible : Visibility.Collapsed;
        // Секция «Новинки» существует только когда есть что показать: пустой блок
        // раньше занимал четверть экрана и выдавливал «Слушали недавно» вниз.
        if (ReleaseHost is not null)
        {
            ReleaseHost.Visibility = _releases.Count == 0 ? Visibility.Collapsed : Visibility.Visible;
            ReleaseHost.Height = _releases.Count == 0 ? 0 : 190;
        }
        // Высота секции «Новинки» следует за содержимым: пустой блок не должен
        // занимать треть экрана и выдавливать «Слушали недавно» из видимой области.
        if (ReleaseHost is not null) ReleaseHost.Height = _releases.Count == 0 ? 84 : 152;
        if (RecentEmpty is not null) RecentEmpty.Visibility = _history.Count == 0 ? Visibility.Visible : Visibility.Collapsed;
        if (HistoryEmpty is not null) HistoryEmpty.Visibility = _history.Count == 0 ? Visibility.Visible : Visibility.Collapsed;
        if (FavoriteEmpty is not null) FavoriteEmpty.Visibility = _favorites.Count == 0 ? Visibility.Visible : Visibility.Collapsed;
    }

    private void SetStatus(string text)
    {
        // Единая строка обратной связи внизу окна: пользователь видит результат
        // действия из любого раздела, а не только из «Моей музыки»/«Аккаунта».
        StatusBarText.Text = text;
        LibraryStatus.Text = text;
        AccountMessage.Text = text;
    }

    // ================= library =================

    private async void RefreshLibrary_Click(object sender, RoutedEventArgs e) => await ReloadLibraryAsync();

    private async Task ReloadLibraryAsync()
    {
        try
        {
            LibraryStatus.Text = "Загрузка медиатеки…";
            var data = await _api.DashboardAsync();
            _library.Clear();
            foreach (var t in data.Tracks) _library.Add(t);
            _playlists.Clear();
            foreach (var p in data.Playlists) _playlists.Add(p);
            RefreshFiltered();
            ApplyFavoritesFilter();
            RebuildHistory();
            StatTracks.Text = _library.Count.ToString();
            StatLiked.Text = _library.Count(t => t.Liked).ToString();
            StatPlaylists.Text = _playlists.Count.ToString();
            RoomTrackPicker.ItemsSource = _library;
            _ = LoadCoversAsync(_library);
            LibraryStatus.Text = _library.Count == 0
                ? "Медиатека пуста — загрузите треки на сервер (кнопка «Загрузить»)."
                : "Треков: " + _library.Count;
        }
        catch (Exception ex) { SetStatus("Ошибка загрузки: " + ex.Message); }
    }

    private void SearchBox_TextChanged(object sender, TextChangedEventArgs e) => RefreshFiltered();

    /// <summary>Подгружает обложки пачкой в фоне, не блокируя UI.</summary>
    private Task LoadCoversAsync(IEnumerable<Track> tracks)
    {
        // Раньше здесь был .Take(80): сортировка по алфавиту ставила треки с
        // внешними обложками (iTunes / Deezer CDN) за сотую позицию, и они
        // никогда не доходили до загрузки — в каталоге оставался серый круг
        // с буквами, хотя в плеере обложка появлялась (там она грузится
        // отдельно). Теперь берём все, у кого ещё нет картинки, а загрузчик
        // сам ограничивает параллельность (SemaphoreSlim 4).
        var pending = tracks.Where(t => t.CoverImage is null && t.CoverUri is not null).ToList();
        if (pending.Count == 0) return Task.CompletedTask;
        return Task.Run(() =>
        {
            foreach (var track in pending)
            {
                var trackRef = track;
                _covers.GetOrStart(trackRef.CoverUri,
                    img => { if (img is not null) Dispatcher.InvokeAsync(() => trackRef.CoverImage = img); });
            }
        });
    }

    private void UpdateNowPlayingCover(Track track)
    {
        var cached = _covers.Cached(track.CoverUri?.ToString());
        ApplyVinylCover(cached);
        if (cached is null && track.CoverUri is not null)
            _covers.GetOrStart(track.CoverUri, img => Dispatcher.InvokeAsync(() => ApplyVinylCover(img)));

        // Герой на полотне: крупная обложка показывается сразу из кэша,
        // иначе догружается в фоне. Пустой герой выглядит как поломка вёрстки.
        if (HeroCover is not null)
        {
            HeroCover.ImageSource = cached;
            if (cached is null && track.CoverUri is not null)
                _covers.GetOrStart(track.CoverUri, img => Dispatcher.InvokeAsync(() =>
                {
                    if (HeroCover is not null) HeroCover.ImageSource = img;
                }));
        }
    }

    /// <summary>
    /// Обложка ложится в центр пластинки. Пока картинки нет — показывает заглушку,
    /// чтобы сцена не выглядела пустой (пустой круг читается как поломка).
    /// </summary>
    private void ApplyVinylCover(System.Windows.Media.ImageSource? image)
    {
        if (VinylCover is null) return;
        VinylCover.Source = image;
        var hasCover = image is not null;
        VinylLabel.Visibility = hasCover ? System.Windows.Visibility.Collapsed : System.Windows.Visibility.Visible;
        VinylGlyph.Visibility = hasCover ? System.Windows.Visibility.Collapsed : System.Windows.Visibility.Visible;

        // Обложка теперь красит всё окно: берём её доминирующий цвет и подставляем
        // в радиальный градиент поверхности. Это и делает плеер продолжением альбома.
        ApplySurfaceTint(PaletteExtractor.FromImage(image));
    }

    /// <summary>
    /// Перекрашивает полотно под обложку. Цвет живёт только в верхней трети
    /// и гаснет книзу: заливка на всё окно превращала интерфейс в цветное пятно
    /// и убивала контраст текста.
    /// </summary>
    private void ApplySurfaceTint(System.Windows.Media.Color? color)
    {
        if (TintGlow is null) return;

        if (color is null)
        {
            // Ничего не играет — полотно нейтральное.
            TintGlow.Opacity = 0;
            return;
        }

        Application.Current.Resources["TintTop"] = color.Value;
        TintGlow.Opacity = 0.42;
    }

    /// <summary>Скрывает плавающий объект трека, когда играть нечего.</summary>
    private void UpdateTransportVisibility()
    {
        if (TransportPanel is null) return;
        var hasTrack = _playback.Current is not null;
        TransportPanel.Visibility = hasTrack ? Visibility.Visible : Visibility.Collapsed;

        // Винил без трека — пустое кольцо, которое читается как «сломалось».
        // Пока играть нечего, в объекте живёт глиф-подсказка, а не пустота.
        if (VinylGlyph is not null)
            VinylGlyph.Visibility = _playback.Current?.CoverUri is null ? Visibility.Visible : Visibility.Collapsed;
    }

    /// <summary>Новинки недели: тянем один раз при входе на главную (сервер кэширует ответ на 15 минут).</summary>
    private async Task LoadReleasesAsync()
    {
        if (_releases.Count > 0) return;
        try
        {
            ReleaseStatus.Text = "Загружаем новинки…";
            var week = await _api.ReleasesWeekAsync();
            var items = week.ThisWeek.Count > 0 ? week.ThisWeek : week.Recent;
            foreach (var r in items) _releases.Add(r);
            ReleaseStatus.Text = _releases.Count == 0
                ? (week.Unavailable ? "Каталог недоступен — попробуйте позже." : "За эту неделю релизов не найдено.")
                : (week.ThisWeek.Count > 0
                    ? $"За 7 дней: {_releases.Count} (начиная с {PrettyDate(week.WeekAgo)})"
                    : $"На этой неделе пусто — показываем последние {_releases.Count} за месяц");
            _ = LoadReleaseCoversAsync(items);
        }
        catch (ApiException ex) { ReleaseStatus.Text = "Новинки: " + ex.Message; }
        catch (Exception ex) { ReleaseStatus.Text = "Новинки недоступны: " + ex.Message; }
    }

    private Task LoadReleaseCoversAsync(IEnumerable<Release> releases)
    {
        var pending = releases.Where(r => r.CoverUri is not null).ToList();
        if (pending.Count == 0) return Task.CompletedTask;
        return Task.Run(() =>
        {
            foreach (var r in pending)
            {
                var item = r;
                _covers.GetOrStartUrl(item.Cover, img => { if (img is not null) Dispatcher.InvokeAsync(() => item.CoverImage = img); });
            }
        });
    }

    private static string PrettyDate(string iso) =>
        DateTime.TryParse(iso, CultureInfo.InvariantCulture, DateTimeStyles.None, out var d)
            ? d.ToString("dd.MM") : iso;

    // ================= online search =================

    private async void OnlineSearch_Click(object sender, RoutedEventArgs e)
    {
        var query = (SearchBox.Text ?? "").Trim();
        if (query.Length == 0) { SetStatus("Введите запрос для поиска в сети."); return; }
        OnlinePanel.Visibility = Visibility.Visible;
        OnlineStatus.Text = "Ищем «" + query + "» во внешнем каталоге…";
        _onlineTracks.Clear();
        _onlineAlbums.Clear();
        _lastOnlineQuery = query;
        try
        {
            var tracksTask = _api.SearchOnlineAsync(query, 25);
            var allTask = _api.SearchAllAsync(query);
            await Task.WhenAll(tracksTask, allTask);
            var tracks = tracksTask.Result;
            var all = allTask.Result;

            foreach (var t in tracks) _onlineTracks.Add(t);
            var albumIds = all.Albums.Select(a => a.Id).ToHashSet();
            foreach (var a in all.Albums.Where(a => albumIds.Remove(a.Id))) _onlineAlbums.Add(a);

            OnlineAlbums.Visibility = _onlineAlbums.Count == 0 ? Visibility.Collapsed : Visibility.Visible;
            OnlineStatus.Text = _onlineTracks.Count == 0 && _onlineAlbums.Count == 0
                ? "Ничего не найдено."
                : $"Треки: {_onlineTracks.Count} · альбомы: {_onlineAlbums.Count} · двойной клик — предпрослушивание";
            LoadOnlineCovers(_onlineTracks);
            LoadOnlineAlbumCovers(_onlineAlbums);
        }
        catch (Exception ex)
        {
            OnlineStatus.Text = "Поиск в сети недоступен: " + ex.Message;
        }
    }

    private void OnlineClose_Click(object sender, RoutedEventArgs e)
    {
        OnlinePanel.Visibility = Visibility.Collapsed;
        try { _onlinePlayer.Stop(); } catch { }
    }

    private void OnlineTrack_DoubleClick(object sender, MouseButtonEventArgs e)
    {
        if (OnlineTracks.SelectedItem is not OnlineTrack track) return;
        if (!track.HasPreview) { OnlineStatus.Text = "У этого трека нет предпрослушивания."; return; }
        try
        {
            _onlinePlayer.Open(track.PreviewUri!);
            _onlinePlayer.Play();
            OnlineStatus.Text = "Предпрослушивание: " + track.Display;
        }
        catch (Exception ex) { OnlineStatus.Text = "Не удалось воспроизвести: " + ex.Message; }
    }

    private void LoadOnlineCovers(IEnumerable<OnlineTrack> tracks)
    {
        foreach (var track in tracks.Where(t => t.CoverUri is not null))
        {
            var item = track;
            _covers.GetOrStartUrl(item.Cover, img => { if (img is not null) Dispatcher.InvokeAsync(() => item.CoverImage = img); });
        }
    }

    private void LoadOnlineAlbumCovers(IEnumerable<OnlineAlbum> albums)
    {
        foreach (var album in albums.Where(a => !string.IsNullOrEmpty(a.Cover)))
        {
            var item = album;
            _covers.GetOrStartUrl(item.Cover, img => { if (img is not null) Dispatcher.InvokeAsync(() => item.CoverImage = img); });
        }
    }

    private void RefreshFiltered()
    {
        var q = (SearchBox.Text ?? "").Trim().ToLowerInvariant();
        _filtered.Clear();
        foreach (var t in _library)
        {
            if (q.Length == 0
                || t.Title.ToLowerInvariant().Contains(q)
                || t.Artist.ToLowerInvariant().Contains(q)
                || (t.Album ?? "").ToLowerInvariant().Contains(q)
                || t.Filename.ToLowerInvariant().Contains(q))
                _filtered.Add(t);
        }
        // Поиск меняет состав списка на лету — номера должны последовать за ним.
        if (_currentView == "library") RenumberVisibleList("library");
    }


    private void ApplyFavoritesFilter()
    {
        _favorites.Clear();
        foreach (var t in _library.Where(x => x.Liked)) _favorites.Add(t);
        StatLiked.Text = _favorites.Count.ToString();
        if (_currentView == "favorites") RenumberVisibleList("favorites");
    }

    private void RebuildHistory()
    {
        _history.Clear();
        foreach (var t in _library.OrderByDescending(x => x.PlayCount).ThenBy(x => x.Title).Take(50)) _history.Add(t);
        if (_currentView == "home") RenumberVisibleList("home");
    }

    private async void LikeButton_Click(object sender, RoutedEventArgs e)
    {
        if (sender is not Button b || b.Tag is not Track t) return;
        await ToggleLikeAsync(t);
    }

    private async Task ToggleLikeAsync(Track t)
    {
        try
        {
            var liked = await _api.ToggleLikeAsync(t.Filename);
            t.Liked = liked;
            if (_playback.Current?.Filename == t.Filename) LikeCurrent.Content = t.HeartIcon;
            ApplyFavoritesFilter();
        }
        catch (Exception ex) { SetStatus("Лайк не сохранён: " + ex.Message); }
    }

    private async void Upload_Click(object sender, RoutedEventArgs e)
    {
        var dlg = new OpenFileDialog
        {
            Multiselect = true,
            Title = "Загрузить музыку на сервер",
            Filter = "Аудио (*.mp3;*.flac;*.m4a;*.ogg;*.wav)|*.mp3;*.flac;*.m4a;*.ogg;*.wav|Все файлы (*.*)|*.*"
        };
        if (dlg.ShowDialog(this) != true) return;
        try
        {
            SetStatus("Загрузка " + dlg.FileNames.Length + " файл(ов)…");
            var count = await _api.UploadAsync(dlg.FileNames);
            await ReloadLibraryAsync();
            SetStatus("Загружено: " + count);
        }
        catch (Exception ex) { SetStatus("Ошибка загрузки: " + ex.Message); }
    }

    // ================= playback =================

    /// <summary>Скачивает текущий трек на диск — привычный для СНГ сценарий «сохранить себе».</summary>
    private void DownloadCurrent_Click(object sender, RoutedEventArgs e) => DownloadCurrent();

    private async void DownloadCurrent()
    {
        if (_playback.Current is not Track track) { SetStatus("Нечего скачивать — включите трек."); return; }
        var dlg = new SaveFileDialog
        {
            Title = "Сохранить трек",
            FileName = track.Filename,
            Filter = "Аудио|*" + System.IO.Path.GetExtension(track.Filename) + "|Все файлы (*.*)|*.*"
        };
        if (dlg.ShowDialog(this) != true) return;
        try
        {
            SetStatus("Скачиваем «" + track.Title + "»…");
            await _api.DownloadTrackAsync(track.Filename, dlg.FileName);
            SetStatus("Сохранено: " + System.IO.Path.GetFileName(dlg.FileName));
        }
        catch (Exception ex) { SetStatus("Не удалось скачать: " + ex.Message); }
    }

    private void TrackList_DoubleClick(object sender, System.Windows.Input.MouseButtonEventArgs e)
    {
        if (sender is ListBox lb && lb.SelectedItem is Track) PlayFromSelection(lb);
    }

    /// <summary>
    /// Воспроизведение по Enter в любом списке треков: путь без мыши обязателен
    /// (WCAG 2.1.1), а заодно делает воспроизведение надёжным для клавиатуры.
    /// </summary>
    private void TrackList_KeyDown(object sender, System.Windows.Input.KeyEventArgs e)
    {
        if (e.Key is not (System.Windows.Input.Key.Enter or System.Windows.Input.Key.Return)) return;
        if (sender is ListBox lb && lb.SelectedItem is Track)
        {
            PlayFromSelection(lb);
            e.Handled = true;
        }
    }

    private void PlayFromSelection(ListBox lb)
    {
        var list = (lb.ItemsSource as IEnumerable<Track>)?.ToList() ?? new List<Track>();
        if (list.Count == 0) return;
        var idx = lb.SelectedItem is Track sel ? list.FindIndex(x => x.Filename == sel.Filename) : 0;
        _playback.PlayQueue(list, Math.Max(0, idx));
    }

    private void PlayPause_Click(object sender, RoutedEventArgs e)
    {
        if (_playback.Current is null)
        {
            var list = _filtered.Count > 0 ? _filtered.ToList()
                     : _favorites.Count > 0 ? _favorites.ToList()
                     : _library.ToList();
            if (list.Count == 0) { SetStatus("Медиатека пуста."); return; }
            _playback.PlayQueue(list);
            UpdatePlayPauseButton();
            return;
        }
        if (_player.Source is null) { _playback.PlayAt(_playback.CurrentIndex); UpdatePlayPauseButton(); UpdateVinylSpin(); return; }
        if (_paused) { _player.Play(); _paused = false; } else { _player.Pause(); _paused = true; }
        UpdatePlayPauseButton();
        // Пластинка должна реагировать на Play/Pause так же, как кнопка ▶.
        UpdateVinylSpin();
    }

    /// <summary>Готовит локальную копию трека и запускает воспроизведение.</summary>
    private async Task OpenTrackAsync(Track track)
    {
        try
        {
            SetStatus($"Загрузка «{track.Title}» …");
            var local = await _media.GetLocalPathAsync(track.Uri.ToString(), track.Filename);
            _player.Open(new Uri(local));
            _player.Play();
            _paused = false;
            UpdatePlayPauseButton();
            // Воспроизведение реально стартует здесь (после await), поэтому
            // пластинку нужно запускать именно тут, а не в PlayMedia/TrackChanged:
            // там _paused ещё true и анимация не стартовала бы.
            UpdateVinylSpin();
            SetStatus("Играет: " + track.Title);
        }
        catch (Exception ex)
        {
            SetStatus("Не удалось воспроизвести: " + ex.Message);
            UpdatePlayPauseButton();
            UpdateVinylSpin();
        }
    }

    /// <summary>
    /// Вращение пластинки: единственная анимация оболочки. Работает только пока
    /// трек играет, чтобы «играет/пауза» читалось без подписи и значка ▶.
    /// </summary>
    private void UpdateVinylSpin()
    {
        if (VinylSpin is null) return;
        var spinning = _playback.Current is not null && !_paused;

        if (spinning)
        {
            if (_vinylAnimation is not null) return;
            var rotate = new System.Windows.Media.Animation.DoubleAnimation(0, 360, TimeSpan.FromSeconds(8))
            {
                RepeatBehavior = System.Windows.Media.Animation.RepeatBehavior.Forever
            };
            _vinylAnimation = rotate;
            VinylSpin.BeginAnimation(System.Windows.Media.RotateTransform.AngleProperty, rotate);
        }
        else
        {
            // Не сбрасываем угол в 0: пластинка «замирает» там, где остановилась.
            var angle = VinylSpin.Angle;
            VinylSpin.BeginAnimation(System.Windows.Media.RotateTransform.AngleProperty, null);
            VinylSpin.Angle = angle;
            _vinylAnimation = null;
        }
    }

    private void UpdatePlayPauseButton()
    {
        if (PlayPauseGlyph is null) return;
        PlayPauseGlyph.Text = _playback.Current is null || _paused ? Icons.Play : Icons.Pause;
    }

    private void Next_Click(object sender, RoutedEventArgs e) => _playback.Advance(false);
    private void Prev_Click(object sender, RoutedEventArgs e) => _playback.Back();

    private async void LikeCurrent_Click(object sender, RoutedEventArgs e)
    {
        if (_playback.Current is Track t) await ToggleLikeAsync(t);
    }

    private void PlayFavorites_Click(object sender, RoutedEventArgs e)
    {
        if (_favorites.Count > 0) _playback.PlayQueue(_favorites);
        else SetStatus("В избранном пока пусто.");
    }

    private void Repeat_Click(object sender, RoutedEventArgs e)
    {
        _playback.CycleRepeat();
        UpdateRepeatGlyph();
    }

    /// <summary>
    /// Состояние повтора глифом, а не словом: три состояния читаются по иконке
    /// (выкл / всё / один), а текст в 34px обрезался.
    /// </summary>
    private void UpdateRepeatGlyph()
    {
        var label = _playback.RepeatLabel;
        RepeatGlyph.Text = label switch
        {
            var l when l.Contains("один") => "\uE8ED",   // repeat one
            var l when l.Contains("всё") || l.Contains("все") => "\uE8EE",
            _ => "\uE8EE"
        };
        RepeatGlyph.Foreground = label.Contains("выкл")
            ? (System.Windows.Media.Brush)FindResource("FaintBrush")
            : (System.Windows.Media.Brush)FindResource("Accent");
        RepeatButton.ToolTip = $"Повтор: {label}";
    }

    private void VolumeSlider_ValueChanged(object sender, RoutedPropertyChangedEventArgs<double> e)
    {
        if (!IsInitialized) return;
        _player.Volume = e.NewValue;
        if (_settings is not null) _settings.Volume = e.NewValue;
        UpdateVolumeIcon(e.NewValue);
    }

    private void UpdateVolumeIcon(double volume)
    {
        if (VolumeLabel is null) return;
        VolumeLabel.Text = volume <= 0.01 ? Icons.Muted : volume < 0.5 ? Icons.VolumeLow : Icons.Volume;
        VolumeLabel.ToolTip = volume <= 0.01 ? "Без звука" : $"Громкость {Math.Round(volume * 100)}%";
    }

    private void PositionSlider_DragStarted(object sender, System.Windows.Controls.Primitives.DragStartedEventArgs e) => _seeking = true;

    private void PositionSlider_DragCompleted(object sender, System.Windows.Controls.Primitives.DragCompletedEventArgs e)
    {
        _seeking = false;
        if (_player.NaturalDuration.HasTimeSpan)
            _player.Position = TimeSpan.FromSeconds(Math.Min(PositionSlider.Value, _player.NaturalDuration.TimeSpan.TotalSeconds));
    }

    private void OnTick()
    {
        var pos = _player.Position;
        var dur = _player.NaturalDuration.HasTimeSpan ? _player.NaturalDuration.TimeSpan : TimeSpan.Zero;
        if (!_seeking && dur.TotalSeconds > 0) PositionSlider.Value = Math.Min(pos.TotalSeconds, PositionSlider.Maximum);
        PositionText.Text = pos.ToString(@"m\:ss");
        UpdateRepeatGlyph();
        UpdateVolumeIcon(_player.Volume);
        if (VinylCover.Source is null && _covers.Cached(_playback.Current?.CoverUri?.ToString()) is { } cached)
            ApplyVinylCover(cached);
    }

    private async Task ReportPlayAsync(Track track)
    {
        try
        {
            await _api.RecordPlayAsync(track.Filename);
            var known = _library.FirstOrDefault(x => x.Filename == track.Filename);
            if (known is not null) { known.PlayCount++; RebuildHistory(); }
        }
        catch { }
    }

    // ================= rooms =================

    private async Task RefreshRoomsListAsync()
    {
        try
        {
            var rooms = await _api.PublicRoomsAsync();
            _allRooms.Clear();
            _allRooms.AddRange(rooms);
            _roomsView.Clear();
            foreach (var ri in _allRooms) _roomsView.Add(ri);
            RoomStatus.Text = _roomsView.Count == 0 ? "Публичных комнат нет"
                : _roomsView.Count + " " + Plural(_roomsView.Count, "комната", "комнаты", "комнат");
            RoomEmpty.Visibility = _roomsView.Count == 0 ? Visibility.Visible : Visibility.Collapsed;
        }
        catch (Exception ex) { SetStatus("Комнаты: " + ex.Message); }
    }

    private async void CreateRoom_Click(object sender, RoutedEventArgs e)
    {
        var name = NewRoomName.Text.Trim();
        if (name.Length == 0) { SetStatus("Введите название комнаты."); return; }
        try
        {
            var snap = await _api.CreateRoomAsync(name, NewRoomPublic.IsChecked == true);
            NewRoomName.Text = "";
            EnterRoom(snap);
            await RefreshRoomsListAsync();
        }
        catch (Exception ex) { SetStatus("Не удалось создать комнату: " + ex.Message); }
    }

    private async void JoinRoom_Click(object sender, RoutedEventArgs e)
    {
        var id = JoinRoomId.Text.Trim();
        if (id.Length == 0) { SetStatus("Введите ID комнаты."); return; }
        try
        {
            var snap = await _api.JoinRoomAsync(id);
            EnterRoom(snap);
        }
        catch (Exception ex) { SetStatus("Не удалось войти: " + ex.Message); }
    }

    private async void RoomList_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (RoomList.SelectedItem is not RoomInfo room) return;
        try
        {
            var snap = await _api.JoinRoomAsync(room.Id);
            EnterRoom(snap);
        }
        catch (Exception ex) { SetStatus("Не удалось войти: " + ex.Message); }
    }

    private void EnterRoom(RoomSnapshot snap)
    {
        _roomSnapshot = snap;
        RoomPane.Visibility = Visibility.Visible;
        RoomTitle.Text = snap.Room.Name;
        RoomSubtitle.Text = "владелец: " + snap.Room.OwnerUsername + "  ·  код приглашения " + snap.Room.Code
                            + "  ·  " + snap.Members.Count + " " + Plural(snap.Members.Count, "участник", "участника", "участников");
        RoomStatus.Text = "подключение…";
        RoomList.SelectedItem = null;
        _settings.LastRoomId = snap.Room.Id; _settings.Save();

        _roomSync?.Stop();
        _roomSync = new RoomSyncClient(_api);
        _roomSync.SnapshotReceived += s => Dispatcher.Invoke(() => ApplyRoomSnapshot(s));
        _roomSync.StatusChanged += s => Dispatcher.Invoke(() => RoomStatus.Text = s);
        _roomSync.Start(snap.Room.Id);

        ApplyRoomSnapshot(snap);
    }

    private void ApplyRoomSnapshot(RoomSnapshot snap)
    {
        if (_roomSnapshot?.Room.Id != snap.Room.Id && RoomPane.Visibility != Visibility.Visible) return;
        _roomSnapshot = snap;
        RoomTitle.Text = snap.Room.Name;
        RoomSubtitle.Text = "владелец: " + snap.Room.OwnerUsername + "  ·  код приглашения " + snap.Room.Code
                            + "  ·  " + snap.Members.Count + " " + Plural(snap.Members.Count, "участник", "участника", "участников");
        RoomStatus.Text = _roomSync?.RealtimeConnected == true ? "на связи" : "опрос";

        // Кнопки управления воспроизведением доступны только владельцу —
        // сервер отвечает 403 остальным. Гаснет и подсказка, чтобы не жать впустую.
        var isOwner = string.Equals(snap.Room.OwnerUsername, _currentUsername, StringComparison.OrdinalIgnoreCase);
        RoomOwnerHint.Visibility = isOwner ? Visibility.Collapsed : Visibility.Visible;

        _roomMembers.Clear();
        foreach (var m in snap.Members.OrderByDescending(x => x.Role == "owner").ThenBy(x => x.Username))
            _roomMembers.Add(m);

        _roomQueue.Clear();
        foreach (var q in snap.Queue.OrderBy(x => x.Position))
        {
            var t = _library.FirstOrDefault(x => x.Filename == q.TrackId);
            q.Display = t?.Display ?? q.TrackId;
            _roomQueue.Add(q);
        }
        UpdateRoomButtons(isOwner);

        var pb = snap.Playback;
        var current = pb.TrackId is null ? null : _library.FirstOrDefault(x => x.Filename == pb.TrackId);
        RoomNowPlaying.Text = current is null ? (pb.TrackId ?? "Ничего не играет") : current.Display;
        var secs = TimeSpan.FromMilliseconds(pb.EffectivePositionMs()).ToString(@"m\:ss");
        RoomPlaybackInfo.Text = PlaybackLabel(pb.Status) + " · " + secs;
    }

    /// <summary>
    /// Кнопки комнаты: управлять воспроизведением и очередью может только владелец
    /// (сервер вернёт 403 остальным), «Убрать из очереди» — ещё и при выбранной строке.
    /// </summary>
    private void UpdateRoomButtons(bool isOwner)
    {
        RoomPlayBtn.IsEnabled = RoomPauseBtn.IsEnabled = RoomStopBtn.IsEnabled = isOwner;
        AddToQueueBtn.IsEnabled = isOwner;
        RemoveFromQueueBtn.IsEnabled = isOwner && RoomQueue.SelectedItem is QueueItem;
    }

    /// <summary>Технический статус сервера → человеческая подпись.</summary>
    private static string PlaybackLabel(string status) => status switch
    {
        "playing" => "Играет",
        "paused" => "На паузе",
        _ => "Остановлено",
    };

    /// <summary>Русское склонение: 1 комната, 2 комнаты, 5 комнат.</summary>
    private static string Plural(int n, string one, string few, string many)
    {
        var m100 = n % 100; var m10 = n % 10;
        if (m100 >= 11 && m100 <= 14) return many;
        if (m10 == 1) return one;
        if (m10 >= 2 && m10 <= 4) return few;
        return many;
    }

    private async void AddToQueue_Click(object sender, RoutedEventArgs e)
    {
        if (_roomSnapshot is null) { SetStatus("Сначала войдите в комнату."); return; }
        if (RoomTrackPicker.SelectedItem is not Track track) { SetStatus("Выберите трек в списке."); return; }
        var ids = _roomSnapshot.Queue.OrderBy(x => x.Position).Select(x => x.TrackId).ToList();
        ids.Add(track.Filename);
        _pendingQueueAdd = track.Filename;
        try { await PushQueueAsync(ids); } finally { _pendingQueueAdd = null; }
    }

    private async void RemoveFromQueue_Click(object sender, RoutedEventArgs e)
    {
        if (_roomSnapshot is null) return;
        if (RoomQueue.SelectedItem is not QueueItem item) { SetStatus("Выберите элемент очереди."); return; }
        var ids = _roomSnapshot.Queue.OrderBy(x => x.Position).Select(x => x.TrackId).ToList();
        var idx = ids.IndexOf(item.TrackId);
        if (idx >= 0) ids.RemoveAt(idx);
        _pendingQueueRemove = item.TrackId;
        try
        {
            await PushQueueAsync(ids);
        }
        finally { _pendingQueueRemove = null; }
    }

    private async Task PushQueueAsync(List<string> ids)
    {
        if (_roomSnapshot is null) return;
        var roomId = _roomSnapshot.Room.Id;
        for (var attempt = 0; ; attempt++)
        {
            try
            {
                var snap = await _api.UpdateQueueAsync(roomId, _roomSnapshot.Room.QueueVersion, ids);
                ApplyRoomSnapshot(snap);
                return;
            }
            catch (ApiException ex) when (ex.StatusCode == 409)
            {
                // Сервер вернул актуальный снимок в тексте ошибки; локальная копия
                // очереди устарела. Обновляемся и повторяем ровно один раз.
                if (attempt >= 1) { SetStatus("Очередь меняется слишком часто — повторите."); return; }
                SetStatus("Очередь изменилась — обновляю и повторяю.");
                var fresh = ex.Snapshot ?? await _api.GetRoomAsync(roomId);
                ApplyRoomSnapshot(fresh);
                // Повторяем намерение пользователя поверх актуального состояния:
                // добавление досылаем, удаление применяем к свежей очереди.
                ids = fresh.Queue.OrderBy(x => x.Position).Select(x => x.TrackId).ToList();
                if (_pendingQueueAdd is not null) ids.Add(_pendingQueueAdd);
                if (_pendingQueueRemove is not null)
                {
                    var i = ids.IndexOf(_pendingQueueRemove);
                    if (i >= 0) ids.RemoveAt(i);
                }
            }
            catch (ApiException ex) when (ex.StatusCode == 403)
            {
                SetStatus("Менять очередь может только владелец комнаты.");
                return;
            }
            catch (Exception ex) { SetStatus("Очередь: " + ex.Message); return; }
        }
    }

    private async void RoomPlay_Click(object sender, RoutedEventArgs e)
    {
        if (_roomSnapshot is null) return;
        // Продолжаем текущий трек, если он есть в очереди; иначе берём первый.
        var queue = _roomSnapshot.Queue.OrderBy(x => x.Position).ToList();
        var currentId = _roomSnapshot.Playback.TrackId;
        var pick = queue.FirstOrDefault(x => x.TrackId == currentId) ?? queue.FirstOrDefault();
        var trackId = pick?.TrackId;
        var track = trackId is null ? null : _library.FirstOrDefault(x => x.Filename == trackId);
        if (track is null && _library.Count > 0) { track = _library[0]; trackId = track.Filename; }
        if (track is null) { SetStatus("В медиатеке нет треков."); return; }
        _playback.PlaySingle(track);
        var startMs = currentId == trackId ? (long)_player.Position.TotalMilliseconds : 0;
        await SendPlaybackAsync("playing", trackId, startMs);
    }

    private async void RoomPause_Click(object sender, RoutedEventArgs e)
    {
        if (_roomSnapshot is null) return;
        _player.Pause(); _paused = true; UpdatePlayPauseButton(); UpdateVinylSpin();
        await SendPlaybackAsync("paused", _roomSnapshot.Playback.TrackId, (long)_player.Position.TotalMilliseconds);
    }

    private async void RoomStop_Click(object sender, RoutedEventArgs e)
    {
        if (_roomSnapshot is null) return;
        _player.Stop(); _paused = true; UpdatePlayPauseButton(); UpdateVinylSpin();
        await SendPlaybackAsync("stopped", _roomSnapshot.Playback.TrackId, 0);
    }

    private async Task SendPlaybackAsync(string status, string? trackId, long positionMs)
    {
        if (_roomSnapshot is null) return;
        try { await _api.SendPlaybackAsync(_roomSnapshot.Room.Id, status, trackId, positionMs); }
        catch (ApiException ex) when (ex.StatusCode == 403) { SetStatus("Управлять воспроизведением может только владелец."); }
        catch (Exception ex) { SetStatus("Playback: " + ex.Message); }
    }

    private void SendHeartbeat()
    {
        var sync = _roomSync;
        if (sync is null) return;
        _ = Task.Run(async () =>
        {
            try { await sync.HeartbeatAsync(); } catch { }
        });
    }

    private async void LeaveRoom_Click(object sender, RoutedEventArgs e)
    {
        if (_roomSnapshot is not null)
        {
            try { await _api.LeaveRoomAsync(_roomSnapshot.Room.Id); } catch { }
        }
        LeaveRoomUiSilently();
    }

    private void RoomQueue_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (_roomSnapshot is null) return;
        var isOwner = string.Equals(_roomSnapshot.Room.OwnerUsername, _currentUsername, StringComparison.OrdinalIgnoreCase);
        UpdateRoomButtons(isOwner);
    }

    private void CopyRoomCode_Click(object sender, RoutedEventArgs e)
    {
        if (_roomSnapshot is null) return;
        try
        {
            Clipboard.SetText(_roomSnapshot.Room.Code);
            SetStatus("Код приглашения скопирован: " + _roomSnapshot.Room.Code);
        }
        catch { SetStatus("Не удалось скопировать код."); }
    }

    private void LeaveRoomUiSilently()
    {
        _roomSync?.Stop(); _roomSync = null;
        _roomSnapshot = null;
        RoomPane.Visibility = Visibility.Collapsed;
        _roomQueue.Clear(); _roomMembers.Clear();
        RoomNowPlaying.Text = "Ничего не играет";
        RoomPlaybackInfo.Text = "";
        RoomOwnerHint.Visibility = Visibility.Collapsed;
    }

    // ================= playlists =================

    private async Task ReloadPlaylistsAsync()
    {
        try
        {
            var list = await _api.PlaylistsAsync();
            _playlists.Clear();
            foreach (var p in list) _playlists.Add(p);
            StatPlaylists.Text = _playlists.Count.ToString();
        }
        catch (Exception ex) { SetStatus("Плейлисты: " + ex.Message); }
    }

    private async void ImportM3u_Click(object sender, RoutedEventArgs e)
    {
        var dlg = new OpenFileDialog
        {
            Title = "Импорт плейлиста",
            Filter = "Плейлисты (*.m3u;*.m3u8;*.pls)|*.m3u;*.m3u8;*.pls|Все файлы (*.*)|*.*"
        };
        if (dlg.ShowDialog(this) != true) return;
        try
        {
            SetStatus("Импорт «" + System.IO.Path.GetFileName(dlg.FileName) + "»…");
            var res = await _api.ImportM3uAsync(dlg.FileName);
            await ReloadPlaylistsAsync();
            var detail = res.Tracks > 0
                ? $"Импортировано: {res.Tracks} трек(ов)"
                : (string.IsNullOrEmpty(res.Message) ? "Импортировано" : res.Message);
            if (res.LocalMatched > 0 || res.External > 0)
                detail += $" (из медиатеки: {res.LocalMatched}, внешних: {res.External})";
            SetStatus(detail + ". Плейлист добавлен в список.");
            if (!string.IsNullOrEmpty(res.PlaylistId))
            {
                var created = _playlists.FirstOrDefault(p => p.Id == res.PlaylistId);
                if (created is not null) { PlaylistList.SelectedItem = created; }
            }
        }
        catch (Exception ex) { SetStatus("Импорт не удался: " + ex.Message); }
    }

    private async void CreatePlaylist_Click(object sender, RoutedEventArgs e)
    {
        var name = NewPlaylistName.Text.Trim();
        if (name.Length == 0) { SetStatus("Введите название плейлиста."); return; }
        try
        {
            await _api.CreatePlaylistAsync(name);
            NewPlaylistName.Text = "";
            await ReloadPlaylistsAsync();
        }
        catch (Exception ex) { SetStatus("Плейлист не создан: " + ex.Message); }
    }

    private async void PlaylistList_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (PlaylistList.SelectedItem is not PlaylistDto p) return;
        _selectedPlaylist = p;
        try { await LoadPlaylistAsync(p); }
        catch (Exception ex) { SetStatus("Плейлист: " + ex.Message); }
    }

    private async void AddSelectedToPlaylist_Click(object sender, RoutedEventArgs e)
    {
        if (_selectedPlaylist is null) { SetStatus("Выберите плейлист слева."); return; }
        var track = TrackList.SelectedItem as Track ?? _filtered.FirstOrDefault();
        if (track is null) { SetStatus("Выберите трек в «Моя музыка»."); return; }
        try
        {
            await _api.AddToPlaylistAsync(_selectedPlaylist.Id, track);
            await LoadPlaylistAsync(_selectedPlaylist);
            await ReloadPlaylistsAsync();
        }
        catch (Exception ex) { SetStatus("Не добавлено: " + ex.Message); }
    }

    private async void RemoveSelectedFromPlaylist_Click(object sender, RoutedEventArgs e)
    {
        if (_selectedPlaylist is null || PlaylistTracks.SelectedItem is not Track t) { SetStatus("Выберите трек в плейлисте."); return; }
        var index = _playlistTracks.IndexOf(t);
        if (index < 0) return;
        try
        {
            await _api.RemoveFromPlaylistAsync(_selectedPlaylist.Id, index);
            await LoadPlaylistAsync(_selectedPlaylist);
            await ReloadPlaylistsAsync();
        }
        catch (Exception ex) { SetStatus("Не удалено: " + ex.Message); }
    }

    private async Task LoadPlaylistAsync(PlaylistDto p)
    {
        var detail = await _api.PlaylistAsync(p.Id);
        _playlistTracks.Clear();
        foreach (var tr in detail.Tracks) _playlistTracks.Add(tr);
        PlaylistTitle.Text = (string.IsNullOrEmpty(detail.Name) ? p.Name : detail.Name) + " · " + _playlistTracks.Count;
    }

    // ================= hotkeys =================

    private void Window_KeyDown(object sender, KeyEventArgs e)
    {
        var ctrl = (Keyboard.Modifiers & ModifierKeys.Control) == ModifierKeys.Control;
        var shift = (Keyboard.Modifiers & ModifierKeys.Shift) == ModifierKeys.Shift;
        if (e.OriginalSource is TextBox or PasswordBox) return;

        switch (e.Key)
        {
            case Key.Space when _playback.Current is not null:
                PlayPause_Click(this, new RoutedEventArgs()); e.Handled = true; break;
            case Key.Right when ctrl:
                Next_Click(this, new RoutedEventArgs()); e.Handled = true; break;
            case Key.Left when ctrl:
                Prev_Click(this, new RoutedEventArgs()); e.Handled = true; break;
            case Key.O when ctrl:
                Upload_Click(this, new RoutedEventArgs()); e.Handled = true; break;
            case Key.F when ctrl:
                ShowView("library"); SearchBox.Focus(); SearchBox.SelectAll(); e.Handled = true; break;
            case Key.D when ctrl:
                DownloadCurrent(); e.Handled = true; break;
            case Key.F5:
                _ = ReloadLibraryAsync(); e.Handled = true; break;
            case Key.Escape when shift:
                if (OnlinePanel.Visibility == Visibility.Visible) { OnlineClose_Click(this, new RoutedEventArgs()); e.Handled = true; }
                break;
        }
    }

    // ================= account =================

    private async void ChangePassword_Click(object sender, RoutedEventArgs e)
    {
        try
        {
            await _api.ChangePasswordAsync(OldPassword.Password, NewPassword.Password);
            OldPassword.Password = NewPassword.Password = "";
            AccountMessage.Text = "Пароль изменён.";
        }
        catch (Exception ex) { AccountMessage.Text = ex.Message; }
    }

    private async void ChangeUsername_Click(object sender, RoutedEventArgs e)
    {
        var name = NewUsername.Text.Trim();
        if (name.Length == 0) { AccountMessage.Text = "Введите новое имя."; return; }
        try
        {
            await _api.ChangeUsernameAsync(name);
            var me = await _api.MeAsync();
            if (me is not null) ApplyUser(me);
            NewUsername.Text = "";
            AccountMessage.Text = "Имя изменено.";
        }
        catch (Exception ex) { AccountMessage.Text = ex.Message; }
    }
}