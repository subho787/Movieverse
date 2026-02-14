/* ============================================
   Authentication JavaScript
   Login, Signup form validation, password strength
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {

    initPasswordToggle();
    initPasswordStrength();
    initUsernameCheck();
    initEmailCheck();
    initGenderPills();
    initSignupValidation();
    initLoginValidation();
});

/* ---------- Password Visibility Toggle ---------- */

function initPasswordToggle() {
    document.querySelectorAll('.password-toggle-btn').forEach(btn => {
        btn.addEventListener('click', function () {
            const input = this.parentElement.querySelector('input');
            if (input.type === 'password') {
                input.type = 'text';
                this.textContent = '🙈';
            } else {
                input.type = 'password';
                this.textContent = '👁';
            }
        });
    });
}

/* ---------- Password Strength Meter ---------- */

function initPasswordStrength() {
    const passwordInput = document.getElementById('signupPassword');
    if (!passwordInput) return;

    const strengthBar = document.querySelector('.password-strength-fill');
    const strengthLabel = document.querySelector('.password-strength-label');
    const criteria = document.querySelectorAll('.password-criteria li');

    passwordInput.addEventListener('input', debounce(function () {
        const password = this.value;

        if (!password) {
            if (strengthBar) {
                strengthBar.style.width = '0%';
                strengthBar.style.background = 'transparent';
            }
            if (strengthLabel) strengthLabel.textContent = '';
            criteria.forEach(c => c.classList.remove('met'));
            return;
        }

        // Check criteria locally for instant feedback
        const checks = {
            length: password.length >= 8,
            upper: /[A-Z]/.test(password),
            lower: /[a-z]/.test(password),
            digit: /\d/.test(password),
            special: /[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\\/~`]/.test(password)
        };

        // Update criteria list
        criteria.forEach(li => {
            const type = li.dataset.criteria;
            if (type && checks[type]) {
                li.classList.add('met');
            } else {
                li.classList.remove('met');
            }
        });

        // Calculate score
        let score = 0;
        if (password.length >= 8) score += 20;
        if (password.length >= 12) score += 10;
        if (password.length >= 16) score += 10;
        if (checks.lower) score += 10;
        if (checks.upper) score += 15;
        if (checks.digit) score += 15;
        if (checks.special) score += 20;

        // Common patterns penalty
        const common = ['password', '123456', 'qwerty', 'abc123', 'admin'];
        if (common.some(p => password.toLowerCase().includes(p))) {
            score = Math.max(score - 30, 0);
        }

        // Update UI
        let label, color;
        if (score >= 80) { label = 'Strong'; color = '#28a745'; }
        else if (score >= 60) { label = 'Good'; color = '#17a2b8'; }
        else if (score >= 40) { label = 'Fair'; color = '#ffc107'; }
        else { label = 'Weak'; color = '#dc3545'; }

        if (strengthBar) {
            strengthBar.style.width = score + '%';
            strengthBar.style.background = color;
        }
        if (strengthLabel) {
            strengthLabel.textContent = label;
            strengthLabel.style.color = color;
        }

    }, 150));
}

function debounce(func, wait) {
    let timeout;
    return function (...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

/* ---------- Username Availability Check ---------- */

function initUsernameCheck() {
    const usernameInput = document.getElementById('signupUsername');
    if (!usernameInput) return;

    const checkEl = document.querySelector('.username-check');

    usernameInput.addEventListener('input', debounce(function () {
        const username = this.value.trim();

        if (!checkEl) return;

        if (username.length < 3) {
            checkEl.classList.remove('visible');
            return;
        }

        fetch('/check-username', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username })
        })
            .then(r => r.json())
            .then(data => {
                checkEl.classList.add('visible');
                if (data.available) {
                    checkEl.className = 'username-check visible available';
                    checkEl.innerHTML = '✓ ' + data.message;
                    usernameInput.classList.remove('is-invalid');
                    usernameInput.classList.add('is-valid');
                } else {
                    checkEl.className = 'username-check visible taken';
                    checkEl.innerHTML = '✕ ' + data.message;
                    usernameInput.classList.remove('is-valid');
                    usernameInput.classList.add('is-invalid');
                }
            })
            .catch(() => {
                checkEl.classList.remove('visible');
            });
    }, 400));
}

/* ---------- Email Availability Check ---------- */

function initEmailCheck() {
    const emailInput = document.getElementById('signupEmail');
    if (!emailInput) return;

    emailInput.addEventListener('blur', function () {
        const email = this.value.trim();
        if (!email || !email.includes('@')) return;

        fetch('/check-email', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email })
        })
            .then(r => r.json())
            .then(data => {
                if (!data.available) {
                    emailInput.classList.add('is-invalid');
                    emailInput.classList.remove('is-valid');
                    const hint = emailInput.parentElement.querySelector('.form-error');
                    if (hint) hint.textContent = data.message;
                } else {
                    emailInput.classList.remove('is-invalid');
                    emailInput.classList.add('is-valid');
                    const hint = emailInput.parentElement.querySelector('.form-error');
                    if (hint) hint.textContent = '';
                }
            })
            .catch(() => { });
    });
}

/* ---------- Gender Pills ---------- */

function initGenderPills() {
    const pills = document.querySelectorAll('.gender-pill');
    const hiddenInput = document.getElementById('genderInput');

    pills.forEach(pill => {
        pill.addEventListener('click', function () {
            pills.forEach(p => p.classList.remove('selected'));
            this.classList.add('selected');
            if (hiddenInput) {
                hiddenInput.value = this.dataset.value;
            }
        });
    });
}

/* ---------- Signup Form Validation ---------- */

function initSignupValidation() {
    const form = document.getElementById('signupForm');
    if (!form) return;

    form.addEventListener('submit', function (e) {
        let valid = true;
        const errors = [];

        // Username
        const username = document.getElementById('signupUsername');
        if (username && username.value.trim().length < 3) {
            errors.push('Username must be at least 3 characters');
            username.classList.add('is-invalid');
            valid = false;
        }

        // Email
        const email = document.getElementById('signupEmail');
        if (email && !email.value.includes('@')) {
            errors.push('Please enter a valid email');
            email.classList.add('is-invalid');
            valid = false;
        }

        // Phone
        const phone = document.getElementById('signupPhone');
        if (phone) {
            const cleaned = phone.value.replace(/[\s\-\(\)\+]/g, '');
            if (cleaned.length < 10) {
                errors.push('Please enter a valid phone number');
                phone.classList.add('is-invalid');
                valid = false;
            }
        }

        // Password
        const password = document.getElementById('signupPassword');
        const confirm = document.getElementById('signupConfirmPassword');
        if (password && password.value.length < 8) {
            errors.push('Password must be at least 8 characters');
            password.classList.add('is-invalid');
            valid = false;
        }
        if (password && confirm && password.value !== confirm.value) {
            errors.push('Passwords do not match');
            confirm.classList.add('is-invalid');
            valid = false;
        }

        // Name
        const name = document.getElementById('signupName');
        if (name && name.value.trim().length < 2) {
            errors.push('Please enter your full name');
            name.classList.add('is-invalid');
            valid = false;
        }

        // Gender
        const gender = document.getElementById('genderInput');
        if (gender && !gender.value) {
            errors.push('Please select your gender');
            valid = false;
        }

        // Age
        const age = document.getElementById('signupAge');
        if (age) {
            const ageVal = parseInt(age.value);
            if (isNaN(ageVal) || ageVal < 13 || ageVal > 120) {
                errors.push('Age must be between 13 and 120');
                age.classList.add('is-invalid');
                valid = false;
            }
        }

        // Cookies
        const cookies = document.getElementById('cookiesAccepted');
        if (cookies && !cookies.checked) {
            errors.push('You must accept the cookies policy');
            valid = false;
        }

        if (!valid) {
            e.preventDefault();
            errors.forEach(err => {
                if (window.MovieVerse) {
                    window.MovieVerse.showToast(err, 'error');
                }
            });
        }
    });
}

/* ---------- Login Form Validation ---------- */

function initLoginValidation() {
    const form = document.getElementById('loginForm');
    if (!form) return;

    form.addEventListener('submit', function (e) {
        const identifier = document.getElementById('loginIdentifier');
        const password = document.getElementById('loginPassword');
        let valid = true;

        if (identifier && !identifier.value.trim()) {
            identifier.classList.add('is-invalid');
            valid = false;
        }

        if (password && !password.value) {
            password.classList.add('is-invalid');
            valid = false;
        }

        if (!valid) {
            e.preventDefault();
            if (window.MovieVerse) {
                window.MovieVerse.showToast('Please fill in all fields', 'error');
            }
        }
    });

    // Remove invalid on input
    document.querySelectorAll('#loginForm .form-control').forEach(input => {
        input.addEventListener('input', function () {
            this.classList.remove('is-invalid');
        });
    });
}