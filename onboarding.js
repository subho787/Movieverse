/* ============================================
   Onboarding Steps JavaScript
   4-step preference setup wizard
   ============================================ */

document.addEventListener('DOMContentLoaded', function () {
    initOnboarding();
});

function initOnboarding() {
    const container = document.querySelector('.onboarding-container');
    if (!container) return;

    let currentStep = 1;
    const totalSteps = 4;

    const steps = container.querySelectorAll('.step-content');
    const dots = container.querySelectorAll('.step-dot');
    const connectors = container.querySelectorAll('.step-connector');
    const progressFill = container.querySelector('.onboarding-progress-fill');
    const prevBtn = container.querySelector('.btn-prev');
    const nextBtn = container.querySelector('.btn-next');
    const finishBtn = container.querySelector('.btn-finish');
    const skipBtn = container.querySelector('.onboarding-skip');

    // Data collection
    const preferences = {
        website_language: 'English',
        favorite_actors: '',
        preferred_movie_languages: 'English',
        preferred_genres: ''
    };

    // Show initial step
    showStep(1);

    // Next button
    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            collectStepData(currentStep);
            if (currentStep < totalSteps) {
                showStep(currentStep + 1);
            }
        });
    }

    // Previous button
    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            if (currentStep > 1) {
                showStep(currentStep - 1);
            }
        });
    }

    // Finish button
    if (finishBtn) {
        finishBtn.addEventListener('click', () => {
            collectStepData(currentStep);
            submitPreferences();
        });
    }

    // Skip button
    if (skipBtn) {
        skipBtn.addEventListener('click', () => {
            if (confirm('Skip setup? You can change preferences later in your profile.')) {
                submitPreferences();
            }
        });
    }

    function showStep(step) {
        currentStep = step;

        // Update steps visibility
        steps.forEach((s, i) => {
            s.classList.remove('active');
            if (i === step - 1) {
                s.classList.add('active');
            }
        });

        // Update dots
        dots.forEach((d, i) => {
            d.classList.remove('active', 'completed');
            if (i < step - 1) d.classList.add('completed');
            if (i === step - 1) d.classList.add('active');
        });

        // Update connectors
        connectors.forEach((c, i) => {
            c.classList.toggle('active', i < step - 1);
        });

        // Update progress bar
        if (progressFill) {
            progressFill.style.width = ((step / totalSteps) * 100) + '%';
        }

        // Update buttons
        if (prevBtn) {
            prevBtn.style.visibility = step === 1 ? 'hidden' : 'visible';
        }
        if (nextBtn) {
            nextBtn.style.display = step === totalSteps ? 'none' : 'inline-flex';
        }
        if (finishBtn) {
            finishBtn.style.display = step === totalSteps ? 'inline-flex' : 'none';
        }
    }

    function collectStepData(step) {
        switch (step) {
            case 1: // Language
                const selectedLang = container.querySelector('.language-option.selected');
                if (selectedLang) {
                    preferences.website_language = selectedLang.dataset.lang || 'English';
                }
                break;

            case 2: // Actors
                const selectedActors = [];
                container.querySelectorAll('.actor-chip.selected').forEach(chip => {
                    selectedActors.push(chip.dataset.actor);
                });
                // Custom actors
                const customInput = container.querySelector('.custom-actor-input input');
                if (customInput && customInput.value.trim()) {
                    selectedActors.push(customInput.value.trim());
                }
                preferences.favorite_actors = selectedActors.join(',');
                break;

            case 3: // Movie languages
                const selectedLangs = [];
                container.querySelectorAll('.movie-lang-option.selected').forEach(opt => {
                    selectedLangs.push(opt.dataset.lang);
                });
                preferences.preferred_movie_languages = selectedLangs.join(',') || 'English';
                break;

            case 4: // Genres
                const selectedGenres = [];
                container.querySelectorAll('.genre-option.selected').forEach(opt => {
                    selectedGenres.push(opt.dataset.genre);
                });
                preferences.preferred_genres = selectedGenres.join(',');
                break;
        }
    }

    function submitPreferences() {
        const form = document.createElement('form');
        form.method = 'POST';
        form.action = '/onboarding';

        // Add step indicator
        addHiddenField(form, 'step', 'complete');

        // Add all preferences
        Object.keys(preferences).forEach(key => {
            addHiddenField(form, key, preferences[key]);
        });

        document.body.appendChild(form);
        form.submit();
    }

    function addHiddenField(form, name, value) {
        const input = document.createElement('input');
        input.type = 'hidden';
        input.name = name;
        input.value = value;
        form.appendChild(input);
    }

    // Initialize interactive elements

    // Step 1: Language selection
    container.querySelectorAll('.language-option').forEach(opt => {
        opt.addEventListener('click', function () {
            container.querySelectorAll('.language-option').forEach(o => o.classList.remove('selected'));
            this.classList.add('selected');
        });
    });

    // Step 2: Actor chips
    container.querySelectorAll('.actor-chip').forEach(chip => {
        chip.addEventListener('click', function () {
            this.classList.toggle('selected');
        });
    });

    // Step 2: Custom actor add
    const addActorBtn = container.querySelector('.btn-add-actor');
    if (addActorBtn) {
        addActorBtn.addEventListener('click', function () {
            const input = container.querySelector('.custom-actor-input input');
            if (!input || !input.value.trim()) return;

            const actorName = input.value.trim();
            const chipsContainer = container.querySelector('.actor-chips');
            if (!chipsContainer) return;

            const chip = document.createElement('div');
            chip.className = 'actor-chip selected';
            chip.dataset.actor = actorName;
            chip.innerHTML = `${actorName} <span class="remove-icon">✕</span>`;
            chip.addEventListener('click', function () {
                this.classList.toggle('selected');
            });
            chipsContainer.appendChild(chip);
            input.value = '';
        });
    }

    // Step 3: Movie language options
    container.querySelectorAll('.movie-lang-option').forEach(opt => {
        opt.addEventListener('click', function () {
            this.classList.toggle('selected');
        });
    });

    // Step 4: Genre options
    container.querySelectorAll('.genre-option').forEach(opt => {
        opt.addEventListener('click', function () {
            this.classList.toggle('selected');
        });
    });
}