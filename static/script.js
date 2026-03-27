// SR — SteelRework AI | steelrework.ru
/**
 * Nimbify — Музыкальный плеер
 */

const API_BASE = '';

let tracks = [];
let currentTrackIndex = -1;
let isPlaying = false;
let isShuffle = false;
let isRepeat = false;
let likedTracks = new Set(JSON.parse(localStorage.getItem('likedTracks') || '[]'));
let recentTrackIds = JSON.parse(localStorage.getItem('recentTrackIds') || '[]');
let playlists = [];
let activePlaylist = 'all';

const audioPlayer = document.getElementById('audioPlayer');
const playBtn = document.getElementById('playBtn');
const playIcon = document.getElementById('playIcon');
const prevBtn = document.getElementById('prevBtn');
const nextBtn = document.getElementById('nextBtn');
const shuffleBtn = document.getElementById('shuffleBtn');
const repeatBtn = document.getElementById('repeatBtn');
const progressBar = document.getElementById('progressBar');
const progress = document.getElementById('progress');
const currentTimeEl = document.getElementById('currentTime');
const durationEl = document.getElementById('duration');
const volumeSlider = document.getElementById('volumeSlider');
const trackNameEl = document.getElementById('trackName');
const trackArtistEl = document.getElementById('trackArtist');
const trackArtEl = document.getElementById('trackArt');
const likeBtn = document.getElementById('likeBtn');
const searchInput = document.getElementById('searchInput');
const fileInput = document.getElementById('fileInput');
const zipInput = document.getElementById('zipInput');
const externalInput = document.getElementById('externalInput');
const providerSelect = document.getElementById('providerSelect');
const playlistsFilter = document.getElementById('playlistsFilter');
const statsStrip = document.getElementById('statsStrip');
const recentGrid = document.getElementById('recentGrid');
const muteBtn = document.getElementById('muteBtn');
const volumeValue = document.getElementById('volumeValue');
const toastEl = document.getElementById('toast');
let searchTimeout = null;
let lastVolumeBeforeMute = 80;
let toastTimeout = null;

// Загрузка треков
async function loadTracks() {
    try {
        const response = await fetch(`${API_BASE}/api/tracks`);
        tracks = await response.json();
        renderTracks(getFilteredTracks());
    } catch (error) {
        console.error('Ошибка загрузки треков:', error);
    }
}

async function loadPlaylists() {
    try {
        const response = await fetch(`${API_BASE}/api/playlists`);
        playlists = await response.json();
        renderPlaylists();
    } catch (error) {
        console.error('Ошибка загрузки плейлистов:', error);
    }
}

async function loadStats() {
    if (!statsStrip) return;
    try {
        const response = await fetch(`${API_BASE}/api/stats`);
        const stats = await response.json();
        const sizeMb = (stats.total_size_bytes / (1024 * 1024)).toFixed(1);
        statsStrip.innerHTML = `
            <span class="stat-pill">Треков: ${stats.tracks_count}</span>
            <span class="stat-pill">Плейлистов: ${stats.playlists_count}</span>
            <span class="stat-pill">Объём: ${sizeMb} MB</span>
        `;
    } catch (error) {
        console.error('Ошибка загрузки статистики:', error);
    }
}

function showToast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.add('show');
    clearTimeout(toastTimeout);
    toastTimeout = setTimeout(() => toastEl.classList.remove('show'), 1800);
}

function persistLikes() {
    localStorage.setItem('likedTracks', JSON.stringify(Array.from(likedTracks)));
}

function pushRecentTrack(trackId) {
    recentTrackIds = recentTrackIds.filter(id => id !== trackId);
    recentTrackIds.unshift(trackId);
    recentTrackIds = recentTrackIds.slice(0, 12);
    localStorage.setItem('recentTrackIds', JSON.stringify(recentTrackIds));
    renderRecentTracks();
}

