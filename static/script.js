// SR — SteelRework AI | steelrework.ru

/* ── Shared visual helpers ─────────────────────────────────────────────── */
function nimbifyIcon(name, cls = 'icon') {
    return `<svg class="${cls}" aria-hidden="true" focusable="false"><use href="#i-${name}"/></svg>`;
}
function nimbifyEq() {
    return '<span class="eq" aria-hidden="true"><i></i><i></i><i></i></span>';
}
const NIMBIFY_LOGO_SVG = '<svg viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg" width="46" height="46">' +
    '<circle cx="24" cy="24" r="22.4" fill="#0d1210" stroke="#e08a4e" stroke-width="1.3" opacity="0.95"/>' +
    '<circle cx="24" cy="24" r="17.6" fill="none" stroke="rgba(242,238,228,0.14)" stroke-width="1"/>' +
    '<path d="M16 31 V17 L32 31 V17" stroke="#f2eee4" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>' +
    '<circle cx="24" cy="24" r="1.6" fill="#e08a4e"/></svg>';

class NimbifyPlayer {
    constructor() {
        this.audio = document.getElementById('audioPlayer');
        this.playBtn = document.getElementById('playBtn');
        this.playIcon = document.getElementById('playIcon');
        this.prevBtn = document.getElementById('prevBtn');
        this.nextBtn = document.getElementById('nextBtn');
        this.likeBtn = document.getElementById('likeBtn');
        this.progressBarFill = document.getElementById('progressBarFill');
        this.progressBarWrapper = document.getElementById('progressBarWrapper');
        this.currentTimeEl = document.getElementById('currentTime');
        this.totalTimeEl = document.getElementById('totalTime');
        this.volumeSlider = document.getElementById('volumeSlider');
        this.volumeBtn = document.getElementById('volumeBtn');
        this.volumeIcon = document.getElementById('volumeIcon');
        this.visualizerCanvas = document.getElementById('visualizerCanvas');
        this.searchInput = document.getElementById('searchInput');
        this.shuffleBtn = document.getElementById('shuffleBtn');
        this.repeatBtn = document.getElementById('repeatBtn');
        this.dropZone = document.getElementById('dropZone');
        this.fileInput = document.getElementById('fileInput');
        this.uploadBtn = document.getElementById('uploadBtn');
        this.uploadProgress = document.getElementById('uploadProgress');
        this.progressFill = document.getElementById('progressFill');
        this.uploadStatus = document.getElementById('uploadStatus');
        this.homeView = document.getElementById('homeView');
        this.uploadView = document.getElementById('uploadView');
        this.favoritesView = document.getElementById('favoritesView');
        this.playlistsView = document.getElementById('playlistsView');
        this.importView = document.getElementById('importView');
        this.tracksList = document.getElementById('tracksList');
        this.favoritesList = document.getElementById('favoritesList');
        this.searchResults = document.getElementById('searchResults');
        this.playlistsGrid = document.getElementById('playlistsGrid');
        this.viewTitle = document.getElementById('viewTitle');
        this.tracksCount = document.getElementById('tracksCount');
        this.trackTitle = document.getElementById('trackTitle');
        this.trackArtist = document.getElementById('trackArtist');
        this.trackArt = document.getElementById('trackArt');
        this.totalTracksEl = document.getElementById('totalTracks');
        this.likedCountEl = document.getElementById('likedCount');
        this.playlistsCountEl = document.getElementById('playlistsCount');
        this.contextMenu = document.getElementById('contextMenu');
        this.playlistModal = document.getElementById('playlistModal');
        this.playlistModalBody = document.getElementById('playlistModalBody');
        this.modalClose = document.getElementById('modalClose');
        this.createNewPlaylist = document.getElementById('createNewPlaylist');
        this.createPlaylistBtn = document.getElementById('createPlaylistBtn');
        this.importUrl = document.getElementById('importUrl');
        this.importName = document.getElementById('importName');
        this.importBtn = document.getElementById('importBtn');
        this.m3uName = document.getElementById('m3uName');
        this.m3uDropZone = document.getElementById('m3uDropZone');
        this.m3uFileInput = document.getElementById('m3uFileInput');
        this.m3uFileBtn = document.getElementById('m3uFileBtn');
        this.m3uImportBtn = document.getElementById('m3uImportBtn');
        this.m3uUploadProgress = document.getElementById('m3uUploadProgress');
        this.m3uProgressFill = document.getElementById('m3uProgressFill');
        this.m3uStatus = document.getElementById('m3uStatus');
        this.m3uFile = null;
        this.playlistViewModal = document.getElementById('playlistViewModal');
        this.playlistViewBody = document.getElementById('playlistViewBody');
        this.playlistViewTitle = document.getElementById('playlistViewTitle');
        this.playlistViewModalClose = document.getElementById('playlistViewModalClose');
        this.deletePlaylistBtn = document.getElementById('deletePlaylistBtn');
        this.authBtn = document.getElementById('authBtn');
        this.authModal = document.getElementById('authModal');
        this.authModalClose = document.getElementById('authModalClose');
        this.authModalTitle = document.getElementById('authModalTitle');
        this.loginForm = document.getElementById('loginForm');
        this.profileSection = document.getElementById('profileSection');
        this.changePasswordForm = document.getElementById('changePasswordForm');
        this.loginUsername = document.getElementById('loginUsername');
        this.loginPassword = document.getElementById('loginPassword');
        this.loginBtn = document.getElementById('loginBtn');
        this.profileAvatar = document.getElementById('profileAvatar');
        this.profileName = document.getElementById('profileName');
        this.profileRole = document.getElementById('profileRole');
        this.changePasswordBtn = document.getElementById('changePasswordBtn');
        this.changeUsernameBtn = document.getElementById('changeUsernameBtn');
        this.logoutBtn = document.getElementById('logoutBtn');
        this.backToProfile = document.getElementById('backToProfile');
        this.oldPassword = document.getElementById('oldPassword');
        this.newPassword = document.getElementById('newPassword');
        this.changePasswordSubmit = document.getElementById('changePasswordSubmit');
        this.changeUsernameForm = document.getElementById('changeUsernameForm');
        this.newUsername = document.getElementById('newUsername');
        this.confirmPasswordForUsername = document.getElementById('confirmPasswordForUsername');
        this.changeUsernameSubmit = document.getElementById('changeUsernameSubmit');
        this.backToProfileFromUsername = document.getElementById('backToProfileFromUsername');
        this.requestsView = document.getElementById('requestsView');
        this.reqTitle = document.getElementById('reqTitle');
        this.reqArtist = document.getElementById('reqArtist');
        this.reqComment = document.getElementById('reqComment');
        this.reqFileInput = document.getElementById('reqFileInput');
        this.reqFileBtn = document.getElementById('reqFileBtn');
        this.reqFileZone = document.getElementById('reqFileZone');
        this.reqFileName = document.getElementById('reqFileName');
        this.reqSubmitBtn = document.getElementById('reqSubmitBtn');
        this.requestsList = document.getElementById('requestsList');
        this.reqStats = document.getElementById('reqStats');
        this.adminReviewSection = document.getElementById('adminReviewSection');
        this.adminRequestsList = document.getElementById('adminRequestsList');
        this.adminReqStats = document.getElementById('adminReqStats');
        this.requestDetailModal = document.getElementById('requestDetailModal');
        this.requestDetailTitle = document.getElementById('requestDetailTitle');
        this.requestDetailBody = document.getElementById('requestDetailBody');
        this.requestDetailFooter = document.getElementById('requestDetailFooter');
        this.requestDetailClose = document.getElementById('requestDetailClose');
        this.currentUser = null;
        this.reqFile = null;
        // Login gate
        this.loginGate = document.getElementById('loginGate');
        this.gateLoginForm = document.getElementById('gateLoginForm');
        this.gateRegisterForm = document.getElementById('gateRegisterForm');
        this.gateUsername = document.getElementById('gateUsername');
        this.gatePassword = document.getElementById('gatePassword');
        this.gateLoginBtn = document.getElementById('gateLoginBtn');
        this.gateLoginError = document.getElementById('gateLoginError');
        this.gateRegUsername = document.getElementById('gateRegUsername');
        this.gateRegPassword = document.getElementById('gateRegPassword');
        this.gateRegPasswordConfirm = document.getElementById('gateRegPasswordConfirm');
        this.gateRegisterBtn = document.getElementById('gateRegisterBtn');
        this.gateRegisterError = document.getElementById('gateRegisterError');
        this.gateToRegister = document.getElementById('gateToRegister');
        this.gateToLogin = document.getElementById('gateToLogin');
        this.uploadAvatarBtn = document.getElementById('uploadAvatarBtn');
        this.avatarFileInput = document.getElementById('avatarFileInput');
        this.removeAvatarBtn = document.getElementById('removeAvatarBtn');
        this.ownerDashboardBtn = document.getElementById('ownerDashboardBtn');
        this.ownerDashboardModal = document.getElementById('ownerDashboardModal');
        this.ownerDashboardClose = document.getElementById('ownerDashboardClose');
        this.ownerDashboardBody = document.getElementById('ownerDashboardBody');
        this.tracks = [];
        this.filteredTracks = [];
        this.currentIndex = -1;
        this.isPlaying = false;
        this.isShuffle = false;
        this.repeatMode = 0;
        this.audioContext = null;
        this.analyser = null;
        this.source = null;
        this.animationId = null;
        this.playlists = [];
        this.currentPlaylistId = null;
        this.currentPlaylistTracks = [];
        this._playableTracks = new Map();
        this._playableSeq = 0;
        this.init();
    }

    init() {
        this.bindEvents();
        this._bindHomeExtras();
        this.loadCustomLogo();
        this.initNowPlaying();
        this.checkAuth();
    }

