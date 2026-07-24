document.addEventListener('DOMContentLoaded', function () {
    // --------------------------------------------------
    // 1. Dark Mode / Light Mode Toggle
    // --------------------------------------------------
    const themeToggleBtn = document.getElementById('theme-toggle');
    const currentTheme = localStorage.getItem('theme') || 'light';
    
    // Set initial theme
    document.documentElement.setAttribute('data-theme', currentTheme);
    updateThemeIcon(currentTheme);

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', function () {
            let theme = document.documentElement.getAttribute('data-theme');
            let newTheme = theme === 'dark' ? 'light' : 'dark';
            
            document.documentElement.setAttribute('data-theme', newTheme);
            localStorage.setItem('theme', newTheme);
            updateThemeIcon(newTheme);
        });
    }

    function updateThemeIcon(theme) {
        if (!themeToggleBtn) return;
        const icon = themeToggleBtn.querySelector('i');
        if (theme === 'dark') {
            icon.className = 'fas fa-sun';
            themeToggleBtn.title = 'Switch to Light Mode';
        } else {
            icon.className = 'fas fa-moon';
            themeToggleBtn.title = 'Switch to Dark Mode';
        }
    }

    // --------------------------------------------------
    // 2. Sidebar Toggle (Mobile Responsive)
    // --------------------------------------------------
    const sidebarToggleBtn = document.getElementById('sidebar-toggle');
    const sidebar = document.querySelector('.sidebar');
    
    if (sidebarToggleBtn && sidebar) {
        sidebarToggleBtn.addEventListener('click', function (e) {
            e.stopPropagation();
            sidebar.classList.toggle('active');
        });

        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', function (e) {
            if (window.innerWidth <= 992 && sidebar.classList.contains('active')) {
                if (!sidebar.contains(e.target) && e.target !== sidebarToggleBtn) {
                    sidebar.classList.remove('active');
                }
            }
        });
    }

    // --------------------------------------------------
    // 3. Password Strength Indicator (Register Page)
    // --------------------------------------------------
    const passwordInput = document.getElementById('password');
    const strengthBar = document.querySelector('.pw-strength-progress');
    const strengthText = document.querySelector('.pw-strength-text');

    if (passwordInput && strengthBar && strengthText) {
        passwordInput.addEventListener('input', function () {
            const val = passwordInput.value;
            let score = 0;
            
            if (val.length >= 8) score++;
            if (/[A-Z]/.test(val)) score++;
            if (/[a-z]/.test(val)) score++;
            if (/[0-9]/.test(val)) score++;
            if (/[@$!%*?&]/.test(val)) score++;

            let pct = (score / 5) * 100;
            strengthBar.style.width = pct + '%';

            if (val.length === 0) {
                strengthBar.style.width = '0%';
                strengthText.innerText = '';
                strengthText.className = 'pw-strength-text text-muted';
            } else if (score <= 2) {
                strengthBar.style.backgroundColor = '#ef4444'; // Danger red
                strengthText.innerText = 'Weak Password';
                strengthText.className = 'pw-strength-text text-danger';
            } else if (score <= 4) {
                strengthBar.style.backgroundColor = '#f59e0b'; // Warning orange
                strengthText.innerText = 'Medium Password';
                strengthText.className = 'pw-strength-text text-warning';
            } else {
                strengthBar.style.backgroundColor = '#10b981'; // Success green
                strengthText.innerText = 'Strong Password';
                strengthText.className = 'pw-strength-text text-success';
            }
        });
    }

    // --------------------------------------------------
    // 4. Auto-Dismiss Alert Messages & Toast Dismissal
    // --------------------------------------------------
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000); // Auto close after 5 seconds
    });

    // --------------------------------------------------
    // 5. Loading Spinner Control
    // --------------------------------------------------
    const forms = document.querySelectorAll('form');
    const spinner = document.getElementById('loading-overlay');
    
    if (spinner) {
        forms.forEach(function(form) {
            form.addEventListener('submit', function() {
                // Check if form is valid before launching spinner (if standard browser validation is active)
                if (form.checkValidity()) {
                    spinner.classList.add('active');
                }
            });
        });
    }

    // --------------------------------------------------
    // 6. Show/Hide Password Toggle
    // --------------------------------------------------
    const togglePasswordBtns = document.querySelectorAll('.toggle-password');
    togglePasswordBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            const targetId = this.getAttribute('data-target');
            const targetInput = document.getElementById(targetId);
            const icon = this.querySelector('i');
            
            if (targetInput.type === 'password') {
                targetInput.type = 'text';
                icon.classList.remove('fa-eye');
                icon.classList.add('fa-eye-slash');
            } else {
                targetInput.type = 'password';
                icon.classList.remove('fa-eye-slash');
                icon.classList.add('fa-eye');
            }
        });
    });
});
