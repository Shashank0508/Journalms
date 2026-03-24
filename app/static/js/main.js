/* ============================================================
   Journal Management System — Main JavaScript
   ============================================================ */

document.addEventListener('DOMContentLoaded', function () {

    // ─── Sidebar Toggle (Desktop) ────────────────────────────────
    const sidebar = document.getElementById('sidebar');
    const contentArea = document.getElementById('content');
    const sidebarToggle = document.getElementById('sidebarToggle');

    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', function () {
            sidebar.classList.toggle('collapsed');
            if (contentArea) {
                contentArea.classList.toggle('expanded');
            }
            // Persist state
            const isCollapsed = sidebar.classList.contains('collapsed');
            localStorage.setItem('sidebarCollapsed', isCollapsed);
        });

        // Restore saved state
        const savedState = localStorage.getItem('sidebarCollapsed');
        if (savedState === 'true') {
            sidebar.classList.add('collapsed');
            if (contentArea) contentArea.classList.add('expanded');
        }
    }

    // ─── Mobile Sidebar Toggle ────────────────────────────────────
    const mobileSidebarToggle = document.getElementById('mobileSidebarToggle');

    // Create overlay for mobile
    const overlay = document.createElement('div');
    overlay.className = 'sidebar-overlay';
    overlay.id = 'sidebarOverlay';
    document.body.appendChild(overlay);

    function openMobileSidebar() {
        if (sidebar) sidebar.classList.add('mobile-open');
        overlay.classList.add('active');
        document.body.style.overflow = 'hidden';
    }

    function closeMobileSidebar() {
        if (sidebar) sidebar.classList.remove('mobile-open');
        overlay.classList.remove('active');
        document.body.style.overflow = '';
    }

    if (mobileSidebarToggle) {
        mobileSidebarToggle.addEventListener('click', openMobileSidebar);
    }

    overlay.addEventListener('click', closeMobileSidebar);

    // Close mobile sidebar on nav link click
    document.querySelectorAll('.sidebar-nav .nav-item a, .sidebar .logout-btn').forEach(link => {
        link.addEventListener('click', function () {
            if (window.innerWidth <= 992) {
                closeMobileSidebar();
            }
        });
    });

    // ─── Flash Message Auto-Dismiss ──────────────────────────────
    const alerts = document.querySelectorAll('.alert.alert-dismissible');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        }, 5000);
    });

    // ─── Current Date in Navbar ──────────────────────────────────
    const dateEl = document.getElementById('currentDate');
    if (dateEl) {
        const now = new Date();
        dateEl.textContent = now.toLocaleDateString('en-US', {
            weekday: 'short',
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    }

    // ─── Table Row Clickable ─────────────────────────────────────
    document.querySelectorAll('table.table tbody tr[data-href]').forEach(function (row) {
        row.style.cursor = 'pointer';
        row.addEventListener('click', function () {
            window.location.href = row.dataset.href;
        });
    });

    // ─── Confirm Delete / Dangerous Actions ──────────────────────
    document.querySelectorAll('[data-confirm]').forEach(function (el) {
        el.addEventListener('click', function (e) {
            if (!confirm(el.dataset.confirm)) {
                e.preventDefault();
            }
        });
    });

    // ─── Form Validation Feedback ────────────────────────────────
    const forms = document.querySelectorAll('form[novalidate]');
    forms.forEach(function (form) {
        form.addEventListener('submit', function (event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });

    // ─── Abstract Character Counter ──────────────────────────────
    const abstractField = document.querySelector('textarea[name="abstract"]');
    if (abstractField) {
        const counter = document.createElement('div');
        counter.className = 'form-text text-end';
        counter.id = 'abstractCounter';
        abstractField.parentNode.insertBefore(counter, abstractField.nextSibling);

        function updateCounter() {
            const len = abstractField.value.length;
            counter.textContent = `${len} / 5000 characters`;
            counter.className = 'form-text text-end ' + (len < 50 ? 'text-danger' : 'text-muted');
        }

        abstractField.addEventListener('input', updateCounter);
        updateCounter();
    }

    // ─── Tooltips ────────────────────────────────────────────────
    const tooltipEls = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltipEls.forEach(function (el) {
        new bootstrap.Tooltip(el);
    });

    // ─── Responsive table fix ────────────────────────────────────
    window.addEventListener('resize', function () {
        if (window.innerWidth > 992) {
            closeMobileSidebar();
        }
    });

});
