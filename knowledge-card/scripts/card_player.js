(function() {
    var audio = document.getElementById('podcast-audio');
    var playBtn = document.getElementById('play-btn');
    var progressBar = document.getElementById('progress-bar');
    var progressFill = document.getElementById('progress-fill');
    var currentTimeEl = document.getElementById('current-time');
    var durationEl = document.getElementById('duration-time');
    var speedBtn = document.getElementById('speed-btn');
    var speeds = [1, 1.25, 1.5, 1.75, 2, 0.75];
    var speedIndex = 0;

    if (!audio) return;

    function formatTime(s) {
        s = Math.floor(s || 0);
        if (s >= 3600) {
            var h = Math.floor(s / 3600);
            var m = Math.floor((s % 3600) / 60);
            var sec = s % 60;
            return h.toString().padStart(2,'0') + ':' + m.toString().padStart(2,'0') + ':' + sec.toString().padStart(2,'0');
        }
        var m = Math.floor(s / 60);
        var sec = s % 60;
        return m.toString().padStart(2,'0') + ':' + sec.toString().padStart(2,'0');
    }

    function updatePlayIcon() {
        if (!playBtn) return;
        if (audio.paused) {
            playBtn.innerHTML = '<svg viewBox="0 0 24 24"><polygon points="8,5 19,12 8,19"/></svg>';
        } else {
            playBtn.innerHTML = '<svg viewBox="0 0 24 24"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg>';
        }
    }

    if (playBtn) {
        playBtn.addEventListener('click', function() {
            if (audio.paused) audio.play();
            else audio.pause();
        });
    }

    audio.addEventListener('play', updatePlayIcon);
    audio.addEventListener('pause', updatePlayIcon);

    audio.addEventListener('timeupdate', function() {
        if (!audio.duration) return;
        var pct = (audio.currentTime / audio.duration) * 100;
        if (progressFill) progressFill.style.width = pct + '%';
        if (currentTimeEl) currentTimeEl.textContent = formatTime(audio.currentTime);

        document.querySelectorAll('.timestamp-link').forEach(function(el) {
            var t = parseFloat(el.dataset.time);
            var parentP = el.closest('p');
            var nextP = parentP ? parentP.nextElementSibling : null;
            var nextT = audio.duration;
            if (nextP) {
                var nextLink = nextP.querySelector('.timestamp-link');
                if (nextLink) nextT = parseFloat(nextLink.dataset.time);
            }
            if (audio.currentTime >= t && audio.currentTime < nextT) {
                el.classList.add('active');
            } else {
                el.classList.remove('active');
            }
        });
    });

    audio.addEventListener('loadedmetadata', function() {
        if (durationEl) durationEl.textContent = formatTime(audio.duration);
    });

    if (progressBar) {
        progressBar.addEventListener('click', function(e) {
            var rect = progressBar.getBoundingClientRect();
            var pct = (e.clientX - rect.left) / rect.width;
            audio.currentTime = pct * (audio.duration || 0);
        });
    }

    if (speedBtn) {
        speedBtn.addEventListener('click', function() {
            speedIndex = (speedIndex + 1) % speeds.length;
            audio.playbackRate = speeds[speedIndex];
            speedBtn.textContent = speeds[speedIndex] + 'x';
        });
    }

    document.addEventListener('keydown', function(e) {
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
        if (e.code === 'Space') {
            e.preventDefault();
            if (audio.paused) audio.play();
            else audio.pause();
        }
        if (e.code === 'ArrowLeft') {
            audio.currentTime = Math.max(0, audio.currentTime - 10);
        }
        if (e.code === 'ArrowRight') {
            audio.currentTime = Math.min(audio.duration || 0, audio.currentTime + 10);
        }
    });

    updatePlayIcon();
})();

function seekAudio(seconds) {
    var audio = document.getElementById('podcast-audio');
    if (!audio) return;
    audio.currentTime = seconds;
    audio.play();
}
