/**
 * main.js — Skrip umum: toggle tema terang/gelap & micro-animations.
 * Menggunakan try-catch defensif agar kompatibel dengan Simple Browser VS Code / Iframe sandbox.
 */

function getSavedTheme() {
    try {
        if (typeof window !== 'undefined' && window.localStorage) {
            return localStorage.getItem('theme') || 'light';
        }
    } catch (e) {
        console.warn('localStorage tidak tersedia, menggunakan tema default light:', e);
    }
    return 'light';
}

function saveTheme(theme) {
    try {
        if (typeof window !== 'undefined' && window.localStorage) {
            localStorage.setItem('theme', theme);
        }
    } catch (e) {
        console.warn('Gagal menyimpan tema ke localStorage:', e);
    }
}

// Inisialisasi tema saat skrip dimuat
(function initTheme() {
    const saved = getSavedTheme();
    document.documentElement.setAttribute('data-theme', saved);
})();

// Jalankan micro-interactions setelah DOM siap
document.addEventListener('DOMContentLoaded', function() {
    const current = document.documentElement.getAttribute('data-theme') || 'light';
    updateThemeButton(current);

    // 1. Animasi Hitung Cepat KPI (Count-up micro-animation)
    initKpiCountUp();

    // 2. Alert Dismissible & Auto-fadeout
    initAlerts();

    // 3. Ripple effect pada tombol
    initButtonRipples();
});

function toggleTheme() {
    const current = document.documentElement.getAttribute('data-theme') || 'light';
    const next = current === 'light' ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', next);
    saveTheme(next);
    updateThemeButton(next);
}

function updateThemeButton(theme) {
    const btn = document.getElementById('theme-btn');
    if (btn) {
        btn.textContent = theme === 'light' ? '🌙 Mode Gelap' : '☀️ Mode Terang';
    }
}

/**
 * Micro-animation: Count-up angka pada kartu KPI
 */
function initKpiCountUp() {
    const kpiValues = document.querySelectorAll('.kpi-value');
    kpiValues.forEach(el => {
        // Cek jika elemen berisi teks angka / persentase
        const text = el.childNodes[0] ? el.childNodes[0].textContent.trim() : el.textContent.trim();
        const match = text.match(/^([0-9]+(\.[0-9]+)?)(.*)$/);
        if (!match) return;

        const targetNum = parseFloat(match[1]);
        const suffix = match[3] || '';
        const isDecimal = match[1].includes('.');
        const duration = 600; // ms
        const startTime = performance.now();

        function animateNumber(now) {
            const progress = Math.min((now - startTime) / duration, 1);
            // Ease-out cubic
            const easeProgress = 1 - Math.pow(1 - progress, 3);
            const currentNum = targetNum * easeProgress;

            const formatted = isDecimal ? currentNum.toFixed(2) : Math.round(currentNum);
            if (el.childNodes[0]) {
                el.childNodes[0].textContent = formatted + suffix + ' ';
            } else {
                el.textContent = formatted + suffix;
            }

            if (progress < 1) {
                requestAnimationFrame(animateNumber);
            }
        }
        requestAnimationFrame(animateNumber);
    });
}

/**
 * Micro-animation: Alert auto-dismiss & close button
 */
function initAlerts() {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        // Tambahkan tombol tutup jika belum ada
        if (!alert.querySelector('.alert-close')) {
            const closeBtn = document.createElement('button');
            closeBtn.type = 'button';
            closeBtn.className = 'alert-close';
            closeBtn.innerHTML = '&times;';
            closeBtn.setAttribute('aria-label', 'Tutup');
            closeBtn.onclick = function() {
                dismissAlert(alert);
            };
            alert.appendChild(closeBtn);
        }

        // Auto-dismiss alert sukses setelah 5 detik
        if (alert.classList.contains('alert-success')) {
            setTimeout(() => {
                dismissAlert(alert);
            }, 5000);
        }
    });
}

function dismissAlert(alert) {
    if (!alert) return;
    alert.style.opacity = '0';
    alert.style.transform = 'translateY(-8px) scale(0.98)';
    setTimeout(() => {
        alert.remove();
    }, 300);
}

/**
 * Micro-interaction: Subtle button click ripple
 */
function initButtonRipples() {
    const buttons = document.querySelectorAll('.btn');
    buttons.forEach(btn => {
        btn.addEventListener('click', function(e) {
            const rect = btn.getBoundingClientRect();
            const ripple = document.createElement('span');
            ripple.style.position = 'absolute';
            ripple.style.borderRadius = '50%';
            ripple.style.transform = 'scale(0)';
            ripple.style.pointerEvents = 'none';
            ripple.style.background = 'rgba(255, 255, 255, 0.35)';
            ripple.style.width = ripple.style.height = Math.max(rect.width, rect.height) * 2 + 'px';
            ripple.style.left = (e.clientX - rect.left - Math.max(rect.width, rect.height)) + 'px';
            ripple.style.top = (e.clientY - rect.top - Math.max(rect.width, rect.height)) + 'px';
            ripple.style.animation = 'rippleEffect 0.6s ease-out';
            ripple.className = 'btn-ripple';

            btn.appendChild(ripple);
            setTimeout(() => {
                ripple.remove();
            }, 600);
        });
    });
}

/**
 * Responsive: Toggle Sidebar pada layar mobile & tablet
 */
function toggleSidebar() {
    const sidebar = document.querySelector('.sidebar');
    const backdrop = document.getElementById('sidebarBackdrop');
    if (sidebar) {
        const isOpen = sidebar.classList.toggle('open');
        if (backdrop) {
            backdrop.classList.toggle('active', isOpen);
        }
        if (window.innerWidth <= 1023) {
            document.body.style.overflow = isOpen ? 'hidden' : '';
        }
    }
}

function closeSidebar() {
    const sidebar = document.querySelector('.sidebar');
    const backdrop = document.getElementById('sidebarBackdrop');
    if (sidebar && sidebar.classList.contains('open')) {
        sidebar.classList.remove('open');
        if (backdrop) {
            backdrop.classList.remove('active');
        }
        document.body.style.overflow = '';
    }
}

// Tutup sidebar jika menekan tombol Escape
document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
        closeSidebar();
    }
});

// Kembalikan overflow body jika layar di-resize ke ukuran desktop
window.addEventListener('resize', function() {
    if (window.innerWidth > 1023) {
        closeSidebar();
    }
});