function renderRecentTracks() {
    if (!recentGrid) return;
    recentGrid.innerHTML = '';
    const recentTracks = recentTrackIds
        .map(id => tracks.find(t => t.id === id))
        .filter(Boolean);

    if (!recentTracks.length) {
        recentGrid.innerHTML = '<p style="color: var(--text-secondary); grid-column: 1/-1;">Пока пусто — включи любой трек.</p>';
        return;
    }

    recentTracks.forEach((track, index) => {
        const card = document.createElement('div');
        card.className = 'track-card';
        card.innerHTML = `
            <div class="track-art-large" data-gradient="${index % 4}">
                ☁️
                <div class="play-overlay">
                    <svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>
                </div>
            </div>
            <div class="track-card-title">${escapeHtml(track.title)}</div>
            <div class="track-card-artist">${escapeHtml(track.artist)}</div>
        `;
        card.addEventListener('click', () => playTrack(track.id));
        recentGrid.appendChild(card);
    });
}

function getFilteredTracks() {
    if (activePlaylist === 'all') return tracks;
    return tracks.filter(track => track.playlist === activePlaylist);
}

function renderPlaylists() {
    if (!playlistsFilter) return;

    playlistsFilter.innerHTML = '';
    const chips = [{ name: 'all', label: 'Все плейлисты' }, ...playlists.map(p => ({ name: p.name, label: `${p.name} (${p.tracks_count})` }))];

    chips.forEach(chipData => {
        const chip = document.createElement('button');
        chip.className = `playlist-chip ${activePlaylist === chipData.name ? 'active' : ''}`;
        chip.textContent = chipData.label;
        chip.addEventListener('click', () => {
            activePlaylist = chipData.name;
            renderPlaylists();
            renderTracks(getFilteredTracks());
        });
        playlistsFilter.appendChild(chip);
    });
}

// Рендеринг треков
function renderTracks(tracksToRender) {
    const grids = ['tracksGrid', 'browseGrid', 'libraryGrid'];
    
    grids.forEach(gridId => {
        const grid = document.getElementById(gridId);
        if (!grid) return;
        
        grid.innerHTML = '';
        
        if (tracksToRender.length === 0) {
            grid.innerHTML = '<p style="color: var(--text-secondary); grid-column: 1/-1; text-align: center; padding: 40px;">Нет треков. Загрузите музыку!</p>';
            return;
        }
        
        tracksToRender.forEach((track, index) => {
            const card = document.createElement('div');
            card.className = 'track-card';
            card.innerHTML = `
                <div class="track-art-large" data-gradient="${index % 4}">
                    ☁️
                    <div class="play-overlay">
                        <svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>
                    </div>
                </div>
                <div class="track-card-title">${escapeHtml(track.title)}</div>
                <div class="track-card-artist">${escapeHtml(track.artist)}</div>
            `;
            card.addEventListener('click', () => playTrack(track.id));
            grid.appendChild(card);
        });
    });
}

// Поиск треков
searchInput.addEventListener('input', (e) => {
    const query = e.target.value.trim();

    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(async () => {
        if (query.length === 0) {
            renderTracks(getFilteredTracks());
            return;
        }

        try {
            const response = await fetch(`${API_BASE}/api/search?q=${encodeURIComponent(query)}`);
            const results = await response.json();
            if (activePlaylist === 'all') {
                renderTracks(results);
            } else {
                renderTracks(results.filter(track => track.playlist === activePlaylist));
            }
        } catch (error) {
            console.error('Ошибка поиска:', error);
        }
    }, 250);
});

// Воспроизведение трека
function playTrack(trackId) {
    const trackIndex = tracks.findIndex(t => t.id === trackId);
    if (trackIndex === -1) return;
    
    currentTrackIndex = trackIndex;
    const track = tracks[trackIndex];
    
    audioPlayer.src = track.url;
    audioPlayer.play().catch((error) => {
        console.error('Ошибка воспроизведения:', error);
    });
    
    updateNowPlaying(track);
    setPlaying(true);
    pushRecentTrack(track.id);
}

// Обновление информации о треке
function updateNowPlaying(track) {
    trackNameEl.textContent = track.title;
    trackArtistEl.textContent = track.artist;
    trackArtEl.textContent = '☁️';
    
    const gradientIndex = tracks.indexOf(track) % 4;
    const gradients = ['var(--gradient-1)', 'var(--gradient-2)', 'var(--gradient-3)', 'var(--gradient-4)'];
    trackArtEl.style.background = gradients[gradientIndex];
    
    likeBtn.classList.toggle('liked', likedTracks.has(track.id));
    likeBtn.textContent = likedTracks.has(track.id) ? '❤' : '♡';
}