    bindEvents() {
        try {
        this.prevBtn.addEventListener('click', () => this.playPrev());
        this.nextBtn.addEventListener('click', () => this.playNext());
        this.playBtn.addEventListener('click', () => this.togglePlay());
        this.likeBtn.addEventListener('click', () => this.toggleLike());
        this.audio.addEventListener('timeupdate', () => this.updateProgress());
        this.audio.addEventListener('loadedmetadata', () => this.updateDuration());
        this.audio.addEventListener('ended', () => this.handleTrackEnd());
        this.audio.addEventListener('play', () => { this.isPlaying = true; this._syncPlaybackUI(); });
        this.audio.addEventListener('pause', () => { if (!this.audio.ended) { this.isPlaying = false; this._syncPlaybackUI(); } });
        this.progressBarWrapper.addEventListener('click', (e) => this.seek(e));
        this.volumeSlider.addEventListener('input', (e) => this.setVolume(e.target.value));
        this.volumeBtn.addEventListener('click', () => this.toggleMute());
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => { e.preventDefault(); this.switchView(item.dataset.view); });
        });
        let searchTimeout;
        this.searchInput.addEventListener('input', () => {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => this.search(), 300);
        });
        const mainSearchInput = document.getElementById('searchInputMain');
        if (mainSearchInput) {
            mainSearchInput.addEventListener('input', () => {
                clearTimeout(searchTimeout);
                searchTimeout = setTimeout(() => this.searchHome(), 300);
            });
        }
        document.querySelectorAll('.search-tab').forEach(btn => {
            btn.addEventListener('click', () => this.switchSearchTab(btn.dataset.searchTab));
        });
        document.querySelectorAll('.search-tab-inline').forEach(btn => {
            btn.addEventListener('click', () => this.switchSearchTabHome(btn.dataset.searchTab));
        });
        this.shuffleBtn.addEventListener('click', () => this.toggleShuffle());
        this.repeatBtn.addEventListener('click', () => this.toggleRepeat());
        if (this.uploadBtn) this.uploadBtn.addEventListener('click', () => this.fileInput.click());
        if (this.fileInput) this.fileInput.addEventListener('change', (e) => this.handleFiles(e.target.files));
        if (this.dropZone) {
            this.dropZone.addEventListener('dragover', (e) => { e.preventDefault(); this.dropZone.classList.add('dragover'); });
            this.dropZone.addEventListener('dragleave', () => this.dropZone.classList.remove('dragover'));
            this.dropZone.addEventListener('drop', (e) => { e.preventDefault(); this.dropZone.classList.remove('dragover'); this.handleFiles(e.dataTransfer.files); });
        }
        document.addEventListener('keydown', (e) => this.handleKeyboard(e));
        document.addEventListener('click', (e) => this.hideContextMenu(e));
        this.modalClose.addEventListener('click', () => this.playlistModal.classList.add('hidden'));
        this.playlistModal.addEventListener('click', (e) => { if (e.target === this.playlistModal) this.playlistModal.classList.add('hidden'); });
        this.createNewPlaylist.addEventListener('click', () => this.showCreatePlaylist());
        this.createPlaylistBtn.addEventListener('click', () => this.showCreatePlaylist());
        this.importBtn.addEventListener('click', () => this.importPlaylist());
        if (this.m3uFileBtn) this.m3uFileBtn.addEventListener('click', () => this.m3uFileInput.click());
        if (this.m3uFileInput) this.m3uFileInput.addEventListener('change', (e) => this.handleM3uFile(e.target.files));
        if (this.m3uDropZone) {
            this.m3uDropZone.addEventListener('dragover', (e) => { e.preventDefault(); this.m3uDropZone.classList.add('dragover'); });
            this.m3uDropZone.addEventListener('dragleave', () => this.m3uDropZone.classList.remove('dragover'));
            this.m3uDropZone.addEventListener('drop', (e) => { e.preventDefault(); this.m3uDropZone.classList.remove('dragover'); this.handleM3uFile(e.dataTransfer.files); });
        }
        if (this.m3uImportBtn) this.m3uImportBtn.addEventListener('click', () => this.importM3uPlaylist());
        this.playlistViewModalClose.addEventListener('click', () => this.playlistViewModal.classList.add('hidden'));
        this.playlistViewModal.addEventListener('click', (e) => { if (e.target === this.playlistViewModal) this.playlistViewModal.classList.add('hidden'); });
        if (this.deletePlaylistBtn) this.deletePlaylistBtn.addEventListener('click', () => this.deleteCurrentPlaylist());

        // Auth events
        this.authBtn.addEventListener('click', () => this.openAuthModal());
        this.authModalClose.addEventListener('click', () => this.authModal.classList.add('hidden'));
        this.authModal.addEventListener('click', (e) => { if (e.target === this.authModal) this.authModal.classList.add('hidden'); });
        this.loginBtn.addEventListener('click', () => this.login());
        this.logoutBtn.addEventListener('click', () => this.logout());

        this.changePasswordBtn.addEventListener('click', () => { this.profileSection.classList.add('hidden'); this.changePasswordForm.classList.remove('hidden'); });
        this.changeUsernameBtn.addEventListener('click', () => { this.profileSection.classList.add('hidden'); this.changeUsernameForm.classList.remove('hidden'); });
        this.backToProfile.addEventListener('click', (e) => { e.preventDefault(); this.changePasswordForm.classList.add('hidden'); this.profileSection.classList.remove('hidden'); });
        this.backToProfileFromUsername.addEventListener('click', (e) => { e.preventDefault(); this.changeUsernameForm.classList.add('hidden'); this.profileSection.classList.remove('hidden'); });
        this.changePasswordSubmit.addEventListener('click', () => this.changePassword());
        this.changeUsernameSubmit.addEventListener('click', () => this.changeUsername());
        this.requestDetailClose.addEventListener('click', () => this.requestDetailModal.classList.add('hidden'));
        this.requestDetailModal.addEventListener('click', (e) => { if (e.target === this.requestDetailModal) this.requestDetailModal.classList.add('hidden'); });

        // Track request events
        if (this.reqFileBtn) this.reqFileBtn.addEventListener('click', () => this.reqFileInput.click());
        if (this.reqFileInput) this.reqFileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.reqFile = e.target.files[0];
                this.reqFileName.textContent = this.escapeHtml(this.reqFile.name);
            }
        });
        if (this.reqSubmitBtn) this.reqSubmitBtn.addEventListener('click', () => this.submitTrackRequest());

        // Login gate events
        if (this.gateLoginBtn) this.gateLoginBtn.addEventListener('click', () => this.gateLogin());
        if (this.gateUsername) this.gateUsername.addEventListener('keydown', (e) => { if (e.key === 'Enter') this.gateLogin(); });
        if (this.gatePassword) this.gatePassword.addEventListener('keydown', (e) => { if (e.key === 'Enter') this.gateLogin(); });
        if (this.gateRegisterBtn) this.gateRegisterBtn.addEventListener('click', () => this.gateRegister());
        if (this.gateRegUsername) this.gateRegUsername.addEventListener('keydown', (e) => { if (e.key === 'Enter') this.gateRegister(); });
        if (this.gateRegPassword) this.gateRegPassword.addEventListener('keydown', (e) => { if (e.key === 'Enter') this.gateRegister(); });
        if (this.gateRegPasswordConfirm) this.gateRegPasswordConfirm.addEventListener('keydown', (e) => { if (e.key === 'Enter') this.gateRegister(); });
        if (this.gateToRegister) this.gateToRegister.addEventListener('click', (e) => { e.preventDefault(); this._gateShowRegister(); });
        if (this.gateToLogin) this.gateToLogin.addEventListener('click', (e) => { e.preventDefault(); this._gateShowLogin(); });

        // Avatar upload
        if (this.uploadAvatarBtn) this.uploadAvatarBtn.addEventListener('click', () => this.avatarFileInput.click());
        if (this.removeAvatarBtn) this.removeAvatarBtn.addEventListener('click', () => this.removeAvatar());
        if (this.avatarFileInput) this.avatarFileInput.addEventListener('change', (e) => this.uploadAvatar(e.target.files));

        // Owner dashboard
        if (this.ownerDashboardBtn) this.ownerDashboardBtn.addEventListener('click', () => this.openOwnerDashboard());
        if (this.ownerDashboardClose) this.ownerDashboardClose.addEventListener('click', () => this.ownerDashboardModal.classList.add('hidden'));
        if (this.ownerDashboardModal) this.ownerDashboardModal.addEventListener('click', (e) => { if (e.target === this.ownerDashboardModal) this.ownerDashboardModal.classList.add('hidden'); });

        // Logo file input (delegated — element is dynamically created)
        document.addEventListener('change', (e) => {
            if (e.target && e.target.id === 'logoFileInput') {
                this.uploadLogo(e.target.files);
                e.target.value = '';
            }
        });

        // Mobile menu toggle
        const mobileMenuBtn = document.getElementById('mobileMenuBtn');
        const sidebarOverlay = document.getElementById('sidebarOverlay');
        if (mobileMenuBtn) mobileMenuBtn.addEventListener('click', () => this.toggleMobileSidebar());
        if (sidebarOverlay) sidebarOverlay.addEventListener('click', () => this.closeMobileSidebar());
        // Close mobile sidebar when navigating
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', () => { if (window.innerWidth <= 768) this.closeMobileSidebar(); });
        });
        // Close drawer on resize-to-desktop
        window.addEventListener('resize', () => {
            if (window.innerWidth > 768) this.closeMobileSidebar();
        });
        // Close drawer on Escape
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && document.querySelector('.sidebar.mobile-open')) {
                this.closeMobileSidebar();
            }
        });
        } catch (e) {
            console.error('bindEvents error:', e);
        }
    }

    // =========================== MUSIC PLAYER LOGIC ===========================

    async loadTracks() {
        try {
            const r = await fetch('/api/tracks');
            if (!r.ok) throw new Error('tracks HTTP ' + r.status);
            this.tracks = await r.json();
            this.filteredTracks = [...this.tracks];
            try {
                const playlistsResponse = await fetch('/api/playlists');
                this.playlists = playlistsResponse.ok ? await playlistsResponse.json() : [];
            } catch (e) { this.playlists = []; }
            const currentView = document.querySelector('.nav-item.active')?.dataset.view;
            if (currentView === 'home') {
                this.renderHomeContent();
            } else {
                this.renderTracks();
            }
        }
        catch (e) { this.showNotification('Ошибка', 'Не удалось загрузить треки', 'error'); }
    }

    renderTracks(trackList = null, container = null) {
        const tracks = trackList || this.filteredTracks;
        const c = container || this.tracksList;
        const isPlaylistTrack = false;
        if (tracks.length === 0) { c.innerHTML = '<div class="loading" style="justify-content:center;padding:60px;"><span style="margin-left:0;">Треки не найдены</span></div>'; if (!container) this.tracksCount.textContent = '0 треков'; return; }
        c.innerHTML = tracks.map((track, i) => {
            const gi = isPlaylistTrack ? i : this.tracks.indexOf(track);
            const pl = !isPlaylistTrack && this.currentIndex === gi;
            // Cover: gradient object, string URL (external), or fallback
            let coverStyle = 'background: linear-gradient(135deg, #667, #445)';
            let initials = '♫';
            const cov = track.cover;
            if (cov && cov.gradient) {
                coverStyle = `background: ${cov.gradient}`;
                initials = cov.initials || '♫';
            } else if (cov && typeof cov === 'string' && cov.startsWith('data:')) {
                coverStyle = `background-image: url(${cov}); background-size: cover; background-position: center;`;
                initials = '';
            } else if (cov && typeof cov === 'string' && cov.startsWith('http')) {
                coverStyle = `background-image: url(${cov}); background-size: cover; background-position: center;`;
                initials = '';
            } else if (cov && typeof cov === 'string') {
                coverStyle = `background-image: url(${cov}); background-size: cover; background-position: center;`;
                initials = '';
            }
            const onClick = isPlaylistTrack
                ? `player.playPlaylistTrackFromView(${i})`
                : `player.playTrack(${gi})`;
            const menuClick = isPlaylistTrack
                ? `event.stopPropagation();player.showContextMenuPlaylist(event,${i})`
                : `event.stopPropagation();player.showContextMenu(event,${gi},false)`;
            return `<div class="track-item ${pl ? 'playing' : ''}" data-index="${i}" onclick="${onClick}">
                <div class="track-number">${pl && this.isPlaying ? nimbifyEq() : i + 1}</div>
                <div class="track-info-cell"><div class="track-art-small" style="${coverStyle}">${initials}</div>
                <div class="track-meta"><div class="track-name">${this.escapeHtml(track.title)}</div><div class="track-artist-cell">${this.escapeHtml(this._artistAlbumLine(track))}</div></div></div>
                <div class="track-duration">${this.formatTime(track.duration)}</div>
                <button class="track-menu-btn" onclick="${menuClick}" aria-label="Действия с треком">⋮</button></div>`;
        }).join('');
        if (!container) {
            this.tracksCount.textContent = `${tracks.length} ${this._declOfNum(tracks.length, ['трек', 'трека', 'треков'])}`;
        }
    }

    showContextMenu(e, idx, isPT = false) {
        e.stopPropagation();
        if (isPT) { this.currentTrackData = { ...this.currentPlaylistTracks[idx] }; this.currentTrackData.isPlaylistTrack = true; this.currentTrackData.playlistIndex = idx; }
        else { this.currentTrackData = this.tracks[idx]; this.currentTrackData.isPlaylistTrack = false; }
        const likeItem = this.contextMenu.querySelector('[data-action="like"]');
        likeItem.innerHTML = this.currentTrackData.liked
            ? nimbifyIcon('heart') + '<span class="like-text">Удалить из избранного</span>'
            : nimbifyIcon('heart') + '<span class="like-text">В избранное</span>';
        let x = e.pageX; if (x + 220 > window.innerWidth - 20) x -= 220;
        let y = e.pageY; if (y + 280 > window.innerHeight - 20) y = window.innerHeight - 300;
        this.contextMenu.style.left = x + 'px'; this.contextMenu.style.top = y + 'px'; this.contextMenu.classList.add('visible');
        const ch = (e2) => { const item = e2.target.closest('.context-menu-item'); if (item) { this.contextMenu.classList.remove('visible'); this.contextMenu.removeEventListener('click', ch); this.handleContextAction(item.dataset.action); } };
        this.contextMenu.addEventListener('click', ch, { once: true });
    }

    hideContextMenu(e) { if (!e.target.closest('.context-menu')) this.contextMenu.classList.remove('visible'); }

    handleContextAction(a) {
        if (a === 'play') { if (this.currentTrackData?.isPlaylistTrack) this.playPlaylistTrack(this.currentTrackData.playlistIndex); else { const i = this.tracks.indexOf(this.currentTrackData); if (i >= 0) this.playTrack(i); } }
        else if (a === 'play-next') this.showNotification('Добавлено', 'Трек будет следующим', 'success');
        else if (a === 'add-playlist') this.showPlaylistModal();
        else if (a === 'download') this.downloadTrack(this.currentTrackData?.filename);
        else if (a === 'copy-link') { navigator.clipboard.writeText(window.location.origin + '/track/' + (this.currentTrackData?.filename || '')); this.showNotification('Скопировано', 'Ссылка в буфере', 'success'); }
        else if (a === 'info') this.showTrackInfo();
        else if (a === 'like' && this.currentTrackData?.filename) this.toggleLikeTrack(this.currentTrackData.filename, null, false);
    }

    showPlaylistModal() { this.loadPlaylistsForModal(); this.playlistModal.classList.remove('hidden'); }

    async loadPlaylistsForModal() {
        try { const res = await fetch('/api/playlists'); const pl = await res.json(); this.playlistModalBody.innerHTML = pl.length === 0 ? '<p style="color:var(--text-muted);text-align:center;padding:20px;">Нет плейлистов. Создайте первый!</p>' : pl.map(p => `<div class="playlist-option" onclick="player.addToPlaylist('${p.id}')" data-id="${p.id}"><div style="width:40px;height:40px;background:var(--accent-gradient);border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:20px;color:#0b0f0e;">${nimbifyIcon('playlist')}</div><div><div style="font-weight:600;">${this.escapeHtml(p.name)}</div><div style="font-size:12px;color:var(--text-muted);">${p.tracks?.length || 0} треков</div></div></div>`).join(''); }
        catch (e) { this.playlistModalBody.innerHTML = '<p style="color:var(--error);">Ошибка загрузки</p>'; }
    }

    async showCreatePlaylist() { const n = prompt('Название плейлиста:'); if (!n) return; try { await fetch('/api/playlist/create', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: n }) }); this.showNotification('Создано', `Плейлист "${n}" создан`, 'success'); this.playlistModal.classList.add('hidden'); this.loadPlaylists(); } catch (e) { this.showNotification('Ошибка', 'Не удалось создать', 'error'); } }

    async addToPlaylist(pid) {
        if (!this.currentTrackData) return;
        try { const r = await fetch(`/api/playlist/${pid}/add`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ track: { title: this.currentTrackData.title, artist: this.currentTrackData.artist, filename: this.currentTrackData.filename, duration: this.currentTrackData.duration, cover: this.currentTrackData.cover } }) }); const d = await r.json(); if (d.success) { this.showNotification('Добавлено', d.message || 'Трек добавлен', 'success'); this.loadPlaylists(); } }
        catch (e) { this.showNotification('Ошибка', 'Не удалось добавить', 'error'); }
        this.playlistModal.classList.add('hidden');
    }

    showTrackInfo() { if (!this.currentTrackData) return; const t = this.currentTrackData; alert(`${this.escapeHtml(t.title)}\n${this.escapeHtml(t.artist)} — ${this.escapeHtml(t.album || '—')}\n${this.formatTime(t.duration)}`); }

    async search() {
        const q = this.searchInput.value.trim();
        const cv = document.querySelector('.nav-item.active')?.dataset.view;
        if (cv === 'search') {
            this._searchRenderRoot = document.getElementById('searchResults');
            this._setSearchHeader('Поиск музыки', '');
            if (!q) {
                this._searchRenderRoot.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:40px;">Введите запрос — найду артистов, треки и альбомы.</p>';
                return;
            }
            try {
                this._searchRenderRoot.innerHTML = '<div class="loading">Поиск...</div>';
                const r = await fetch(`/api/search/all?q=${encodeURIComponent(q)}`);
                const res = await r.json();
                this._currentSearchData = res;
                this._renderSearchResults(res, this._currentSearchTab || 'all');
            } catch (e) {
                this._searchRenderRoot.innerHTML = '<p style="color:var(--error);">Ошибка поиска</p>';
            }
            return;
        }
        if (!q) this.filteredTracks = [...this.tracks];
        else { try { this.filteredTracks = await (await fetch(`/api/search?q=${encodeURIComponent(q)}`)).json(); } catch (e) { this.filteredTracks = this.tracks; } }
        this.renderTracks();
    }

    async searchHome() {
        const q = document.getElementById('searchInputMain')?.value.trim();
        const resultsSection = document.getElementById('searchResultsSection');
        const librarySection = document.getElementById('tracksLibrarySection');

        if (!q) {
            resultsSection.classList.add('hidden');
            librarySection.classList.remove('hidden');
            return;
        }

        this._setSearchHeader('Результаты поиска');

        try {
            const root = document.getElementById('searchResults');
            root.innerHTML = '<div class="loading">Поиск...</div>';
            resultsSection.classList.remove('hidden');
            librarySection.classList.add('hidden');

            const r = await fetch(`/api/search/all?q=${encodeURIComponent(q)}`);
            const res = await r.json();
            this._currentSearchData = res;
            this._renderSearchResultsHome(res, this._currentSearchTabHome || 'all');
        } catch (e) {
            document.getElementById('searchResults').innerHTML = '<p style="color:var(--error);">Ошибка поиска</p>';
        }
    }

    switchSearchTabHome(tab) {
        this._currentSearchTabHome = tab;
        document.querySelectorAll('.search-tab-inline').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.searchTab === tab);
        });
        if (this._currentSearchData) {
            this._renderSearchResultsHome(this._currentSearchData, tab);
        }
    }

    _renderSearchResultsHome(res, tab) {
        const root = document.getElementById('searchResults');
        const countEl = document.getElementById('searchResultsCount');
        this._setSearchHeader('Результаты поиска');
        const total = (res.local?.length || 0) + (res.artists?.length || 0) + (res.tracks?.length || 0) + (res.albums?.length || 0);
        countEl.textContent = `${total} ${this._declOfNum(total, ['результат', 'результата', 'результатов'])}`;

        if (total === 0) {
            root.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:40px;">Ничего не найдено</p>';
            return;
        }

        this._playableTracks.clear();
        const sections = [];
        const show = (key) => tab === 'all' || tab === key;

        if (show('local') && res.local && res.local.length) {
            sections.push(this._renderSearchLocalSection(res.local, tab === 'all'));
        }
        if (show('artists') && res.artists && res.artists.length) {
            sections.push(this._renderSearchArtistsSection(res.artists, tab === 'all'));
        }
        if (show('tracks') && res.tracks && res.tracks.length) {
            sections.push(this._renderSearchTracksSection(res.tracks, tab === 'all'));
        }
        if (show('albums') && res.albums && res.albums.length) {
            sections.push(this._renderSearchAlbumsSection(res.albums, tab === 'all'));
        }

        root.innerHTML = sections.join('') || '<p style="color:var(--text-muted);text-align:center;padding:40px;">В этой категории ничего не найдено</p>';

        root.querySelectorAll('[data-artist-id]').forEach(el => {
            el.addEventListener('click', (e) => {
                if (e.target.closest('button.search-preview-btn')) return;
                this.openArtist(el.dataset.artistId);
            });
        });
        root.querySelectorAll('[data-album-id]').forEach(el => {
            el.addEventListener('click', (e) => {
                if (e.target.closest('button.search-preview-btn')) return;
                this.openAlbum(el.dataset.albumId);
            });
        });
        root.querySelectorAll('[data-local-filename]').forEach(el => {
            el.addEventListener('click', () => {
                const idx = this.tracks.findIndex(t => t.filename === el.dataset.localFilename);
                if (idx >= 0) this.playTrack(idx);
            });
        });
        this._bindPlayButtons(root);
    }

    _renderSearchResults(res, tab) {
        const root = document.getElementById('searchResults');
        const countEl = document.getElementById('searchResultsCount') || document.getElementById('searchCount');
        const total = (res.local?.length || 0) + (res.artists?.length || 0) + (res.tracks?.length || 0) + (res.albums?.length || 0);
        if (countEl) countEl.textContent = `${total} ${this._declOfNum(total, ['результат', 'результата', 'результатов'])}`;

        if (total === 0) {
            root.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:40px;">Ничего не найдено</p>';
            return;
        }

        this._playableTracks.clear();
        const sections = [];
        const show = (key) => tab === 'all' || tab === key;

        if (show('local') && res.local && res.local.length) {
            sections.push(this._renderSearchLocalSection(res.local, tab === 'all'));
        }
        if (show('artists') && res.artists && res.artists.length) {
            sections.push(this._renderSearchArtistsSection(res.artists, tab === 'all'));
        }
        if (show('tracks') && res.tracks && res.tracks.length) {
            sections.push(this._renderSearchTracksSection(res.tracks, tab === 'all'));
        }
        if (show('albums') && res.albums && res.albums.length) {
            sections.push(this._renderSearchAlbumsSection(res.albums, tab === 'all'));
        }

        root.innerHTML = sections.join('') || '<p style="color:var(--text-muted);text-align:center;padding:40px;">В этой категории ничего не найдено</p>';

        // Wire up dynamic elements
        root.querySelectorAll('[data-artist-id]').forEach(el => {
            el.addEventListener('click', (e) => {
                if (e.target.closest('button.search-preview-btn')) return;
                this.openArtist(el.dataset.artistId);
            });
        });
        root.querySelectorAll('[data-album-id]').forEach(el => {
            el.addEventListener('click', (e) => {
                if (e.target.closest('button.search-preview-btn')) return;
                this.openAlbum(el.dataset.albumId);
            });
        });
        root.querySelectorAll('[data-local-filename]').forEach(el => {
            el.addEventListener('click', () => {
                const idx = this.tracks.findIndex(t => t.filename === el.dataset.localFilename);
                if (idx >= 0) this.playTrack(idx);
            });
        });
        this._bindPlayButtons(root);
    }

    _declOfNum(n, titles) {
        const cases = [2, 0, 1, 1, 1, 2];
        return titles[(n % 100 > 4 && n % 100 < 20) ? 2 : cases[(n % 10 < 5) ? n % 10 : 5]];
    }

    _renderSearchLocalSection(items, compact) {
        const visible = compact ? items.slice(0, 5) : items;
        return `
            <div class="search-section">
                <div class="search-section-header">
                    <h3>Моя музыка <span class="search-section-count">${items.length}</span></h3>
                    ${compact && items.length > 5 ? `<button class="search-more-btn" onclick="player.switchSearchTabHome('local')">Показать все →</button>` : ''}
                </div>
                <div class="search-tracks-grid">
                    ${visible.map(t => {
                        const cov = t.cover;
                        let coverStyle = '';
                        let coverText = '';
                        if (cov && cov.gradient) {
                            coverStyle = `background:${cov.gradient};`;
                            coverText = this.escapeHtml(cov.initials || '♫');
                        } else if (typeof cov === 'string' && cov) {
                            coverStyle = `background-image:url(${this.escapeCssUrl(cov)});background-size:cover;background-position:center;`;
                        } else {
                            coverText = '<span class="search-cover-fallback">♪</span>';
                        }
                        return `
                        <div class="search-result-item" data-local-filename="${this.escapeHtml(t.filename)}">
                            <div class="search-result-cover" style="${coverStyle}">${coverText}</div>
                            <div class="search-result-info">
                                <div class="search-result-title">${this.escapeHtml(t.title)}</div>
                                <div class="search-result-artist">${this.escapeHtml(this._artistAlbumLine(t))}</div>
                            </div>
                            <span class="search-source-badge source-local">В библиотеке</span>
                            <div class="track-duration">${this.formatTime(t.duration)}</div>
                        </div>
                    `;
                    }).join('')}
                </div>
            </div>
        `;
    }

    _renderSearchArtistsSection(items, compact) {
        const visible = compact ? items.slice(0, 8) : items;
        return `
            <div class="search-section">
                <div class="search-section-header">
                    <h3>Артисты <span class="search-section-count">${items.length}</span></h3>
                    ${compact && items.length > 8 ? `<button class="search-more-btn" onclick="player.switchSearchTabHome('artists')">Показать все →</button>` : ''}
                </div>
                <div class="search-artists-grid">
                    ${visible.map(a => `
                        <div class="search-artist-card" data-artist-id="${a.id}" title="${this.escapeHtml(a.name)}">
                            <div class="search-artist-picture" style="background-image:url(${a.picture || ''})">${!a.picture ? nimbifyIcon('user', 'icon icon-lg') : ''}</div>
                            <div class="search-artist-name">${this.escapeHtml(a.name)}</div>
                            <div class="search-artist-meta">${this._formatFans(a.fans)} • ${a.albums_count} альб.</div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }

    _renderSearchTracksSection(items, compact) {
        const visible = compact ? items.slice(0, 10) : items;
        return `
            <div class="search-section">
                <div class="search-section-header">
                    <h3>Треки <span class="search-section-count">${items.length}</span></h3>
                    ${compact && items.length > 10 ? `<button class="search-more-btn" onclick="player.switchSearchTabHome('tracks')">Показать все →</button>` : ''}
                </div>
                <div class="search-tracks-grid">
                    ${visible.map(t => this._renderTrackRow(t)).join('')}
                </div>
            </div>
        `;
    }

    _renderSearchAlbumsSection(items, compact) {
        const visible = compact ? items.slice(0, 6) : items;
        return `
            <div class="search-section">
                <div class="search-section-header">
                    <h3>Альбомы <span class="search-section-count">${items.length}</span></h3>
                    ${compact && items.length > 6 ? `<button class="search-more-btn" onclick="player.switchSearchTabHome('albums')">Показать все →</button>` : ''}
                </div>
                <div class="search-albums-grid">
                    ${visible.map(a => `
                        <div class="search-album-card" data-album-id="${a.id}" title="${this.escapeHtml(a.title)}">
                            <div class="search-album-cover" style="background-image:url(${a.cover || ''})">${!a.cover ? nimbifyIcon('disc', 'icon icon-lg') : ''}</div>
                            <div class="search-album-title">${this.escapeHtml(a.title)}</div>
                            <div class="search-album-artist">${this.escapeHtml(a.artist)}</div>
                            <div class="search-album-meta">${a.tracks_count} тр.${a.release_date ? ' • ' + (a.release_date.split('-')[0] || '') : ''}</div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }

    _renderTrackRow(t) {
        const local = t.local_match && t.local_match.filename ? t.local_match : null;
        const playable = !!(local || t.preview);
        let playKey = '';
        if (playable) {
            playKey = `trk_${++this._playableSeq}`;
            this._playableTracks.set(playKey, t);
        }
        const playButton = playable
            ? `<button class="search-preview-btn" data-play-key="${playKey}" title="${local ? 'Играть из библиотеки' : 'Превью 30 секунд'}" aria-label="${local ? 'Играть из библиотеки' : 'Превью'}">${nimbifyIcon('play', 'icon icon-sm')}</button>`
            : '<span class="search-preview-btn disabled" title="Нет локального файла и превью">—</span>';
        let sourceBadge = '';
        if (local) {
            sourceBadge = '<span class="search-source-badge source-local">В библиотеке</span>';
        } else if (t.source === 'deezer') {
            sourceBadge = '<span class="search-source-badge source-deezer">Deezer</span>';
        } else if (t.source === 'itunes') {
            sourceBadge = '<span class="search-source-badge source-itunes">iTunes</span>';
        }
        const artistLink = t.artist_id
            ? `<span class="search-result-artist clickable" data-artist-id="${t.artist_id}">${this.escapeHtml(t.artist)}</span>`
            : `<span class="search-result-artist">${this.escapeHtml(t.artist)}</span>`;
        const cov = t.cover;
        let coverStyle = '';
        let coverText = '';
        if (cov && cov.gradient) {
            coverStyle = `background:${cov.gradient};`;
            coverText = this.escapeHtml(cov.initials || '♫');
        } else if (typeof cov === 'string' && cov) {
            coverStyle = `background-image:url(${this.escapeCssUrl(cov)});background-size:cover;background-position:center;`;
        } else {
            coverText = '<span class="search-cover-fallback">♪</span>';
        }
        return `
            <div class="search-result-item">
                <div class="search-result-cover" style="${coverStyle}">${coverText}</div>
                <div class="search-result-info">
                    <div class="search-result-title">${this.escapeHtml(t.title)}</div>
                    ${artistLink}
                </div>
                ${sourceBadge}
                <div class="track-duration">${this.formatTime(t.duration)}</div>
                ${playButton}
            </div>
        `;
    }

    _bindPlayButtons(root) {
        if (!root) return;
        root.querySelectorAll('[data-play-key]').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                const track = this._playableTracks.get(btn.dataset.playKey);
                if (track) this.playSearchTrack(track);
            });
        });
    }

    _formatFans(n) {
        if (!n) return '0 фанов';
        if (n >= 1e6) return (n / 1e6).toFixed(1).replace('.0', '') + 'M фанов';
        if (n >= 1e3) return (n / 1e3).toFixed(1).replace('.0', '') + 'K фанов';
        return n + ' фанов';
    }

    switchSearchTab(tab) {
        this._currentSearchTab = tab;
        document.querySelectorAll('.search-tab').forEach(b => b.classList.toggle('active', b.dataset.searchTab === tab));
        if (this._currentSearchData) this._renderSearchResults(this._currentSearchData, tab);
    }

    _setSearchHeader(title, count) {
        const titleEl = document.getElementById('searchResultsTitle') || document.getElementById('searchTitle');
        const countEl = document.getElementById('searchResultsCount') || document.getElementById('searchCount');
        if (titleEl && title !== undefined) titleEl.textContent = title;
        if (countEl && count !== undefined) countEl.textContent = count;
    }

    backToSearch() {
        const main = document.getElementById('searchInputMain');
        if (main && main.value.trim() && document.getElementById('searchResultsSection')) {
            this.searchHome();
            return;
        }
        this.search();
    }

    backFromAlbum() {
        if (this._albumFromSearch) {
            this.backToSearch();
            return;
        }
        document.getElementById('searchResultsSection')?.classList.add('hidden');
        document.getElementById('tracksLibrarySection')?.classList.remove('hidden');
    }

    async openArtist(artistId) {
        const root = document.getElementById('searchResults');
        try {
            root.innerHTML = '<div class="loading">Загружаю артиста...</div>';
            const r = await fetch(`/api/artist/${artistId}`);
            if (!r.ok) throw new Error('not found');
            const data = await r.json();
            const resultsSection = document.getElementById('searchResultsSection');
            if (resultsSection) resultsSection.classList.remove('hidden');
            this._setSearchHeader('Исполнитель', `${this._formatFans(data.fans)} • ${data.albums_count} альбомов`);
            this._playableTracks.clear();
            root.innerHTML = `
                <div class="artist-page">
                    <div class="artist-hero">
                        <div class="artist-hero-cover" style="background-image:url(${data.picture || ''})">${!data.picture ? nimbifyIcon('user', 'icon icon-lg') : ''}</div>
                        <div class="artist-hero-overlay">
                            <div class="artist-hero-name">${this.escapeHtml(data.name)}</div>
                            <div class="artist-hero-meta">${this._formatFans(data.fans)} • ${data.albums_count} альбомов</div>
                            <button class="artist-back-btn" onclick="player.backToSearch()">← К результатам</button>
                        </div>
                    </div>
                    ${data.top_tracks && data.top_tracks.length ? `
                        <div class="search-section">
                            <div class="search-section-header"><h3>Популярные треки</h3></div>
                            <div class="search-tracks-grid">${data.top_tracks.map(t => this._renderTrackRow(t)).join('')}</div>
                        </div>` : ''}
                    ${data.albums && data.albums.length ? `
                        <div class="search-section">
                            <div class="search-section-header"><h3>Альбомы</h3></div>
                            <div class="search-albums-grid">${data.albums.map(a => `
                                <div class="search-album-card" data-album-id="${a.id}" title="${this.escapeHtml(a.title)}">
                                    <div class="search-album-cover" style="background-image:url(${a.cover || ''})">${!a.cover ? nimbifyIcon('disc', 'icon icon-lg') : ''}</div>
                                    <div class="search-album-title">${this.escapeHtml(a.title)}</div>
                                    <div class="search-album-meta">${a.tracks_count} тр.${a.release_date ? ' • ' + (a.release_date.split('-')[0] || '') : ''}</div>
                                </div>`).join('')}
                            </div>
                        </div>` : ''}
                    ${data.related && data.related.length ? `
                        <div class="search-section">
                            <div class="search-section-header"><h3>Похожие артисты</h3></div>
                            <div class="search-artists-grid">${data.related.map(a => `
                                <div class="search-artist-card" data-artist-id="${a.id}" title="${this.escapeHtml(a.name)}">
                                    <div class="search-artist-picture" style="background-image:url(${a.picture || ''})">${!a.picture ? nimbifyIcon('user', 'icon icon-lg') : ''}</div>
                                    <div class="search-artist-name">${this.escapeHtml(a.name)}</div>
                                    <div class="search-artist-meta">${this._formatFans(a.fans)}</div>
                                </div>`).join('')}
                            </div>
                        </div>` : ''}
                </div>
            `;
            root.querySelectorAll('[data-artist-id]').forEach(el => el.addEventListener('click', (e) => {
                if (e.target.closest('.search-preview-btn') || e.target.closest('.artist-back-btn')) return;
                this.openArtist(el.dataset.artistId);
            }));
            root.querySelectorAll('[data-album-id]').forEach(el => el.addEventListener('click', () => this.openAlbum(el.dataset.albumId)));
            this._bindPlayButtons(root);
        } catch (e) {
            root.innerHTML = '<p style="color:var(--error);text-align:center;padding:40px;">Не удалось загрузить артиста</p>';
        }
    }

    playPreview(url, title, artist, cover, sourceLabel) {
        if (!url) return;
        const source = sourceLabel || 'Deezer';
        this.currentTrackData = { title, artist, cover, preview: url, external: true, playback_source: source };
        this._updateLocalNowPlaying({ action: 'pause' });
        this.audio.src = url;
        this.audio.load();
        this.trackTitle.textContent = title;
        this.trackArtist.textContent = artist;
        if (cover) this._setTrackArt(cover);
        this.audio.play().then(() => { this.isPlaying = true; this._syncPlaybackUI(); }).catch(() => {});
        this.initVisualizer();
        this.showNotification(`${source} · 30 секунд`, `${title} — ${artist}`, 'success');
    }

    async playSearchTrack(t) {
        if (!t) return;
        let match = t.local_match && t.local_match.filename ? t.local_match : null;
        if (!match && t.title && t.artist) {
            try {
                const params = new URLSearchParams({
                    title: t.title,
                    artist: t.artist,
                    duration: String(t.duration || '')
                });
                const r = await fetch('/api/local/match?' + params.toString());
                if (r.ok) {
                    const data = await r.json();
                    match = data && data.match ? data.match : null;
                }
            } catch (e) {
                console.warn('Local match failed:', e);
            }
        }
        if (match) {
            this.playLocalMatch(match);
            return;
        }
        if (t.preview) {
            this.playPreview(t.preview, t.title, t.artist, t.cover, 'Deezer');
            return;
        }
        // Fallback preview from the Apple Music / iTunes catalog
        if (t.title && t.artist) {
            try {
                const q = `${t.artist} ${t.title}`.trim();
                const r = await fetch(`/api/search/online?q=${encodeURIComponent(q)}&limit=5`);
                const results = r.ok ? await r.json() : [];
                const nt = String(t.title || '').toLowerCase().trim();
                const na = String(t.artist || '').toLowerCase().trim();
                const candidate = results.find(x => x.preview && (() => {
                    const xt = String(x.title || '').toLowerCase();
                    const xa = String(x.artist || '').toLowerCase();
                    const titleOk = !nt || xt.includes(nt) || nt.includes(xt);
                    const artistOk = !na || xa.includes(na) || na.includes(xa);
                    return titleOk && artistOk;
                })()) || results.find(x => x.preview);
                if (candidate) {
                    this.playPreview(candidate.preview, candidate.title || t.title, candidate.artist || t.artist, candidate.cover || t.cover, 'Apple Music');
                    return;
                }
            } catch (e) {
                console.warn('Preview fallback failed:', e);
            }
        }
        this.showNotification('Недоступно', 'Для этого трека нет локального файла или превью', 'warning');
    }

    playLocalMatch(match) {
        if (!match || !match.filename) return;
        const idx = this.tracks.findIndex(t => t.filename === match.filename);
        if (idx >= 0) {
            this.tracks[idx] = { ...this.tracks[idx], ...match };
            this.playTrack(idx);
            return;
        }
        this.currentIndex = -1;
        this.currentTrackData = { ...match, isPlaylistTrack: false };
        this.audio.src = `/music/${encodeURIComponent(match.filename)}`;
        this.audio.load();
        this.trackTitle.textContent = match.title || match.filename;
        this.trackArtist.textContent = this._artistAlbumLine(match);
        this._setTrackArt(match.cover);
        this.updateLikeButton(!!match.liked);
        this.play();
        this.initVisualizer();
        fetch('/api/play', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filename: match.filename })
        }).then(r => r.ok ? r.json() : null).then(data => {
            if (data && typeof data.playCount !== 'undefined') match.playCount = data.playCount;
        }).catch(() => {});
        this._updateLocalNowPlaying(match);
        this.showNotification('Играет из библиотеки', `${match.title || ''} — ${match.artist || ''}`, 'success');
    }

    playTrack(index) {
        if (index < 0 || index >= this.tracks.length) return;
        this.currentIndex = index;
        const t = this.tracks[index];
        this.currentTrackData = t;
        this.currentTrackData.isPlaylistTrack = false;
        this.audio.src = `/music/${encodeURIComponent(t.filename)}`;
        this.audio.load();
        this.trackTitle.textContent = t.title;
        this.trackArtist.textContent = this._artistAlbumLine(t);
        this._setTrackArt(t.cover);
        this.updateLikeButton(t.liked);
        this.play();
        this.renderTracks();
        this.initVisualizer();
        fetch('/api/play', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ filename: t.filename })
        }).then(r => r.ok ? r.json() : null).then(data => {
            if (data) t.playCount = data.playCount;
        }).catch(() => {});
        this._updateLocalNowPlaying(t);
        this.showNotification('Сейчас играет', `${t.title} — ${t.artist}`, 'success');
    }

    showContextMenuPlaylist(e, idx) {
        e.stopPropagation();
        this.currentTrackData = { ...this.currentPlaylistTracks[idx] };
        this.currentTrackData.isPlaylistTrack = true;
        this.currentTrackData.playlistIndex = idx;
        this.contextMenu.querySelector('[data-action="like"]').innerHTML =
            nimbifyIcon('heart') + '<span class="like-text">Удалить из избранного</span>';
        let x = e.pageX; if (x + 220 > window.innerWidth - 20) x -= 220;
        let y = e.pageY; if (y + 280 > window.innerHeight - 20) y = window.innerHeight - 300;
        this.contextMenu.style.left = x + 'px';
        this.contextMenu.style.top = y + 'px';
        this.contextMenu.classList.add('visible');
        const ch = (e2) => {
            const item = e2.target.closest('.context-menu-item');
            if (item) { this.contextMenu.classList.remove('visible'); this.contextMenu.removeEventListener('click', ch); this.handleContextAction(item.dataset.action); }
        };
        this.contextMenu.addEventListener('click', ch, { once: true });
    }

    async playPlaylistTrackFromView(idx) {
        if (idx < 0 || idx >= this.currentPlaylistTracks.length) return;
        const t = this.currentPlaylistTracks[idx];
        this.currentTrackData = { ...t };

        // External tracks go through the same chain: local file → Deezer → Apple Music
        if (t.external && (!t.filename || t.filename === null)) {
            await this.playSearchTrack(t);
            return;
        }

        // Local track — play from library
        const lt = this.tracks.find(t2 => t2.filename === t.filename);
        if (lt) {
            this.currentIndex = this.tracks.indexOf(lt);
            this.audio.src = `/music/${encodeURIComponent(lt.filename)}`;
            this.audio.load();
            this.trackTitle.textContent = lt.title;
            this.trackArtist.textContent = this._artistAlbumLine(lt);
            this._setTrackArt(lt.cover);
            this.updateLikeButton(lt.liked);
            this.play();
            this.initVisualizer();
            return;
        }

        // External with path (from M3U file)
        if (t.path) {
            this.audio.src = t.path;
            this.trackTitle.textContent = t.title;
            this.trackArtist.textContent = this._artistAlbumLine(t);
            this._setTrackArt(t.cover);
            this.audio.load();
            this.play();
            this.initVisualizer();
            return;
        }

        this.showNotification('Недоступно', `Нет локального файла для "${t.title}"`, 'warning');
    }

    playPlaylistTrack(idx) { if (idx < 0 || idx >= this.currentPlaylistTracks.length) return; this.playPlaylistTrackFromView(idx); }

    _setTrackArt(c) { if (c && c.gradient) { this.trackArt.style.background = c.gradient; this.trackArt.textContent = c.initials || '♫'; } else if (c && typeof c === 'string' && (c.startsWith('http') || c.startsWith('data:'))) { this.trackArt.style.backgroundImage = `url(${c})`; this.trackArt.style.backgroundSize = 'cover'; this.trackArt.style.backgroundPosition = 'center'; this.trackArt.innerHTML = ''; } else if (c && typeof c === 'string') { this.trackArt.style.backgroundImage = `url(${c})`; this.trackArt.style.backgroundSize = 'cover'; this.trackArt.style.backgroundPosition = 'center'; this.trackArt.innerHTML = ''; } else { this.trackArt.style.background = 'linear-gradient(135deg,#667,#445)'; this.trackArt.textContent = '♫'; } }

    _artistAlbumLine(item) {
        const artist = (item && item.artist) ? String(item.artist).trim() : '';
        const rawAlbum = (item && item.album) ? String(item.album).trim() : '';
        const album = rawAlbum && rawAlbum !== 'Неизвестный альбом' ? rawAlbum : '';
        if (artist && album) return `${artist} · ${album}`;
        return artist || album;
    }

    togglePlay() { if (this.currentIndex === -1 && this.tracks.length > 0) { this.playTrack(0); return; } this.isPlaying ? this.pause() : this.play(); }

    _syncPlaybackUI() {
        const playing = !!this.isPlaying;
        document.body.classList.toggle('is-playing', playing);
        if (this.playIcon) this.playIcon.innerHTML = nimbifyIcon(playing ? 'pause' : 'play');
        if (this.playBtn) {
            this.playBtn.title = playing ? 'Пауза' : 'Воспроизвести';
            this.playBtn.setAttribute('aria-label', this.playBtn.title);
        }
    }

    play() { this.audio.play().then(() => { this.isPlaying = true; this._syncPlaybackUI(); this.renderTracks(); }).catch(() => {}); }
    pause() { this.audio.pause(); this.isPlaying = false; this._syncPlaybackUI(); this.renderTracks(); this._updateLocalNowPlaying({ action: 'pause' }); }
    playPrev() { if (this.audio.currentTime > 3) { this.audio.currentTime = 0; return; } let i = this.currentIndex - 1; this.playTrack(i < 0 ? this.tracks.length - 1 : i); }
    playNext() { let i = this.isShuffle ? Math.floor(Math.random() * this.tracks.length) : this.currentIndex + 1; this.playTrack(i >= this.tracks.length ? 0 : i); }
    handleTrackEnd() { if (this.repeatMode === 2) { this.audio.currentTime = 0; this.play(); } else if (this.repeatMode === 1 || this.currentIndex < this.tracks.length - 1) this.playNext(); else this.pause(); }
    updateProgress() {
        if (!this.audio.duration) return;
        this.progressBarFill.style.width = `${(this.audio.currentTime / this.audio.duration) * 100}%`;
        this.currentTimeEl.textContent = this.formatTime(this.audio.currentTime);
    }
    updateDuration() { this.totalTimeEl.textContent = this.formatTime(this.audio.duration); }
    seek(e) { this.audio.currentTime = ((e.clientX - this.progressBarWrapper.getBoundingClientRect().left) / this.progressBarWrapper.getBoundingClientRect().width) * this.audio.duration; }
    setVolume(v) { this.audio.volume = v / 100; this.updateVolumeIcon(v); }
    toggleMute() { if (this.audio.volume > 0) { this.audio.dataset._pv = this.audio.volume; this.audio.volume = 0; this.volumeSlider.value = 0; this.updateVolumeIcon(0); } else { const pv = parseFloat(this.audio.dataset._pv) || 0.8; this.audio.volume = pv; this.volumeSlider.value = pv * 100; this.updateVolumeIcon(pv * 100); } }
    updateVolumeIcon(v) { this.volumeIcon.innerHTML = nimbifyIcon(v == 0 ? 'volume-mute' : v < 50 ? 'volume-low' : 'volume'); }

    async toggleLike() { if (this.currentIndex === -1) return; await this.toggleLikeTrack(this.tracks[this.currentIndex].filename, null, true); }

    async toggleLikeTrack(fn, btn, isCurrent) {
        try { const r = await (await fetch('/api/like', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ filename: fn }) })).json(); const t = this.tracks.find(t => t.filename === fn); if (t) t.liked = r.liked; if (btn) { btn.innerHTML = nimbifyIcon('heart'); btn.classList.toggle('liked', r.liked); } if (isCurrent) this.updateLikeButton(r.liked); this.renderTracks(); this.loadStats(); this.showNotification(r.liked ? 'Добавлено в любимые' : 'Удалено из любимых', '', 'success'); } catch (e) { this.showNotification('Ошибка', 'Не удалось', 'error'); }
    }
    updateLikeButton(l) { this.likeBtn.innerHTML = `<span>${nimbifyIcon('heart')}</span>`; this.likeBtn.classList.toggle('liked', l); this.likeBtn.title = l ? 'Убрать из избранного' : 'В избранное'; this.likeBtn.setAttribute('aria-label', this.likeBtn.title); }

    toggleShuffle() { this.isShuffle = !this.isShuffle; this.shuffleBtn.classList.toggle('active', this.isShuffle); this.showNotification(this.isShuffle ? 'Перемешивание вкл' : 'Перемешивание выкл', '', 'success'); }

    toggleRepeat() { this.repeatMode = (this.repeatMode + 1) % 3; const icons = ['repeat', 'repeat-one', 'repeat'], labels = ['Повтор выкл', 'Повтор трека', 'Повтор всех']; this.repeatBtn.innerHTML = nimbifyIcon(icons[this.repeatMode]); this.repeatBtn.classList.toggle('active', this.repeatMode > 0); this.repeatBtn.title = labels[this.repeatMode]; this.repeatBtn.setAttribute('aria-label', labels[this.repeatMode]); this.showNotification(labels[this.repeatMode], '', 'success'); }


    switchView(view) {
        document.body.classList.toggle('view-home', view === 'home');
        document.querySelectorAll('.nav-item').forEach(item => item.classList.toggle('active', item.dataset.view === view));
        const m = {
            homeView: view === 'home',
            favoritesView: view === 'favorites',
            playlistsView: view === 'playlists',
            importView: view === 'import',
            uploadView: view === 'upload'
        };
        Object.entries(m).forEach(([id, v]) => document.getElementById(id).classList.toggle('hidden', !v));
        if (view === 'home') {
            this.viewTitle.textContent = 'Вся коллекция';
            this.filteredTracks = [...this.tracks];
            document.getElementById('searchResultsSection').classList.add('hidden');
            document.getElementById('homeContentSection').classList.remove('hidden');
            this.renderHomeContent();
        }
        else if (view === 'favorites') { this.renderTracks(this.tracks.filter(t => t.liked), this.favoritesList); document.getElementById('favoritesCount').textContent = `${this.tracks.filter(t => t.liked).length} треков`; }
        else if (view === 'playlists') this.loadPlaylists();
        else if (view === 'upload') this.renderUploadView();
    }

    renderHomeContent() {
        const time = new Date().getHours();
        let greeting = 'Добро пожаловать в Nimbify';
        if (time < 6) greeting = 'Доброй ночи';
        else if (time < 12) greeting = 'Доброе утро';
        else if (time < 18) greeting = 'Добрый день';
        else greeting = 'Добрый вечер';
        document.getElementById('greetingText').textContent = greeting;
        const likedCount = this.tracks.filter(t => t.liked).length;
        const totalHours = Math.round(this.tracks.reduce((s, t) => s + (t.duration || 0), 0) / 3600);
        const playlistCount = this.playlists?.length || 0;
        document.getElementById('heroStatTracks').querySelector('b').textContent = this.tracks.length;
        document.getElementById('heroStatLikes').querySelector('b').textContent = likedCount;
        document.getElementById('heroStatPlaylists').querySelector('b').textContent = playlistCount;
        document.getElementById('heroStatHours').querySelector('b').textContent = totalHours;
        // favorites section
        const liked = this.tracks.filter(t => t.liked).slice(0, 12);
        const favSection = document.getElementById('favoritesSection');
        if (liked.length > 0) { favSection.style.display = 'block'; this.renderHomeTrackGrid(liked, 'favoriteTracks'); }
        else { favSection.style.display = 'none'; }
        const recent = [...this.tracks]
            .sort((a, b) => new Date(b.addedDate || 0) - new Date(a.addedDate || 0))
            .slice(0, 12);
        this.renderHomeTrackGrid(recent, 'recentTracks');
        const top = [...this.tracks].sort((a, b) => (b.playCount || 0) - (a.playCount || 0)).slice(0, 12);
        this.renderHomeTrackGrid(top, 'topTracks');
        this.renderRecommendations();
        this.loadWeeklyReleases();
        this.renderTracks(this.tracks);
    }

    async loadWeeklyReleases(force) {
        const section = document.getElementById('newReleasesSection');
        const container = document.getElementById('newReleasesTracks');
        const note = document.getElementById('newReleasesNote');
        if (!container) return;
        if (this._releasesCache && !force) { this._renderReleases(this._releasesCache); return; }
        try {
            const res = await fetch('/api/releases/week');
            if (!res.ok) throw new Error('HTTP ' + res.status);
            const data = await res.json();
            this._releasesCache = data;
            this._renderReleases(data);
        } catch (e) {
            container.innerHTML = '<p style="color:var(--text-muted);padding:16px;">Новинки временно недоступны</p>';
        }
    }

    _renderReleases(data) {
        const container = document.getElementById('newReleasesTracks');
        const note = document.getElementById('newReleasesNote');
        const section = document.getElementById('newReleasesSection');
        const weekly = Array.isArray(data.this_week) ? data.this_week : [];
        const recent = Array.isArray(data.recent) ? data.recent : [];
        let items = weekly;
        if (!items || items.length === 0) { section.style.display = 'none'; return; }
        section.style.display = 'block';
        note.textContent = 'Релизы за последние 7 дней';
        note.classList.remove('hidden');
        container.innerHTML = items.map(al => {
            const img = al.cover ? this.escapeCssUrl(al.cover) : '';
            const style = img ? 'background-image: url(' + img + ')' : 'background: linear-gradient(135deg,#667,#445)';
            return '<div class="release-card" data-release-id="' + al.id + '" title="' + this.escapeHtml(al.title) + '">' +
                '<div class="release-art" style="' + style + '">' +
                '<button class="release-play" data-album-id="' + al.id + '" aria-label="Слушать">' + nimbifyIcon('play', 'icon icon-sm') + '</button>' +
                '</div>' +
                '<div class="release-title">' + this.escapeHtml(al.title) + '</div>' +
                '<div class="release-artist">' + this.escapeHtml(al.artist) + '</div>' +
                '<div class="release-date">' + this.escapeHtml(al.release_date || '') + '</div>' +
                '</div>';
        }).join('');
        container.querySelectorAll('.release-play').forEach(btn => {
            btn.addEventListener('click', (e) => { e.stopPropagation(); this.openAlbum(btn.dataset.albumId); });
        });
        container.querySelectorAll('.release-card').forEach(card => {
            card.addEventListener('click', () => this.openAlbum(card.dataset.releaseId));
        });
    }

    async openAlbum(albumId) {
        try {
            const r = await fetch('/api/album/' + albumId);
            if (!r.ok) throw new Error('not found');
            const al = await r.json();
            if (!al || !al.tracks) { this.showNotification('Ошибка', 'Альбом не найден', 'error'); return; }
            const resultsSection = document.getElementById('searchResultsSection');
            const libSection = document.getElementById('tracksLibrarySection');
            const root = document.getElementById('searchResults');
            if (resultsSection && root) {
                const fromSearch = !resultsSection.classList.contains('hidden') && !!document.getElementById('searchInputMain')?.value.trim();
                this._albumFromSearch = fromSearch;
                resultsSection.classList.remove('hidden');
                if (libSection) libSection.classList.add('hidden');
                root.innerHTML = '';
                const titleEl = document.getElementById('searchResultsTitle');
                if (titleEl) titleEl.textContent = 'Альбом';
                const countEl = document.getElementById('searchResultsCount');
                if (countEl) countEl.textContent = al.artist + ' • ' + al.tracks.length + ' треков';
                const wrap = document.createElement('div');
                wrap.className = 'album-page';
                const hero = document.createElement('div');
                hero.className = 'album-hero';
                const cover = document.createElement('div');
                cover.className = 'album-hero-cover';
                if (al.cover) cover.style.backgroundImage = 'url(' + this.escapeCssUrl(al.cover) + ')';
                else cover.innerHTML = nimbifyIcon('disc', 'icon icon-lg');
                const info = document.createElement('div');
                info.className = 'album-hero-info';
                const h2 = document.createElement('h2');
                h2.textContent = al.title;
                const ar = document.createElement('p');
                ar.textContent = al.artist;
                const back = document.createElement('button');
                back.className = 'artist-back-btn';
                back.textContent = fromSearch ? '← К результатам' : '← На главную';
                back.addEventListener('click', () => this.backFromAlbum());
                info.appendChild(h2); info.appendChild(ar); info.appendChild(back);
                hero.appendChild(cover); hero.appendChild(info);
                wrap.appendChild(hero);
                const list = document.createElement('div');
                list.className = 'album-tracks';
                (al.tracks || []).forEach((tr, i) => {
                    const row = document.createElement('div');
                    row.className = 'track-item';
                    const local = tr.local_match && tr.local_match.filename ? tr.local_match : null;
                    const canPlay = !!(local || tr.preview || (tr.title && tr.artist));
                    row.innerHTML = '<div class="track-number">' + (i + 1) + '</div>' +
                        '<div class="track-info-cell"><div class="track-name">' + this.escapeHtml(tr.title || '') + '</div>' +
                        '<div class="track-artist-cell">' + this.escapeHtml(tr.artist || '') + '</div></div>' +
                        (canPlay ? '<button class="preview-btn" aria-label="' + (local ? 'Играть из библиотеки' : 'Слушать') + '">' + nimbifyIcon('play', 'icon icon-sm') + '</button>' : '');
                    if (canPlay) {
                        const btn = row.querySelector('.preview-btn');
                        const playRow = (e) => {
                            if (e) e.stopPropagation();
                            if (local) this.playLocalMatch(local);
                            else this.playSearchTrack(tr);
                        };
                        btn.addEventListener('click', playRow);
                        row.addEventListener('click', playRow);
                    }
                    list.appendChild(row);
                });
                wrap.appendChild(list);
                root.appendChild(wrap);
                resultsSection.scrollIntoView({ behavior: 'smooth' });
            } else {
                this.showNotification(al.title, al.artist + ' — ' + al.tracks.length + ' треков', 'info');
            }
        } catch (e) {
            this.showNotification('Ошибка', 'Не удалось открыть альбом', 'error');
        }
    }

    renderRecommendations() {
        if (this.tracks.length < 3) {
            document.getElementById('recommendationsSection').style.display = 'none';
            return;
        }
        const liked = this.tracks.filter(t => t.liked);
        let recommendations = [];
        if (liked.length > 0) {
            const likedArtists = [...new Set(liked.map(t => t.artist.toLowerCase()))];
            recommendations = this.tracks.filter(t => !t.liked && likedArtists.some(a => t.artist.toLowerCase().includes(a)));
        }
        if (recommendations.length < 3) {
        const recent = [...this.tracks]
            .sort((a, b) => new Date(b.addedDate || 0) - new Date(a.addedDate || 0))
            .slice(0, 10)
            .map(t => (t.artist || '').toLowerCase());
            recommendations = this.tracks.filter(t => !t.liked && recent.some(a => t.artist.toLowerCase().includes(a)));
        }
        if (recommendations.length < 3) {
            recommendations = this.tracks.filter(t => !t.liked && (t.playCount || 0) > 0).sort(() => Math.random() - 0.5);
        }
        recommendations = recommendations.slice(0, 12);
        if (recommendations.length === 0) {
            document.getElementById('recommendationsSection').style.display = 'none';
            return;
        }
        this.renderHomeTrackGrid(recommendations, 'recommendationTracks');
        const hint = liked.length > 0 ? 'На основе твоих избранных' : 'Случайные рекомендации';
        document.getElementById('recommendationsHint').textContent = hint;
        document.getElementById('recommendationsSection').style.display = 'block';
    }

    renderHomeTrackGrid(tracks, containerId) {
        const container = document.getElementById(containerId);
        if (!container) return;
        if (!tracks || tracks.length === 0) {
            container.innerHTML = '<p style="color:var(--text-muted);padding:16px;">Пока пусто</p>';
            return;
        }
        const trackList = this.tracks;
        container.innerHTML = '';
        tracks.forEach(t => {
            const idx = trackList.findIndex(tr => tr.filename === t.filename);
            if (idx === -1) return;
            const card = document.createElement('div');
            card.className = 'home-track-card';
            card.title = t.title + ' — ' + t.artist;
            const art = document.createElement('div');
            art.className = 'home-track-art';
            if (t.cover) {
                if (t.cover.gradient) art.style.background = t.cover.gradient;
                else if (typeof t.cover === 'string') art.style.backgroundImage = 'url(' + this.escapeCssUrl(t.cover) + ')';
                else art.style.background = 'linear-gradient(135deg,#667,#445)';
            } else {
                art.style.background = 'linear-gradient(135deg,#667,#445)';
                art.textContent = '♫';
            }
            const playBtn = document.createElement('button');
            playBtn.className = 'home-track-play';
            playBtn.innerHTML = nimbifyIcon('play', 'icon icon-sm');
            playBtn.setAttribute('aria-label', 'Играть');
            playBtn.addEventListener('click', (e) => { e.stopPropagation(); this.playTrack(idx); });
            art.appendChild(playBtn);
            const info = document.createElement('div');
            info.className = 'home-track-info';
            const title = document.createElement('div');
            title.className = 'home-track-title';
            title.textContent = t.title;
            const artist = document.createElement('div');
            artist.className = 'home-track-artist';
            artist.textContent = this._artistAlbumLine(t);
            info.appendChild(title); info.appendChild(artist);
            card.appendChild(art); card.appendChild(info);
            card.addEventListener('click', () => this.playTrack(idx));
            container.appendChild(card);
        });
    }

    async handleFiles(files) { if (!files.length) return; const fd = new FormData(); for (const f of files) fd.append('file', f); this.uploadProgress.classList.remove('hidden'); this.progressFill.style.width = '0%'; this.uploadStatus.textContent = 'Загрузка...'; const xhr = new XMLHttpRequest(); xhr.upload.onprogress = (e) => { if (e.lengthComputable) this.progressFill.style.width = `${(e.loaded / e.total) * 100}%`; }; xhr.onload = () => { if (xhr.status === 200) { const r = JSON.parse(xhr.responseText); this.uploadStatus.textContent = `Загружено ${r.count} треков!`; this.showNotification('Успешно', `Загружено ${r.count} треков`, 'success'); setTimeout(() => { this.uploadProgress.classList.add('hidden'); this.switchView('home'); this.loadTracks(); this.loadStats(); }, 1500); } }; xhr.open('POST', '/api/upload'); xhr.send(fd); }

    async loadStats() { try { const s = await (await fetch('/api/stats')).json(); this.totalTracksEl.textContent = s.total_tracks; this.likedCountEl.textContent = s.liked_count; this.playlistsCountEl.textContent = s.playlists_count || 0; } catch (e) {} }

    async loadPlaylists() { try { this.playlists = await (await fetch('/api/playlists')).json(); this.playlistsGrid.innerHTML = this.playlists.length === 0 ? '<p style="color:var(--text-muted);grid-column:1/-1;text-align:center;padding:40px;">Нет плейлистов</p>' : this.playlists.map(p => `<div class="playlist-card" onclick="player.openPlaylist('${p.id}')"><div class="playlist-card-icon">${p.service === 'spotify' ? '🟢' : p.service === 'apple' ? '🔴' : p.service === 'yandex' ? '🟡' : nimbifyIcon('playlist')}</div><div class="playlist-card-name">${this.escapeHtml(p.name)}</div><div class="playlist-card-count">${p.tracks?.length || 0} треков</div>${p.service ? `<div class="playlist-card-service">${p.service}</div>` : ''}</div>`).join(''); } catch (e) { this.playlistsGrid.innerHTML = '<p style="color:var(--error);text-align:center;padding:40px;">Ошибка</p>'; } }

    async openPlaylist(id) {
        try {
            const p = await (await fetch(`/api/playlist/${id}`)).json();
            this.currentPlaylistId = id;
            const liveTracks = new Map(this.tracks.filter(t => t.filename).map(t => [t.filename, t]));
            this.currentPlaylistTracks = (p.tracks || []).map(t => {
                const live = t.filename ? liveTracks.get(t.filename) : null;
                if (!live) return t;
                return {
                    ...t,
                    title: live.title || t.title,
                    artist: live.artist || t.artist,
                    album: live.album || t.album,
                    cover: live.cover || t.cover,
                    duration: live.duration || t.duration
                };
            });
            this.playlistViewTitle.textContent = p.name;

            if (this.currentPlaylistTracks.length === 0) {
                this.playlistViewBody.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:40px;">Плейлист пуст</p>';
            } else {
                // Render tracks — handle both local and external tracks
                const localFiles = new Set(this.tracks.map(t => t.filename));
                const html = this.currentPlaylistTracks.map((track, i) => {
                    const isLocal = !!track.filename && localFiles.has(track.filename);
                    const cs = track.cover
                        ? (track.cover.gradient
                            ? `background: ${track.cover.gradient}`
                            : typeof track.cover === 'string'
                                ? `background-image: url(${track.cover})`
                                : 'background: linear-gradient(135deg,#667,#445)')
                        : 'background: linear-gradient(135deg,#444,#333)';
                    const initials = (track.cover && track.cover.initials) ? track.cover.initials : (track.title ? track.title[0].toUpperCase() : '♫');
                    const sourceBadge = track.external
                        ? `<span style="font-size:10px;color:var(--text-muted);margin-left:4px;">[${track.source || 'ext'}]</span>`
                        : '';
                    const canPlay = (isLocal || track.external) ? `onclick="player.playPlaylistTrackExternal(${i})"` : '';
                    const opacity = isLocal ? '' : 'opacity:0.85;';

                    return `<div class="track-item" data-pl-index="${i}" ${canPlay} style="${opacity}cursor:pointer;">
                        <div class="track-number">${i + 1}</div>
                        <div class="track-info-cell">
                            <div class="track-art-small" style="${cs}">${initials}</div>
                            <div class="track-meta">
                                <div class="track-name">${this.escapeHtml(track.title)}${sourceBadge}</div>
                                <div class="track-artist-cell">${this.escapeHtml(this._artistAlbumLine(track))}</div>
                            </div>
                        </div>
                        <div class="track-duration">${this.formatTime(track.duration)}</div>
                        <button class="track-menu-btn" onclick="event.stopPropagation();player.showPlaylistTrackMenu(event,${i})">⋮</button>
                    </div>`;
                }).join('');
                this.playlistViewBody.innerHTML = html;
            }
            this.playlistViewModal.classList.remove('hidden');
        } catch (e) {
            this.showNotification('Ошибка', 'Не удалось загрузить плейлист', 'error');
        }
    }

    playPlaylistTrackExternal(idx) {
        if (idx < 0 || idx >= this.currentPlaylistTracks.length) return;
        const t = this.currentPlaylistTracks[idx];

        // Try to find matching local file
        const lt = this.tracks.find(t2 => t2.filename === t.filename);

        if (lt) {
            // Local file exists
            this.currentIndex = this.tracks.indexOf(lt);
            this.audio.src = `/music/${encodeURIComponent(lt.filename)}`;
            this.audio.load();
            this.trackTitle.textContent = lt.title;
            this.trackArtist.textContent = this._artistAlbumLine(lt);
            this._setTrackArt(lt.cover);
            this.updateLikeButton(lt.liked);
            this.play();
            this.initVisualizer();
        } else if (t.preview) {
            // Has a preview URL (e.g. iTunes)
            this.trackTitle.textContent = t.title;
            this.trackArtist.textContent = this._artistAlbumLine(t);
            this._setTrackArt(t.cover);
            this.audio.src = t.preview;
            this.audio.load();
            this.play();
            this.showNotification('Предпросмотр', `${t.title} — ${t.artist}`, 'warning');
        } else {
            // External track, no audio — show notification
            this.trackTitle.textContent = t.title;
            this.trackArtist.textContent = this._artistAlbumLine(t);
            this._setTrackArt(t.cover);
            this.showNotification('Внешний трек', `${t.title} — ${t.artist}. Нет локального файла.`, 'warning');
        }

        // Highlight the playing track
        this.playlistViewBody.querySelectorAll('.track-item').forEach((el, i) => {
            el.classList.toggle('playing', i === idx);
            const numEl = el.querySelector('.track-number');
            if (numEl) numEl.innerHTML = i === idx ? nimbifyEq() : (i + 1);
        });
    }

    showPlaylistTrackMenu(e, idx) {
        e.stopPropagation();
        if (idx < 0 || idx >= this.currentPlaylistTracks.length) return;
        this.currentTrackData = { ...this.currentPlaylistTracks[idx] };
        this.currentTrackData.isPlaylistTrack = true;
        this.currentTrackData.playlistIndex = idx;

        const likeItem = this.contextMenu.querySelector('[data-action="like"]');
        likeItem.innerHTML = nimbifyIcon('info', 'icon icon-sm') + '<span class="like-text">Нет данных</span>';

        let x = e.pageX; if (x + 220 > window.innerWidth - 20) x -= 220;
        let y = e.pageY; if (y + 280 > window.innerHeight - 20) y = window.innerHeight - 300;
        this.contextMenu.style.left = x + 'px';
        this.contextMenu.style.top = y + 'px';
        this.contextMenu.classList.add('visible');

        const ch = (e2) => {
            const item = e2.target.closest('.context-menu-item');
            if (item) {
                this.contextMenu.classList.remove('visible');
                this.contextMenu.removeEventListener('click', ch);
                const action = item.dataset.action;
                if (action === 'play') this.playPlaylistTrackExternal(idx);
                else if (action === 'add-playlist') this.showPlaylistModal();
                else if (action === 'download') {
                    if (this.currentTrackData?.filename) this.downloadTrack(this.currentTrackData.filename);
                    else this.showNotification('Недоступно', 'Трек внешний, скачивание невозможно', 'warning');
                }
                else if (action === 'copy-link') {
                    navigator.clipboard.writeText(window.location.origin + '/track/' + (this.currentTrackData?.filename || ''));
                    this.showNotification('Скопировано', 'Ссылка в буфере', 'success');
                }
            }
        };
        this.contextMenu.addEventListener('click', ch, { once: true });
    }

    async deleteCurrentPlaylist() { if (!this.currentPlaylistId || !confirm('Удалить плейлист?')) return; try { await fetch(`/api/playlist/${this.currentPlaylistId}`, { method: 'DELETE' }); this.showNotification('Удалено', 'Плейлист удалён', 'success'); this.playlistViewModal.classList.add('hidden'); this.loadPlaylists(); this.loadStats(); } catch (e) { this.showNotification('Ошибка', 'Не удалось', 'error'); } }

    async importPlaylist() {
        const url = this.importUrl.value.trim();
        const name = this.importName.value.trim() || '';
        if (!url) { this.showNotification('Ошибка', 'Введите URL', 'error'); return; }
        this.importBtn.textContent = '⏳ Импорт...';
        this.importBtn.disabled = true;
        try {
            const r = await (await fetch('/api/playlist/import', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url, name })
            })).json();
            if (r.success) {
                this.showNotification('Успешно', r.message || 'Плейлист импортирован', 'success');
                this.importUrl.value = '';
                this.importName.value = '';
                this.loadPlaylists();
                this.loadStats();
            } else {
                this.showNotification('Ошибка', r.error || 'Ошибка импорта', 'error');
            }
        } catch (e) {
            this.showNotification('Ошибка', 'Сервер недоступен', 'error');
        }
        this.importBtn.textContent = 'Импортировать';
        this.importBtn.disabled = false;
    }

    handleM3uFile(files) {
        if (!files || files.length === 0) return;
        const file = files[0];
        const ext = file.name.split('.').pop().toLowerCase();
        if (!['m3u', 'm3u8', 'pls', 'txt'].includes(ext)) {
            this.showNotification('Ошибка', 'Поддерживаются только M3U/M3U8 файлы', 'error');
            return;
        }
        this.m3uFile = file;
        if (this.m3uDropZone) {
            this.m3uDropZone.innerHTML = `<span class="upload-icon">${nimbifyIcon('check', 'icon icon-lg')}</span><p><strong>${this.escapeHtml(file.name)}</strong></p><p style="font-size:0.85rem;opacity:0.7">${(file.size / 1024).toFixed(1)} KB</p>`;
        }
    }

    async importM3uPlaylist() {
        if (!this.m3uFile) {
            this.showNotification('Ошибка', 'Выбери M3U файл', 'error');
            return;
        }
        const name = this.m3uName ? this.m3uName.value.trim() : '';
        if (this.m3uImportBtn) {
            this.m3uImportBtn.textContent = '⏳ Импорт...';
            this.m3uImportBtn.disabled = true;
        }
        if (this.m3uUploadProgress) this.m3uUploadProgress.classList.remove('hidden');
        if (this.m3uProgressFill) this.m3uProgressFill.style.width = '30%';
        if (this.m3uStatus) this.m3uStatus.textContent = 'Загрузка файла...';

        try {
            const formData = new FormData();
            formData.append('file', this.m3uFile);
            if (name) formData.append('name', name);

            if (this.m3uProgressFill) this.m3uProgressFill.style.width = '60%';
            if (this.m3uStatus) this.m3uStatus.textContent = 'Обработка треков...';

            const r = await fetch('/api/playlist/import-m3u', { method: 'POST', body: formData });
            const data = await r.json();

            if (this.m3uProgressFill) this.m3uProgressFill.style.width = '100%';

            if (data.success) {
                this.showNotification('Успешно', data.message || 'Плейлист импортирован', 'success');
                this.m3uFile = null;
                if (this.m3uName) this.m3uName.value = '';
                if (this.m3uDropZone) {
                    this.m3uDropZone.innerHTML = `<span class="upload-icon">${nimbifyIcon('import', 'icon icon-lg')}</span><p>Перетащи M3U файл сюда или</p><input type="file" id="m3uFileInput" accept=".m3u,.m3u8,.pls,.txt" hidden><button class="upload-btn" id="m3uFileBtn">Выбрать файл</button>`;
                    // Re-bind after DOM replacement
                    const newInput = document.getElementById('m3uFileInput');
                    const newBtn = document.getElementById('m3uFileBtn');
                    if (newBtn) newBtn.addEventListener('click', () => newInput.click());
                    if (newInput) newInput.addEventListener('change', (e) => this.handleM3uFile(e.target.files));
                    this.m3uFileInput = newInput;
                    this.m3uFileBtn = newBtn;
                    this.m3uDropZone.addEventListener('dragover', (e) => { e.preventDefault(); this.m3uDropZone.classList.add('dragover'); });
                    this.m3uDropZone.addEventListener('dragleave', () => this.m3uDropZone.classList.remove('dragover'));
                    this.m3uDropZone.addEventListener('drop', (e) => { e.preventDefault(); this.m3uDropZone.classList.remove('dragover'); this.handleM3uFile(e.dataTransfer.files); });
                }
                this.loadPlaylists();
                this.loadStats();
            } else {
                this.showNotification('Ошибка', data.error || 'Ошибка импорта', 'error');
            }
        } catch (e) {
            this.showNotification('Ошибка', 'Сервер недоступен', 'error');
        }

        setTimeout(() => {
            if (this.m3uUploadProgress) this.m3uUploadProgress.classList.add('hidden');
            if (this.m3uImportBtn) {
                this.m3uImportBtn.textContent = 'Импортировать M3U';
                this.m3uImportBtn.disabled = false;
            }
        }, 1000);
    }

    initVisualizer() {
        if (this.audioContext) return;
        try {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            this.analyser = this.audioContext.createAnalyser();
            this.source = this.audioContext.createMediaElementSource(this.audio);
            this.analyser.connect(this.audioContext.destination);
            this.source.connect(this.analyser);
            this.analyser.fftSize = 64;
            const canvas = this.visualizerCanvas, ctx = canvas.getContext('2d'), dpr = window.devicePixelRatio || 1;
            const rect = canvas.getBoundingClientRect();
            canvas.width = rect.width * dpr; canvas.height = rect.height * dpr;
            ctx.scale(dpr, dpr);
            this._drawVis(ctx, rect.width, rect.height);
        } catch (e) { console.warn('Vis init error:', e); }
    }

    _drawVis(ctx, w, h) { if (!this.analyser) return; const data = new Uint8Array(this.analyser.frequencyBinCount); const draw = () => { this.animationId = requestAnimationFrame(draw); this.analyser.getByteFrequencyData(data); ctx.clearRect(0, 0, w, h); const bw = (w / data.length) * 2.5; let x = 0; for (let i = 0; i < data.length; i++) { const hh = (data[i] / 255) * h; ctx.fillStyle = this._getVisColor(i, data.length); ctx.fillRect(x, h - hh, bw, hh); x += bw + 1; } }; draw(); }

    _getVisColor(i, tot) { const t = i / tot; return `rgb(${Math.round(224 + (143 - 224) * t)},${Math.round(138 + (181 - 138) * t)},${Math.round(78 + (154 - 78) * t)})`; }

    handleKeyboard(e) { if (e.target.tagName === 'INPUT' && e.target.type !== 'range') return; if (e.code === 'Space') { e.preventDefault(); this.togglePlay(); } else if (e.code === 'ArrowRight') { e.shiftKey ? this.playNext() : this.audio.currentTime += 5; } else if (e.code === 'ArrowLeft') { e.shiftKey ? this.playPrev() : this.audio.currentTime -= 5; } else if (e.code === 'ArrowUp') { e.preventDefault(); this.setVolume(Math.min(100, this.volumeSlider.valueAsNumber + 10)); } else if (e.code === 'ArrowDown') { e.preventDefault(); this.setVolume(Math.max(0, this.volumeSlider.valueAsNumber - 10)); } else if (e.code === 'KeyL') this.toggleLike(); else if (e.code === 'KeyS') this.toggleShuffle(); else if (e.code === 'KeyR') this.toggleRepeat(); }

    showNotification(title, msg = '', type = 'success') { const c = document.getElementById('notifications'); const icons = { success: 'check', error: 'close', warning: 'alert' }; const n = document.createElement('div'); n.className = `notification ${type}`; n.innerHTML = `<span class="notification-icon">${nimbifyIcon(icons[type] || 'check', 'icon icon-sm')}</span><div class="notification-content"><div class="notification-title">${this.escapeHtml(title)}</div>${msg ? `<div class="notification-message">${this.escapeHtml(msg)}</div>` : ''}</div>`; c.appendChild(n); setTimeout(() => { n.classList.add('hiding'); setTimeout(() => n.remove(), 300); }, 3000); }

    formatTime(s) { if (!s || isNaN(s)) return '0:00'; return `${Math.floor(s / 60)}:${Math.floor(s % 60).toString().padStart(2, '0')}`; }
    escapeHtml(t) { const d = document.createElement('div'); d.textContent = t || ''; return d.innerHTML; }

    async loadCustomLogo() {
        try {
            const res = await fetch('/api/logo');
            if (res.ok) {
                const blob = await res.blob();
                const url = URL.createObjectURL(blob);
                // Sidebar logo
                const container = document.getElementById('logoContainer');
                if (container) {
                    container.innerHTML = `<img src="${url}" alt="logo" style="width:100%;height:100%;object-fit:contain;border-radius:8px;">`;
                }
                // Login gate logo
                const gateContainer = document.getElementById('gateLogoContainer');
                if (gateContainer) {
                    gateContainer.innerHTML = `<img src="${url}" alt="logo" style="width:72px;height:72px;object-fit:contain;border-radius:14px;">`;
                }
            }
        } catch (e) {
            // No custom logo — keep default SVG
        }
    }

    toggleMobileSidebar() {
        const sidebar = document.querySelector('.sidebar');
        const overlay = document.getElementById('sidebarOverlay');
        const btn = document.getElementById('mobileMenuBtn');
        if (!sidebar) return;
        const isOpen = sidebar.classList.toggle('mobile-open');
        if (overlay) overlay.classList.toggle('active', isOpen);
        if (btn) btn.classList.toggle('active', isOpen);
        document.body.style.overflow = isOpen ? 'hidden' : '';
    }

    closeMobileSidebar() {
        const sidebar = document.querySelector('.sidebar');
        const overlay = document.getElementById('sidebarOverlay');
        const btn = document.getElementById('mobileMenuBtn');
        if (sidebar) sidebar.classList.remove('mobile-open');
        if (overlay) overlay.classList.remove('active');
        if (btn) btn.classList.remove('active');
        document.body.style.overflow = '';
    }

    _resetGateLogo() {
        const gateContainer = document.getElementById('gateLogoContainer');
        if (gateContainer) {
            gateContainer.innerHTML = NIMBIFY_LOGO_SVG;
        }
    }

    // =========================== AUTH SYSTEM ===========================

    async checkAuth() {
        try {
            const res = await fetch('/api/auth/me', { credentials: 'same-origin' });
            const data = await res.json();
            if (data.authenticated && data.user) {
                this.currentUser = data.user;
                this.updateAuthUI();
                this._hideGate();
                this.loadTracks();
                this.loadStats();
                this.loadPlaylists();
                this._fetchNowPlaying();
            } else {
                this._showGate();
            }
        } catch (e) {
            console.warn('checkAuth failed:', e);
            this._showGate();
        }
    }

    _showGate() {
        const gate = document.getElementById('loginGate');
        const app = document.querySelector('.app-container');
        if (gate) gate.style.display = 'flex';
        if (app) app.style.setProperty('display', 'none', 'important');
        this._gateShowLogin();
    }

    _gateShowLogin() {
        if (this.gateLoginForm) this.gateLoginForm.style.display = 'flex';
        if (this.gateRegisterForm) this.gateRegisterForm.style.display = 'none';
        if (this.gateUsername) this.gateUsername.value = '';
        if (this.gatePassword) this.gatePassword.value = '';
        if (this.gateLoginError) { this.gateLoginError.style.display = 'none'; this.gateLoginError.textContent = ''; }
        if (this.gateLoginBtn) { this.gateLoginBtn.textContent = 'Войти'; this.gateLoginBtn.disabled = false; }
    }

    _gateShowRegister() {
        if (this.gateLoginForm) this.gateLoginForm.style.display = 'none';
        if (this.gateRegisterForm) this.gateRegisterForm.style.display = 'flex';
        if (this.gateRegUsername) this.gateRegUsername.value = '';
        if (this.gateRegPassword) this.gateRegPassword.value = '';
        if (this.gateRegPasswordConfirm) this.gateRegPasswordConfirm.value = '';
        if (this.gateRegisterError) { this.gateRegisterError.style.display = 'none'; this.gateRegisterError.textContent = ''; }
        if (this.gateRegisterBtn) { this.gateRegisterBtn.textContent = 'Создать аккаунт'; this.gateRegisterBtn.disabled = false; }
        if (this.gateRegUsername) this.gateRegUsername.focus();
    }

    _hideGate() {
        const gate = document.getElementById('loginGate');
        const app = document.querySelector('.app-container');
        if (gate) gate.style.display = 'none';
        if (app) app.style.setProperty('display', 'grid', 'important');
    }

    async gateLogin() {
        const username = (this.gateUsername?.value || '').trim();
        const password = this.gatePassword?.value || '';
        if (!username || !password) { this._gateShowError('Введи имя и пароль'); return; }
        const btn = this.gateLoginBtn;
        btn.textContent = 'Вход...'; btn.disabled = true;
        if (this.gateLoginError) this.gateLoginError.style.display = 'none';
        try {
            const res = await fetch('/api/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'same-origin',
                body: JSON.stringify({ username, password })
            });
            const data = await res.json();
            if (data.success && data.user) {
                this.currentUser = data.user;
                this.updateAuthUI();
                this._hideGate();
                this.loadTracks();
                this.loadStats();
                this.loadPlaylists();
            } else {
                this._gateShowError(data.error || 'Неверное имя или пароль');
            }
        } catch (e) {
            this._gateShowError('Сервер недоступен');
        } finally {
            btn.textContent = 'Войти'; btn.disabled = false;
        }
    }

    async gateRegister() {
        const username = (this.gateRegUsername?.value || '').trim();
        const password = this.gateRegPassword?.value || '';
        const confirm = this.gateRegPasswordConfirm?.value || '';
        if (!username || !password || !confirm) { this._gateShowRegisterError('Заполни все поля'); return; }
        if (username.length < 2) { this._gateShowRegisterError('Имя минимум 2 символа'); return; }
        if (password.length < 4) { this._gateShowRegisterError('Пароль минимум 4 символа'); return; }
        if (password !== confirm) { this._gateShowRegisterError('Пароли не совпадают'); return; }
        const btn = this.gateRegisterBtn;
        btn.textContent = 'Создание...'; btn.disabled = true;
        if (this.gateRegisterError) this.gateRegisterError.style.display = 'none';
        try {
            const res = await fetch('/api/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'same-origin',
                body: JSON.stringify({ username, password })
            });
            const data = await res.json();
            if (data.success && data.user) {
                this.currentUser = data.user;
                this.updateAuthUI();
                this._hideGate();
                this.loadTracks();
                this.loadStats();
                this.loadPlaylists();
                this.showNotification('Аккаунт создан', `Добро пожаловать, ${username}!`, 'success');
            } else {
                this._gateShowRegisterError(data.error || 'Не удалось создать аккаунт');
            }
        } catch (e) {
            this._gateShowRegisterError('Сервер недоступен');
        } finally {
            btn.textContent = 'Создать аккаунт'; btn.disabled = false;
        }
    }

    _gateShowError(msg) {
        if (this.gateLoginError) { this.gateLoginError.textContent = msg; this.gateLoginError.style.display = 'block'; }
        if (this.gateLoginBtn) { this.gateLoginBtn.textContent = 'Войти'; this.gateLoginBtn.disabled = false; }
    }

    _gateShowRegisterError(msg) {
        if (this.gateRegisterError) { this.gateRegisterError.textContent = msg; this.gateRegisterError.style.display = 'block'; }
        if (this.gateRegisterBtn) { this.gateRegisterBtn.textContent = 'Создать аккаунт'; this.gateRegisterBtn.disabled = false; }
    }

    updateAuthUI() {
        if (this.currentUser) {
            const roleLabels = { user: 'Пользователь', moderator: 'Модератор', owner: 'Владелец' };
            this.authBtn.innerHTML = nimbifyIcon('user');
            this.authBtn.title = this.currentUser.username;
            this.authBtn.setAttribute('aria-label', this.currentUser.username);
            // Avatar
            if (this.currentUser.avatar) {
                this.profileAvatar.innerHTML = `<img src="/api/avatar/${this.currentUser.avatar}" alt="avatar">`;
                this.profileAvatar.classList.add('has-avatar');
            } else {
                this.profileAvatar.innerHTML = nimbifyIcon('user', 'icon icon-lg');
                this.profileAvatar.classList.remove('has-avatar');
            }
            this.profileName.textContent = this.currentUser.username;
            this.profileRole.textContent = roleLabels[this.currentUser.role] || this.currentUser.role;
            // Show admin review section for mods/owners
            if (this.adminReviewSection) {
                this.adminReviewSection.classList.toggle('hidden', !['moderator', 'owner'].includes(this.currentUser.role));
            }
            // Show owner dashboard button
            if (this.ownerDashboardBtn) {
                this.ownerDashboardBtn.style.display = this.currentUser.role === 'owner' ? '' : 'none';
            }
            // Show remove avatar button
            if (this.removeAvatarBtn) {
                this.removeAvatarBtn.style.display = this.currentUser.avatar ? '' : 'none';
            }
        } else {
            this.authBtn.innerHTML = nimbifyIcon('user');
            this.authBtn.title = 'Войти';
        }
        // Refresh upload view based on auth state
        if (!document.getElementById('uploadView').classList.contains('hidden')) {
            this.renderUploadView();
        }
    }

    openAuthModal() {
        if (this.currentUser) {
            this.loginForm.classList.add('hidden');
            this.changePasswordForm.classList.add('hidden');
            this.profileSection.classList.remove('hidden');
            this.authModalTitle.textContent = 'Профиль';
        } else {
            this.loginForm.classList.remove('hidden');
            this.profileSection.classList.add('hidden');
            this.changePasswordForm.classList.add('hidden');
            this.authModalTitle.textContent = 'Вход';
        }
        this.authModal.classList.remove('hidden');
    }

    async login() {
        const username = this.loginUsername.value.trim();
        const password = this.loginPassword.value;
        if (!username || !password) { this.showNotification('Ошибка', 'Заполни все поля', 'error'); return; }
        try {
            const res = await fetch('/api/auth/login', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                credentials: 'same-origin',
                body: JSON.stringify({ username, password })
            });
            const data = await res.json();
            if (data.success) {
                this.currentUser = data.user;
                this.updateAuthUI();
                this.authModal.classList.add('hidden');
                this.showNotification('Вход выполнен', `Добро пожаловать, ${username}!`, 'success');
                this.loginUsername.value = ''; this.loginPassword.value = '';
                this.loadUserRequests();
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    async logout() {
        try {
            await fetch('/api/auth/logout', { method: 'POST', credentials: 'same-origin' });
        } catch (e) {}
        this.currentUser = null;
        this.updateAuthUI();
        this.authModal.classList.add('hidden');
        if (this.adminReviewSection) this.adminReviewSection.classList.add('hidden');
        this._showGate();
    }

    async changePassword() {
        const oldPw = this.oldPassword.value;
        const newPw = this.newPassword.value;
        if (!oldPw || !newPw) { this.showNotification('Ошибка', 'Заполни все поля', 'error'); return; }
        if (newPw.length < 4) { this.showNotification('Ошибка', 'Пароль минимум 4 символа', 'error'); return; }
        try {
            const res = await fetch('/api/auth/change-password', {
                method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ old_password: oldPw, new_password: newPw })
            });
            const data = await res.json();
            if (data.success) {
                this.showNotification('Успешно', 'Пароль изменён', 'success');
                this.changePasswordForm.classList.add('hidden');
                this.profileSection.classList.remove('hidden');
                this.oldPassword.value = ''; this.newPassword.value = '';
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    async changeUsername() {
        const newUn = this.newUsername.value.trim();
        const pw = this.confirmPasswordForUsername.value;
        if (!newUn || !pw) { this.showNotification('Ошибка', 'Заполни все поля', 'error'); return; }
        if (newUn.length < 2) { this.showNotification('Ошибка', 'Никнейм минимум 2 символа', 'error'); return; }
        try {
            const res = await fetch('/api/auth/change-username', {
                method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ new_username: newUn, password: pw })
            });
            const data = await res.json();
            if (data.success) {
                this.currentUser = data.user;
                this.updateAuthUI();
                this.showNotification('Успешно', `Никнейм изменён на ${newUn}`, 'success');
                this.changeUsernameForm.classList.add('hidden');
                this.profileSection.classList.remove('hidden');
                this.newUsername.value = ''; this.confirmPasswordForUsername.value = '';
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    // =========================== UPLOAD VIEW (role-based) ===========================

    renderUploadView() {
        const uploadView = document.getElementById('uploadView');
        if (!uploadView) return;

        const isModOrOwner = this.currentUser && ['moderator', 'owner'].includes(this.currentUser.role);
        const isLoggedIn = !!this.currentUser;

        if (isModOrOwner) {
            // Mods/owners see upload form + admin requests
            uploadView.innerHTML = `
                <div class="upload-view-content" style="overflow-y:auto;max-height:calc(100vh - 160px);">
                    <h2>Загрузка треков</h2>
                    <p style="color:var(--text-muted);margin-bottom:20px;">Загрузка музыки на сайт (только для модераторов и владельца)</p>
                    <div class="upload-container" id="dropZone">
                        <div class="upload-icon">${nimbifyIcon('upload', 'icon icon-lg')}</div>
                        <h3>Перетащите файлы сюда</h3>
                        <p>MP3, WAV, OGG, FLAC, M4A, WebM</p>
                        <input type="file" id="fileInput" multiple accept=".mp3,.wav,.ogg,.flac,.m4a,.webm" hidden>
                        <button class="upload-btn" id="uploadBtn">Выбрать файлы</button>
                    </div>
                    <div class="upload-progress hidden" id="uploadProgress">
                        <div class="progress-bar"><div class="progress-fill" id="progressFill"></div></div>
                        <p id="uploadStatus">Загрузка...</p>
                    </div>
                    <div style="margin-top:40px;">
                        <h3>Панель модератора <span id="adminReqStats" class="req-stats"></span></h3>
                        <div id="adminRequestsList" class="requests-list" style="margin-top:16px;">
                            <div class="loading">Загрузка заявок...</div>
                        </div>
                    </div>
                </div>`;
            this.dropZone = document.getElementById('dropZone');
            this.fileInput = document.getElementById('fileInput');
            this.uploadBtn = document.getElementById('uploadBtn');
            this.uploadProgress = document.getElementById('uploadProgress');
            this.progressFill = document.getElementById('progressFill');
            this.uploadStatus = document.getElementById('uploadStatus');
            // Re-bind upload events
            this.uploadBtn.addEventListener('click', () => this.fileInput.click());
            this.fileInput.addEventListener('change', (e) => this.handleFiles(e.target.files));
            this.dropZone.addEventListener('dragover', (e) => { e.preventDefault(); this.dropZone.classList.add('dragover'); });
            this.dropZone.addEventListener('dragleave', () => this.dropZone.classList.remove('dragover'));
            this.dropZone.addEventListener('drop', (e) => { e.preventDefault(); this.dropZone.classList.remove('dragover'); this.handleFiles(e.dataTransfer.files); });
            // Load admin requests
            this.loadAdminRequests();
        } else if (isLoggedIn) {
            // Regular users see request form + their requests
            uploadView.innerHTML = `
                <div class="upload-view-content" style="overflow-y:auto;max-height:calc(100vh - 160px);">
                    <h2>Заявка на трек</h2>
                    <p style="color:var(--text-muted);margin-bottom:20px;">Запроси добавление трека на сайт. Модератор рассмотрит заявку и добавит трек.</p>
                    <div class="request-form" style="max-width:500px;">
                        <input type="text" id="reqTitle" placeholder="Название трека *" class="request-input" required>
                        <input type="text" id="reqArtist" placeholder="Исполнитель" class="request-input">
                        <textarea id="reqComment" placeholder="Комментарий (необязательно)" class="request-textarea" rows="2"></textarea>
                        <div class="request-file-zone" id="reqFileZone">
                            <span>Прикрепить файл трека (необязательно)</span>
                            <input type="file" id="reqFileInput" accept=".mp3,.wav,.ogg,.flac,.m4a,.webm" hidden>
                            <button class="request-file-btn" id="reqFileBtn">Выбрать файл</button>
                            <span id="reqFileName" class="req-file-name"></span>
                        </div>
                        <button class="request-submit-btn" id="reqSubmitBtn">Отправить заявку</button>
                    </div>
                    <div style="margin-top:40px;">
                        <h3>Мои заявки <span id="reqStats" class="req-stats"></span></h3>
                        <div id="requestsList" class="requests-list" style="margin-top:16px;">
                            <div class="loading">Загрузка заявок...</div>
                        </div>
                    </div>
                </div>`;
            // Re-bind request events
            const reqFileBtn = document.getElementById('reqFileBtn');
            const reqFileInput = document.getElementById('reqFileInput');
            const reqSubmitBtn = document.getElementById('reqSubmitBtn');
            if (reqFileBtn) reqFileBtn.addEventListener('click', () => reqFileInput.click());
            if (reqFileInput) reqFileInput.addEventListener('change', (e) => {
                if (e.target.files.length > 0) {
                    this.reqFile = e.target.files[0];
                    document.getElementById('reqFileName').textContent = this.reqFile.name;
                }
            });
            if (reqSubmitBtn) reqSubmitBtn.addEventListener('click', () => this.submitTrackRequest());
            // Load user requests
            this.loadUserRequests();
        } else {
            // Not logged in
            uploadView.innerHTML = `
                <div class="upload-view-content">
                    <h2>Загрузка / Заявки</h2>
                    <p style="color:var(--text-muted);margin-bottom:20px;">Войди в аккаунт чтобы загружать треки или отправлять заявки</p>
                    <button class="upload-btn" onclick="player.openAuthModal()">Войти</button>
                </div>`;
        }
    }

    async loadUserRequests() {
        if (!this.currentUser) return;
        try {
            const res = await fetch('/api/requests', { credentials: 'same-origin' });
            const reqs = await res.json();
            const list = document.getElementById('requestsList');
            if (!list) return;
            if (reqs.length === 0) {
                list.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:30px;">Нет заявок</p>';
            } else {
                list.innerHTML = reqs.map(r => {
                    const statusLabels = { pending: 'Ожидает', approved: 'Одобрено', rejected: 'Отклонено' };
                    return `<div class="request-item">
                        <div class="request-item-info">
                            <div class="request-item-title">${this.escapeHtml(r.title)}</div>
                            <div class="request-item-artist">${this.escapeHtml(r.artist || '—')}</div>
                            ${r.comment ? `<div class="request-item-comment">"${this.escapeHtml(r.comment)}"</div>` : ''}
                            ${r.status === 'rejected' && r.reject_reason ? `<div class="request-item-comment" style="color:var(--error);">Причина: ${this.escapeHtml(r.reject_reason)}</div>` : ''}
                        </div>
                        <span class="request-status-badge ${r.status}">${statusLabels[r.status] || r.status}</span>
                    </div>`;
                }).join('');
            }
            // Stats
            const statsRes = await fetch('/api/requests/stats', { credentials: 'same-origin' });
            const stats = await statsRes.json();
            const statsEl = document.getElementById('reqStats');
            if (statsEl) statsEl.textContent = `(${stats.pending} ожидает, ${stats.approved} одобрено, ${stats.rejected} отклонено)`;
        } catch (e) {
            const list = document.getElementById('requestsList');
            if (list) list.innerHTML = '<p style="color:var(--error);text-align:center;padding:30px;">Ошибка загрузки</p>';
        }
    }

    // =========================== TRACK DOWNLOAD ===========================

    downloadTrack(filename) {
        if (!filename) return;
        const a = document.createElement('a');
        a.href = `/api/track/download/${encodeURIComponent(filename)}`;
        a.download = filename;
        a.click();
        this.showNotification('Скачивание', filename, 'success');
    }

    // =========================== TRACK REQUESTS ===========================

    async loadAdminRequests() {
        if (!this.currentUser || !['moderator', 'owner'].includes(this.currentUser.role)) return;
        try {
            const res = await fetch('/api/requests', { credentials: 'same-origin' });
            const allReqs = await res.json();
            this._allAdminRequests = allReqs;
            const pending = allReqs.filter(r => r.status === 'pending');
            const others = allReqs.filter(r => r.status !== 'pending');
            const sorted = [...pending, ...others];
            
            const statsEl = document.getElementById('adminReqStats');
            if (statsEl) {
                statsEl.textContent = `(всего: ${allReqs.length}, ожидает: ${pending.length})`;
            }
            
            const listEl = document.getElementById('adminRequestsList');
            if (!listEl) return;
            
            listEl.innerHTML = sorted.map(r => {
                const statusLabels = { pending: 'Ожидает', approved: 'Одобрено', rejected: 'Отклонено' };
                const hasFile = r.file_path ? nimbifyIcon('link', 'icon icon-sm') : '';
                return `<div class="request-item">
                    <div class="request-item-info" style="cursor:pointer;" onclick="player.openRequestDetail('${r.id}')">
                        <div class="request-item-title">${this.escapeHtml(r.title)} ${hasFile}</div>
                        <div class="request-item-artist">${this.escapeHtml(r.artist || '—')} · от ${this.escapeHtml(r.submitted_by)}</div>
                    </div>
                    <span class="request-status-badge ${r.status}">${statusLabels[r.status] || r.status}</span>
                    ${r.status === 'pending' ? `<div class="request-item-actions">
                        <button class="req-approve-btn" onclick="event.stopPropagation();player.approveRequest('${r.id}')">✓</button>
                        <button class="req-reject-btn" onclick="event.stopPropagation();player.rejectRequest('${r.id}')">✕</button>
                    </div>` : ''}
                </div>`;
            }).join('');
        } catch (e) {
            const listEl = document.getElementById('adminRequestsList');
            if (listEl) listEl.innerHTML = '<p style="color:var(--error);">Ошибка загрузки</p>';
        }
    }

    openRequestDetail(reqId) {
        const req = this._allAdminRequests?.find(r => r.id === reqId);
        if (!req) return;
        this.requestDetailTitle.textContent = `Заявка: ${req.title}`;
        const hasFile = req.file_path ? 'Да' : 'Нет';
        this.requestDetailBody.innerHTML = `
            <div style="display:flex;flex-direction:column;gap:12px;">
                <div><strong>Название:</strong> ${this.escapeHtml(req.title)}</div>
                <div><strong>Исполнитель:</strong> ${this.escapeHtml(req.artist || '—')}</div>
                <div><strong>Комментарий:</strong> ${this.escapeHtml(req.comment || '—')}</div>
                <div><strong>Отправитель:</strong> ${this.escapeHtml(req.submitted_by)}</div>
                <div><strong>Файл:</strong> ${hasFile}</div>
                <div><strong>Статус:</strong> ${req.status}</div>
                <div><strong>Дата:</strong> ${new Date(req.created).toLocaleString('ru')}</div>
                ${req.reviewed_by ? `<div><strong>Рассмотрено:</strong> ${this.escapeHtml(req.reviewed_by)} (${new Date(req.reviewed_at).toLocaleString('ru')})</div>` : ''}
                ${req.reject_reason ? `<div><strong>Причина отказа:</strong> ${this.escapeHtml(req.reject_reason)}</div>` : ''}
            </div>`;
        this.requestDetailFooter.innerHTML = '';
        if (req.status === 'pending') {
            this.requestDetailFooter.innerHTML = `
                <button class="req-approve-btn" onclick="player.approveRequest('${req.id}');player.requestDetailModal.classList.add('hidden');" style="padding:12px 24px;font-size:14px;">✓ Одобрить</button>
                <button class="req-reject-btn" onclick="player.rejectRequest('${req.id}');player.requestDetailModal.classList.add('hidden');" style="padding:12px 24px;font-size:14px;">✕ Отклонить</button>
                <button class="req-delete-btn" onclick="player.deleteRequest('${req.id}');player.requestDetailModal.classList.add('hidden');" style="padding:12px 24px;font-size:14px;">Удалить</button>`;
        } else {
            this.requestDetailFooter.innerHTML = `<button class="req-delete-btn" onclick="player.deleteRequest('${req.id}');player.requestDetailModal.classList.add('hidden');" style="padding:12px 24px;font-size:14px;">Удалить</button>`;
        }
        this.requestDetailModal.classList.remove('hidden');
    }

    async approveRequest(reqId) {
        if (!confirm('Одобрить заявку? Файл будет добавлен на сайт.')) return;
        try {
            const res = await fetch(`/api/requests/${reqId}/approve`, { method: 'POST', credentials: 'same-origin' });
            const data = await res.json();
            if (data.success) {
                this.showNotification('Одобрено', 'Трек добавлен на сайт', 'success');
                this.loadAdminRequests();
                this.loadUserRequests();
                this.loadTracks();
                this.loadStats();
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    async rejectRequest(reqId) {
        const reason = prompt('Причина отклонения (необязательно):');
        if (reason === null) return; // cancelled
        try {
            const res = await fetch(`/api/requests/${reqId}/reject`, {
                method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ reason: reason || '' })
            });
            const data = await res.json();
            if (data.success) {
                this.showNotification('Отклонено', 'Заявка отклонена', 'success');
                this.loadAdminRequests();
                this.loadUserRequests();
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    async deleteRequest(reqId) {
        if (!confirm('Удалить заявку?')) return;
        try {
            await fetch(`/api/requests/${reqId}`, { method: 'DELETE', credentials: 'same-origin' });
            this.showNotification('Удалено', 'Заявка удалена', 'success');
            this.loadAdminRequests();
            this.loadUserRequests();
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    async submitTrackRequest() {
        if (!this.currentUser) { this.showNotification('Ошибка', 'Войди в аккаунт', 'error'); return; }
        const title = this.reqTitle.value.trim();
        const artist = this.reqArtist.value.trim();
        const comment = this.reqComment.value.trim();
        if (!title) { this.showNotification('Ошибка', 'Укажи название трека', 'error'); return; }
        
        this.reqSubmitBtn.textContent = '⏳ Отправка...';
        this.reqSubmitBtn.disabled = true;
        
        try {
            const formData = new FormData();
            formData.append('title', title);
            formData.append('artist', artist);
            formData.append('comment', comment);
            if (this.reqFile) formData.append('file', this.reqFile);
            
            const res = await fetch('/api/requests', { method: 'POST', credentials: 'same-origin', body: formData });
            const data = await res.json();
            if (data.success) {
                this.showNotification('Отправлено', 'Заявка создана', 'success');
                this.reqTitle.value = ''; this.reqArtist.value = ''; this.reqComment.value = '';
                this.reqFile = null;
                const fn = document.getElementById('reqFileName');
                if (fn) fn.textContent = '';
                const fi = document.getElementById('reqFileInput');
                if (fi) fi.value = '';
                this.loadUserRequests();
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
        
        this.reqSubmitBtn.textContent = 'Отправить заявку';
        this.reqSubmitBtn.disabled = false;
    }

    // =========================== AVATAR UPLOAD ===========================

    async uploadAvatar(files) {
        if (!files || files.length === 0 || !this.currentUser) return;
        const file = files[0];
        const formData = new FormData();
        formData.append('file', file);
        try {
            const res = await fetch('/api/avatar/upload', { method: 'POST', credentials: 'same-origin', body: formData });
            const data = await res.json();
            if (data.success) {
                this.currentUser.avatar = data.avatar.split('/').pop();
                this.updateAuthUI();
                this.showNotification('Аватар обновлён', '', 'success');
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
        this.avatarFileInput.value = '';
    }

    async removeAvatar() {
        if (!this.currentUser || !this.currentUser.avatar) return;
        try {
            const res = await fetch('/api/avatar/remove', { method: 'POST', credentials: 'same-origin' });
            const data = await res.json();
            if (data.success) {
                this.currentUser.avatar = null;
                this.updateAuthUI();
                this.showNotification('Аватар удалён', '', 'success');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    // =========================== OWNER DASHBOARD ===========================

    async uploadLogo(files) {
        if (!files || files.length === 0) return;
        const file = files[0];
        const formData = new FormData();
        formData.append('file', file);
        try {
            const res = await fetch('/api/logo/upload', {
                method: 'POST', credentials: 'same-origin', body: formData
            });
            const data = await res.json();
            if (data.success) {
                this.showNotification('Логотип обновлён', '', 'success');
                this.loadCustomLogo();
                this.openOwnerDashboard();
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    async removeLogo() {
        try {
            const res = await fetch('/api/logo/remove', { method: 'POST', credentials: 'same-origin' });
            const data = await res.json();
            if (data.success) {
                this.showNotification('Логотип удалён', 'Возвращён стандартный', 'success');
                // Restore default SVG (sidebar)
                const container = document.getElementById('logoContainer');
                if (container) {
                    container.innerHTML = NIMBIFY_LOGO_SVG;
                }
                // Restore default SVG (login gate)
                this._resetGateLogo();
                this.openOwnerDashboard();
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    async openOwnerDashboard() {
        if (!this.currentUser || this.currentUser.role !== 'owner') return;
        this.ownerDashboardBody.innerHTML = '<div class="loading">Загрузка...</div>';
        this.ownerDashboardModal.classList.remove('hidden');
        try {
            const [statsRes, usersRes] = await Promise.all([
                fetch('/api/owner/stats', { credentials: 'same-origin' }),
                fetch('/api/users', { credentials: 'same-origin' })
            ]);
            const stats = await statsRes.json();
            const allUsers = await usersRes.json();

            this.ownerDashboardBody.innerHTML = `
                <div style="display:flex;flex-direction:column;gap:24px;">
                    <!-- Stats Grid -->
                    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;">
                        <div class="owner-stat-card">
                            <div class="owner-stat-value">${stats.total_tracks}</div>
                            <div class="owner-stat-label">Треков</div>
                        </div>
                        <div class="owner-stat-card">
                            <div class="owner-stat-value">${stats.total_size_mb} MB</div>
                            <div class="owner-stat-label">Размер музыки</div>
                        </div>
                        <div class="owner-stat-card">
                            <div class="owner-stat-value">${stats.total_users}</div>
                            <div class="owner-stat-label">Пользователей</div>
                        </div>
                        <div class="owner-stat-card">
                            <div class="owner-stat-value">${stats.total_playlists}</div>
                            <div class="owner-stat-label">Плейлистов</div>
                        </div>
                        <div class="owner-stat-card">
                            <div class="owner-stat-value">${stats.total_likes}</div>
                            <div class="owner-stat-label">Лайков</div>
                        </div>
                    </div>

                    <!-- Logo Management -->
                    <div>
                        <h4 style="margin-bottom:8px;">🎨 Логотип</h4>
                        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
                            <input type="file" id="logoFileInput" accept="image/*,.svg,.ico" style="display:none">
                            <button class="owner-logo-btn" onclick="document.getElementById('logoFileInput').click()" style="padding:8px 16px;background:var(--accent-gradient);color:#fff;border:none;border-radius:8px;cursor:pointer;font-size:14px;font-weight:600;">📁 Загрузить логотип</button>
                            <button class="owner-logo-remove-btn" onclick="player.removeLogo()" style="padding:8px 16px;background:rgba(239,68,68,0.15);color:#f87171;border:1px solid rgba(239,68,68,0.3);border-radius:8px;cursor:pointer;font-size:14px;font-weight:600;">✕ Убрать</button>
                            <span style="font-size:12px;color:var(--text-muted);">PNG, JPG, GIF, WebP, SVG, ICO</span>
                        </div>
                    </div>

                    <!-- Request Stats -->
                    <div>
                        <h4 style="margin-bottom:8px;">📊 Заявки</h4>
                        <div style="display:flex;gap:12px;">
                            <span class="req-badge pending">⏳ ${stats.request_stats.pending} ожидает</span>
                            <span class="req-badge approved">✅ ${stats.request_stats.approved} одобрено</span>
                            <span class="req-badge rejected">❌ ${stats.request_stats.rejected} отклонено</span>
                        </div>
                    </div>

                    <!-- Role Distribution -->
                    <div>
                        <h4 style="margin-bottom:8px;">👥 Роли</h4>
                        <div style="display:flex;gap:12px;">
                            ${Object.entries(stats.role_counts || {}).map(([r, c]) => `<span class="req-badge">${r === 'owner' ? '👑' : r === 'moderator' ? '🛡️' : '👤'} ${r}: ${c}</span>`).join('')}
                        </div>
                    </div>

                    <!-- Users Table -->
                    <div>
                        <h4 style="margin-bottom:8px;">👤 Все пользователи</h4>
                        <!-- Create User Form -->
                        <div class="owner-create-user" style="margin-bottom:16px;padding:12px;background:var(--bg-secondary);border-radius:var(--border-radius-base);display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
                            <input type="text" id="createUserUsername" placeholder="Имя пользователя" style="flex:1;min-width:140px;padding:8px 12px;border:1px solid var(--border-color);border-radius:8px;background:var(--bg-primary);color:var(--text-primary);font-size:14px;">
                            <input type="password" id="createUserPassword" placeholder="Пароль" style="flex:1;min-width:140px;padding:8px 12px;border:1px solid var(--border-color);border-radius:8px;background:var(--bg-primary);color:var(--text-primary);font-size:14px;">
                            <select id="createUserRole" style="padding:8px 12px;border:1px solid var(--border-color);border-radius:8px;background:var(--bg-primary);color:var(--text-primary);font-size:14px;">
                                <option value="user">Пользователь</option>
                                <option value="moderator">Модератор</option>
                                <option value="owner">Владелец</option>
                            </select>
                            <button class="owner-create-user-btn" onclick="player.createUser()" style="padding:8px 16px;background:var(--accent-gradient);color:#fff;border:none;border-radius:8px;cursor:pointer;font-size:14px;font-weight:600;">+ Создать</button>
                        </div>
                        <div class="owner-users-list">
                            ${allUsers.map(u => `
                                <div class="owner-user-row">
                                    <div class="owner-user-info">
                                        ${u.avatar ? `<img src="/api/avatar/${u.avatar}" class="owner-user-avatar">` : `<div class="owner-user-avatar-placeholder">${u.username[0].toUpperCase()}</div>`}
                                        <div>
                                            <div class="owner-user-name">${this.escapeHtml(u.username)}</div>
                                            <div class="owner-user-created">${u.created ? new Date(u.created).toLocaleDateString('ru') : '—'}</div>
                                        </div>
                                    </div>
                                    <div class="owner-user-actions">
                                        <select class="owner-role-select" data-username="${u.username}" onchange="player.changeUserRole(this)">
                                            <option value="user" ${u.role === 'user' ? 'selected' : ''}>Пользователь</option>
                                            <option value="moderator" ${u.role === 'moderator' ? 'selected' : ''}>Модератор</option>
                                            <option value="owner" ${u.role === 'owner' ? 'selected' : ''}>Владелец</option>
                                        </select>
                                        ${u.role !== 'owner' ? `<button class="owner-delete-btn" onclick="player.deleteUser('${this.escapeHtml(u.username)}')">🗑</button>` : '<span style="font-size:12px;color:var(--text-muted);">👑</span>'}
                                    </div>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                </div>`;
        } catch (e) {
            this.ownerDashboardBody.innerHTML = '<p style="color:var(--error);">Ошибка загрузки</p>';
        }
    }

    async changeUserRole(selectEl) {
        const username = selectEl.dataset.username;
        const role = selectEl.value;
        try {
            const res = await fetch(`/api/users/${username}/role`, {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ role })
            });
            const data = await res.json();
            if (data.success) {
                this.showNotification('Роль изменена', `${username} → ${role}`, 'success');
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    async deleteUser(username) {
        if (!confirm(`Удалить пользователя ${username}?`)) return;
        try {
            const res = await fetch(`/api/users/${username}`, { method: 'DELETE', credentials: 'same-origin' });
            const data = await res.json();
            if (data.success) {
                this.showNotification('Удалено', `${username} удалён`, 'success');
                this.openOwnerDashboard();
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

    async createUser() {
        const username = document.getElementById('createUserUsername').value.trim();
        const password = document.getElementById('createUserPassword').value;
        const role = document.getElementById('createUserRole').value;
        if (!username || !password) { this.showNotification('Ошибка', 'Заполни имя и пароль', 'error'); return; }
        if (username.length < 2) { this.showNotification('Ошибка', 'Имя минимум 2 символа', 'error'); return; }
        if (password.length < 4) { this.showNotification('Ошибка', 'Пароль минимум 4 символа', 'error'); return; }
        try {
            const res = await fetch('/api/owner/users/create', {
                method: 'POST',
                credentials: 'same-origin',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password, role })
            });
            const data = await res.json();
            if (data.success) {
                this.showNotification('Создано', `${username} (${role})`, 'success');
                this.openOwnerDashboard();
            } else {
                this.showNotification('Ошибка', data.error, 'error');
            }
        } catch (e) { this.showNotification('Ошибка', 'Сервер недоступен', 'error'); }
    }

}

// Initialize
document.addEventListener('DOMContentLoaded', () => { window.player = new NimbifyPlayer(); });

// ═══ Home bindings + escapeCssUrl helper (appended) ═══
if (typeof NimbifyPlayer !== 'undefined') {
    Object.assign(NimbifyPlayer.prototype, {
        escapeCssUrl(url) {
            if (!url) return '';
            return String(url).replace(/["'()\\]/g, encodeURIComponent);
        },
        _bindHomeExtras() {
            const rr = document.getElementById('refreshReleasesBtn');
            if (rr) rr.addEventListener('click', () => { this._releasesCache = null; this.loadWeeklyReleases(true); });
            const rc = document.getElementById('refreshRecsBtn');
            if (rc) rc.addEventListener('click', () => this.renderRecommendations());
            const fv = document.getElementById('favViewAllBtn');
            if (fv) fv.addEventListener('click', () => this.switchView('favorites'));
            const ht = document.getElementById('heroStatTracks');
            if (ht) ht.addEventListener('click', () => { const el = document.getElementById('tracksList'); if (el) el.scrollIntoView({behavior: 'smooth'}); });
            const hl = document.getElementById('heroStatLikes');
            if (hl) hl.addEventListener('click', () => this.switchView('favorites'));
            const hp = document.getElementById('heroStatPlaylists');
            if (hp) hp.addEventListener('click', () => this.switchView('playlists'));
        },
        initNowPlaying() {
            this._nowPlayingCoverFallback = '';
            this._nowPlayingPlatforms = {};
            this._fetchNowPlaying();
            this._nowPlayingTimer = setInterval(() => {
                this._fetchNowPlaying();
                if (!this.isPlaying) return;
                const current = this.currentTrackData;
                if (current?.filename) {
                    this._updateLocalNowPlaying({
                        ...current,
                        duration: this.audio.duration || current.duration,
                        progress: this.audio.currentTime
                    });
                }
            }, 3000);
            const cardBtn = document.getElementById('nowPlayingCardBtn');
            if (cardBtn) cardBtn.addEventListener('click', () => window.open('/api/now-playing/card', '_blank', 'noopener'));
            const settingsBtn = document.getElementById('nowPlayingSettingsBtn');
            const modal = document.getElementById('nowPlayingModal');
            if (settingsBtn && modal) {
                settingsBtn.addEventListener('click', () => { modal.classList.remove('hidden'); this.loadNowPlayingConnections(); });
                modal.addEventListener('click', (e) => { if (e.target === modal) modal.classList.add('hidden'); });
                document.getElementById('nowPlayingModalClose').addEventListener('click', () => modal.classList.add('hidden'));
                document.getElementById('nowPlayingConnectionForm').addEventListener('submit', (e) => this.addNowPlayingConnection(e));
            }
            fetch('/api/now-playing/platforms', { credentials: 'same-origin' }).then(r => r.ok ? r.json() : {}).then(platforms => {
                this._nowPlayingPlatforms = platforms || {};
                this._fillNowPlayingPlatformSelect();
            }).catch(() => {});
        },
        _fillNowPlayingPlatformSelect(selected = '') {
            const select = document.getElementById('npPlatform');
            if (!select) return;
            const entries = Object.entries(this._nowPlayingPlatforms || {});
            select.innerHTML = '<option value="">Выберите платформу</option>' + entries.map(([id, name]) => `<option value="${id}">${this.escapeHtml(name)}</option>`).join('');
            select.value = selected;
        },
        async loadNowPlayingConnections() {
            const platformSelect = document.getElementById('npPlatform');
            if (platformSelect && !platformSelect.dataset.loaded) {
                try {
                    const r = await fetch('/api/now-playing/platforms', { credentials: 'same-origin' });
                    if (r.ok) { this._nowPlayingPlatforms = await r.json(); this._fillNowPlayingPlatformSelect(); }
                    platformSelect.dataset.loaded = '1';
                } catch {}
            }
            const list = document.getElementById('npConnectionsList');
            if (!list) return;
            list.innerHTML = '<div class="np-empty">Загрузка...</div>';
            try {
                const data = await (await fetch('/api/now-playing/status', { credentials: 'same-origin', cache: 'no-store' })).json();
                list.innerHTML = !data.connections?.length ? '<div class="np-empty">Пока нет внешних подключений</div>' : data.connections.map(c => `
                    <div class="np-connection">
                        <div class="np-connection-main">
                            <div class="np-connection-name">${this.escapeHtml(c.label || this._nowPlayingPlatforms[c.platform] || c.platform)}</div>
                            <div class="np-connection-detail">${this.escapeHtml(this._nowPlayingPlatforms[c.platform] || c.platform)} • ключ ...${this.escapeHtml(c.credential_hint || '')}</div>
                        </div>
                        <div class="np-connection-actions">
                            <select data-id="${c.id}" data-role="toggle"><option value="true" ${c.enabled ? 'selected' : ''}>Вкл</option><option value="false" ${!c.enabled ? 'selected' : ''}>Выкл</option></select>
                            <button type="button" data-id="${c.id}" data-role="delete">✕</button>
                        </div>
                    </div>`).join('');
                list.querySelectorAll('[data-role="toggle"]').forEach(sel => sel.addEventListener('change', () => this.updateNowPlayingConnection(sel.dataset.id, { enabled: sel.value === 'true' })));
                list.querySelectorAll('[data-role="delete"]').forEach(btn => btn.addEventListener('click', () => this.deleteNowPlayingConnection(btn.dataset.id)));
            } catch {
                list.innerHTML = '<div class="np-empty">Не удалось загрузить подключения</div>';
            }
        },
        _showNowPlayingNotice(message, isError = false) {
            const el = document.getElementById('npConnectionNotice');
            if (!el) return;
            el.textContent = message;
            el.style.display = message ? 'block' : 'none';
            el.style.color = isError ? 'var(--error)' : 'var(--success)';
        },
        async addNowPlayingConnection(event) {
            event.preventDefault();
            const form = event.currentTarget;
            const payload = {
                platform: document.getElementById('npPlatform').value,
                credential: document.getElementById('npCredential').value.trim(),
                label: document.getElementById('npLabel').value.trim()
            };
            if (!payload.platform || !payload.credential) return;
            this._showNowPlayingNotice('Проверяю подключение...');
            try {
                const res = await fetch('/api/now-playing/connections', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
                const data = await res.json();
                if (res.ok) {
                    form.reset();
                    this._showNowPlayingNotice(data.warning || 'Подключено', !!data.warning);
                    this.loadNowPlayingConnections();
                } else {
                    this._showNowPlayingNotice(data.error || 'Не удалось подключить', true);
                }
            } catch { this._showNowPlayingNotice('Сервер недоступен', true); }
        },
        async updateNowPlayingConnection(id, patch) {
            try { await fetch(`/api/now-playing/connections/${id}`, { method: 'PATCH', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(patch) }); }
            finally { this.loadNowPlayingConnections(); }
        },
        async deleteNowPlayingConnection(id) {
            try { await fetch(`/api/now-playing/connections/${id}`, { method: 'DELETE', credentials: 'same-origin' }); }
            finally { this.loadNowPlayingConnections(); }
        },
        async _fetchNowPlaying() {
            try {
                const response = await fetch('/api/now-playing/status', { cache: 'no-store' });
                if (!response.ok) return;
                this._renderNowPlaying(await response.json());
            } catch {}
        },
        _renderNowPlaying(data) {
            const widget = document.getElementById('nowPlayingWidget');
            const track = data?.track;
            if (!widget || !track) {
                widget?.classList.add('hidden');
                return;
            }
            widget.classList.remove('hidden');
            const platformName = data.platform === 'local' ? 'Локально'
                : this._nowPlayingPlatforms?.[data.platform] || data.platform || 'Платформа';
            document.getElementById('nowPlayingPlatform').textContent = platformName;
            document.getElementById('nowPlayingTitle').textContent = track.title || 'Без названия';
            document.getElementById('nowPlayingArtist').textContent = this._artistAlbumLine(track) || 'Неизвестный исполнитель';
            const progress = Number(track.progress || 0);
            const duration = Number(track.duration || 0);
            document.getElementById('nowPlayingProgressBar').style.width =
                duration > 0 ? `${Math.min(100, progress / duration * 100)}%` : '0%';
            const cover = document.getElementById('nowPlayingCover');
            if (typeof track.cover === 'string' && track.cover) {
                cover.src = track.cover;
                cover.classList.remove('hidden');
                cover.onerror = () => { cover.classList.add('hidden'); };
            } else {
                cover.removeAttribute('src');
                cover.classList.add('hidden');
            }
            const link = document.getElementById('nowPlayingLink');
            if (track.link) {
                link.href = track.link;
                link.classList.remove('hidden');
            } else {
                link.classList.add('hidden');
                link.removeAttribute('href');
            }
        },
        async _updateLocalNowPlaying(trackOrAction) {
            if (!this.currentUser) return;
            const isPause = trackOrAction?.action === 'pause';
            if (!isPause && !trackOrAction?.filename) return;
            const payload = isPause ? { action: 'pause' } : {
                filename: trackOrAction.filename,
                title: trackOrAction.title,
                artist: trackOrAction.artist,
                album: trackOrAction.album,
                cover: trackOrAction.cover,
                duration: Math.round(trackOrAction.duration || this.audio.duration || 0),
                progress: Math.round(trackOrAction.progress || this.audio.currentTime || 0)
            };
            try { await fetch('/api/now-playing/local', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            }); } catch {}
        }
    });
}