// Управление воспроизведением
function togglePlay() {
    if (currentTrackIndex === -1 && tracks.length > 0) {
        playTrack(tracks[0].id);
        return;
    }
    
    if (isPlaying) {
        audioPlayer.pause();
        setPlaying(false);
    } else {
        audioPlayer.play();
        setPlaying(true);
    }
}

function setPlaying(playing) {
    isPlaying = playing;
    playIcon.innerHTML = playing 
        ? '<path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/>'
        : '<path d="M8 5v14l11-7z"/>';
}

function playNext() {
    if (tracks.length === 0) return;
    
    if (isShuffle) {
        currentTrackIndex = Math.floor(Math.random() * tracks.length);
    } else {
        currentTrackIndex = (currentTrackIndex + 1) % tracks.length;
    }
    
    playTrack(tracks[currentTrackIndex].id);
}

function playPrev() {
    if (tracks.length === 0) return;
    
    currentTrackIndex = (currentTrackIndex - 1 + tracks.length) % tracks.length;
    playTrack(tracks[currentTrackIndex].id);
}

// Переключение shuffle
shuffleBtn.addEventListener('click', () => {
    isShuffle = !isShuffle;
    shuffleBtn.classList.toggle('active', isShuffle);
});

// Переключение repeat
repeatBtn.addEventListener('click', () => {
    isRepeat = !isRepeat;
    repeatBtn.classList.toggle('active', isRepeat);
});

// Обработчики кнопок
playBtn.addEventListener('click', togglePlay);
prevBtn.addEventListener('click', playPrev);
nextBtn.addEventListener('click', playNext);

// Прогресс воспроизведения
audioPlayer.addEventListener('timeupdate', () => {
    if (!audioPlayer.duration || Number.isNaN(audioPlayer.duration)) {
        progress.style.width = '0%';
        currentTimeEl.textContent = formatTime(audioPlayer.currentTime);
        return;
    }
    const percent = (audioPlayer.currentTime / audioPlayer.duration) * 100;
    progress.style.width = `${percent}%`;
    currentTimeEl.textContent = formatTime(audioPlayer.currentTime);
});

audioPlayer.addEventListener('loadedmetadata', () => {
    durationEl.textContent = formatTime(audioPlayer.duration);
});

audioPlayer.addEventListener('ended', () => {
    if (isRepeat) {
        audioPlayer.currentTime = 0;
        audioPlayer.play();
    } else {
        playNext();
    }
});

// Клик по прогресс-бару
progressBar.addEventListener('click', (e) => {
    const rect = progressBar.getBoundingClientRect();
    const percent = (e.clientX - rect.left) / rect.width;
    audioPlayer.currentTime = percent * audioPlayer.duration;
});

// Громкость
volumeSlider.addEventListener('input', (e) => {
    const value = Number(e.target.value);
    audioPlayer.volume = value / 100;
    volumeValue.textContent = `${value}%`;
    muteBtn.textContent = value === 0 ? '🔈' : '🔊';
    if (value > 0) lastVolumeBeforeMute = value;
});

muteBtn.addEventListener('click', () => {
    const current = Number(volumeSlider.value);
    if (current === 0) {
        const restored = lastVolumeBeforeMute || 80;
        volumeSlider.value = restored;
        audioPlayer.volume = restored / 100;
        volumeValue.textContent = `${restored}%`;
        muteBtn.textContent = '🔊';
    } else {
        lastVolumeBeforeMute = current;
        volumeSlider.value = 0;
        audioPlayer.volume = 0;
        volumeValue.textContent = '0%';
        muteBtn.textContent = '🔈';
    }
});

// Лайк
likeBtn.addEventListener('click', () => {
    if (currentTrackIndex === -1) return;
    
    const track = tracks[currentTrackIndex];
    if (likedTracks.has(track.id)) {
        likedTracks.delete(track.id);
        likeBtn.classList.remove('liked');
        likeBtn.textContent = '♡';
        showToast('Удалено из избранного');
    } else {
        likedTracks.add(track.id);
        likeBtn.classList.add('liked');
        likeBtn.textContent = '❤';
        showToast('Добавлено в избранное');
    }
    persistLikes();
});

// Загрузка файлов
fileInput.addEventListener('change', async (e) => {
    const files = e.target.files;
    if (!files.length) return;
    
    for (const file of files) {
        const formData = new FormData();
        formData.append('file', file);
        
        try {
            const response = await fetch(`${API_BASE}/api/upload`, {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            if (result.success) {
                console.log('Трек загружен:', result.track);
            }
        } catch (error) {
            console.error('Ошибка загрузки:', error);
        }
    }
    
    // Перезагрузить список треков
    await loadTracks();
    await loadPlaylists();
    await loadStats();
    renderTracks(getFilteredTracks());
    renderRecentTracks();
    fileInput.value = '';
});

zipInput.addEventListener('change', async (e) => {
    const zipFile = e.target.files[0];
    if (!zipFile) return;

    const playlistName = prompt('Введите название плейлиста (или оставьте пустым для имени архива):', '') || '';
    const formData = new FormData();
    formData.append('file', zipFile);
    formData.append('playlist', playlistName);

    try {
        const response = await fetch(`${API_BASE}/api/upload-playlist`, {
            method: 'POST',
            body: formData
        });

        const result = await response.json();
        if (!response.ok) {
            throw new Error(result.error || 'Ошибка импорта плейлиста');
        }

        await loadTracks();
        await loadPlaylists();
        await loadStats();
        activePlaylist = result.playlist || 'all';
        renderPlaylists();
        renderTracks(getFilteredTracks());
        renderRecentTracks();
        alert(`Плейлист "${result.playlist}" импортирован. Добавлено треков: ${result.count}`);
    } catch (error) {
        console.error('Ошибка импорта ZIP:', error);
        alert(`Не удалось импортировать плейлист: ${error.message}`);
    } finally {
        zipInput.value = '';
    }
});

externalInput.addEventListener('change', async (e) => {
    const sourceFile = e.target.files[0];
    if (!sourceFile) return;

    const provider = providerSelect.value || 'generic';
    const playlistName = prompt(`Название для импорта (${provider}):`, `${provider}_import`) || `${provider}_import`;
    const formData = new FormData();
    formData.append('file', sourceFile);
    formData.append('provider', provider);
    formData.append('playlist', playlistName);

    try {
        const response = await fetch(`${API_BASE}/api/import-external-playlist`, {
            method: 'POST',
            body: formData
        });
        const result = await response.json();
        if (!response.ok) {
            throw new Error(result.error || 'Ошибка импорта внешнего плейлиста');
        }

        await loadTracks();
        await loadPlaylists();
        await loadStats();
        activePlaylist = result.playlist || 'all';
        renderPlaylists();
        renderTracks(getFilteredTracks());
        renderRecentTracks();
        alert(
            `Импорт завершён\nПлейлист: ${result.playlist}\nСовпадений: ${result.matched_tracks}/${result.imported_rows}` +
            (result.unmatched_tracks.length ? `\nНе найдены: ${result.unmatched_tracks.slice(0, 5).join('; ')}` : '')
        );
    } catch (error) {
        console.error('Ошибка внешнего импорта:', error);
        alert(`Ошибка импорта: ${error.message}`);
    } finally {
        externalInput.value = '';
    }
});

// Навигация
document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        
        document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
        item.classList.add('active');
        
        document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
        
        const view = item.dataset.view;
        document.getElementById(`${view}-view`).classList.add('active');
    });
});

// Утилиты
function formatTime(seconds) {
    if (isNaN(seconds)) return '0:00';
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, '0')}`;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

audioPlayer.addEventListener('error', () => {
    console.error('Ошибка аудио-плеера: файл недоступен или поврежден');
});

document.addEventListener('keydown', (e) => {
    if (e.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return;
    if (e.code === 'Space') {
        e.preventDefault();
        togglePlay();
    } else if (e.code === 'ArrowRight') {
        playNext();
    } else if (e.code === 'ArrowLeft') {
        playPrev();
    }
});

// Инициализация
audioPlayer.volume = 0.8;
volumeValue.textContent = '80%';
Promise.all([loadTracks(), loadPlaylists(), loadStats()]).then(() => {
    renderTracks(getFilteredTracks());
    renderRecentTracks();
});
