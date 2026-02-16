// Quiz game - focused on answering questions without racing mechanics

// Custom modal function for error messages
function showCustomAlert(title, message, details = null) {
    // Create modal overlay
    const overlay = document.createElement('div');
    overlay.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0, 0, 0, 0.6);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 9999;
        animation: fadeIn 0.3s ease;
    `;

    // Create modal box
    const modal = document.createElement('div');
    modal.style.cssText = `
        background: white;
        border-radius: 16px;
        padding: 0;
        max-width: 500px;
        width: 90%;
        max-height: 90vh;
        display: flex;
        flex-direction: column;
        box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
        animation: slideIn 0.3s ease;
        overflow: hidden;
    `;

    // Create header
    const header = document.createElement('div');
    header.style.cssText = `
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        padding: 24px;
        text-align: center;
    `;
    
    const warningIcon = document.createElement('div');
    warningIcon.innerHTML = '⚠️';
    warningIcon.style.cssText = `
        font-size: 48px;
        margin-bottom: 12px;
    `;
    
    const titleEl = document.createElement('h3');
    titleEl.textContent = title;
    titleEl.style.cssText = `
        color: white;
        margin: 0;
        font-size: 24px;
        font-weight: 700;
    `;
    
    header.appendChild(warningIcon);
    header.appendChild(titleEl);

    // Create body
    const body = document.createElement('div');
    body.style.cssText = `
        padding: 24px;
        color: #333;
        overflow-y: auto;
        flex: 1;
    `;

    const messageEl = document.createElement('p');
    messageEl.textContent = message;
    messageEl.style.cssText = `
        font-size: 16px;
        line-height: 1.6;
        margin: 0 0 16px 0;
        color: #555;
    `;
    body.appendChild(messageEl);

    if (details) {
        const detailsEl = document.createElement('div');
        detailsEl.style.cssText = `
            background: #f8f9fa;
            padding: 16px;
            border-radius: 8px;
            margin-bottom: 16px;
            border-left: 4px solid #f5576c;
        `;
        
        for (const [key, value] of Object.entries(details)) {
            const detailRow = document.createElement('div');
            detailRow.style.cssText = `
                margin: 8px 0;
                font-size: 15px;
            `;
            detailRow.innerHTML = `<strong>${key}:</strong> ${value}`;
            detailsEl.appendChild(detailRow);
        }
        
        body.appendChild(detailsEl);
    }

    // Create footer with button
    const footer = document.createElement('div');
    footer.style.cssText = `
        padding: 0 24px 24px 24px;
        flex-shrink: 0;
    `;

    const okButton = document.createElement('button');
    okButton.textContent = 'OK';
    okButton.style.cssText = `
        width: 100%;
        padding: 14px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        font-size: 16px;
        font-weight: 600;
        cursor: pointer;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    `;

    okButton.onmouseover = () => {
        okButton.style.transform = 'translateY(-2px)';
        okButton.style.boxShadow = '0 8px 20px rgba(102, 126, 234, 0.4)';
    };
    
    okButton.onmouseout = () => {
        okButton.style.transform = 'translateY(0)';
        okButton.style.boxShadow = 'none';
    };

    okButton.onclick = () => {
        overlay.style.animation = 'fadeOut 0.3s ease';
        setTimeout(() => overlay.remove(), 300);
    };

    footer.appendChild(okButton);

    // Assemble modal
    modal.appendChild(header);
    modal.appendChild(body);
    modal.appendChild(footer);
    overlay.appendChild(modal);

    // Add CSS animations
    const style = document.createElement('style');
    style.textContent = `
        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }
        @keyframes fadeOut {
            from { opacity: 1; }
            to { opacity: 0; }
        }
        @keyframes slideIn {
            from { transform: translateY(-50px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }
        @keyframes slideInRight {
            from { transform: translateX(100px); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
    `;
    document.head.appendChild(style);

    // Add to page
    document.body.appendChild(overlay);

    // Close on overlay click
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
            overlay.style.animation = 'fadeOut 0.3s ease';
            setTimeout(() => overlay.remove(), 300);
        }
    });

    // Close on Escape key
    const escapeHandler = (e) => {
        if (e.key === 'Escape') {
            overlay.style.animation = 'fadeOut 0.3s ease';
            setTimeout(() => overlay.remove(), 300);
            document.removeEventListener('keydown', escapeHandler);
        }
    };
    document.addEventListener('keydown', escapeHandler);
}

// Function to open image in modal/lightbox
function openImageModal(imageUrl) {
    // Create modal overlay
    const overlay = document.createElement('div');
    overlay.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0, 0, 0, 0.9);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 10000;
        animation: fadeIn 0.3s ease;
        padding: 20px;
    `;

    // Create image container
    const imageContainer = document.createElement('div');
    imageContainer.style.cssText = `
        max-width: 95%;
        max-height: 95%;
        position: relative;
        animation: zoomIn 0.3s ease;
    `;

    // Create the image
    const img = document.createElement('img');
    img.src = imageUrl;
    img.alt = 'Question image';
    img.style.cssText = `
        max-width: 100%;
        max-height: 90vh;
        border-radius: 8px;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5);
        display: block;
    `;

    // Create close button
    const closeBtn = document.createElement('button');
    closeBtn.innerHTML = '&times;';
    closeBtn.style.cssText = `
        position: absolute;
        top: -15px;
        right: -15px;
        width: 40px;
        height: 40px;
        background: white;
        color: #333;
        border: none;
        border-radius: 50%;
        font-size: 28px;
        font-weight: bold;
        cursor: pointer;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
        display: flex;
        align-items: center;
        justify-content: center;
        transition: all 0.2s ease;
        line-height: 1;
        padding: 0;
    `;

    closeBtn.onmouseover = () => {
        closeBtn.style.background = '#f44336';
        closeBtn.style.color = 'white';
        closeBtn.style.transform = 'rotate(90deg) scale(1.1)';
    };

    closeBtn.onmouseout = () => {
        closeBtn.style.background = 'white';
        closeBtn.style.color = '#333';
        closeBtn.style.transform = 'rotate(0deg) scale(1)';
    };

    closeBtn.onclick = () => {
        overlay.style.animation = 'fadeOut 0.3s ease';
        setTimeout(() => overlay.remove(), 300);
    };

    // Add hint text
    const hint = document.createElement('div');
    hint.style.cssText = `
        position: fixed;
        bottom: 30px;
        left: 50%;
        transform: translateX(-50%);
        background: rgba(255, 255, 255, 0.9);
        color: #333;
        padding: 10px 20px;
        border-radius: 20px;
        font-size: 14px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
    `;
    hint.textContent = 'Press ESC or click outside to close';

    // Assemble the modal
    imageContainer.appendChild(img);
    imageContainer.appendChild(closeBtn);
    overlay.appendChild(imageContainer);
    overlay.appendChild(hint);

    // Add CSS animations
    const style = document.createElement('style');
    style.textContent = `
        @keyframes zoomIn {
            from { transform: scale(0.8); opacity: 0; }
            to { transform: scale(1); opacity: 1; }
        }
    `;
    if (!document.querySelector('style[data-image-modal]')) {
        style.setAttribute('data-image-modal', 'true');
        document.head.appendChild(style);
    }

    // Add to page
    document.body.appendChild(overlay);

    // Close on overlay click (but not on image click)
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
            overlay.style.animation = 'fadeOut 0.3s ease';
            setTimeout(() => overlay.remove(), 300);
        }
    });

    // Close on Escape key
    const escapeHandler = (e) => {
        if (e.key === 'Escape') {
            overlay.style.animation = 'fadeOut 0.3s ease';
            setTimeout(() => overlay.remove(), 300);
            document.removeEventListener('keydown', escapeHandler);
        }
    };
    document.addEventListener('keydown', escapeHandler);
}

// Wrap initialization in DOMContentLoaded to ensure DOM is ready
document.addEventListener('DOMContentLoaded', function() {
(function () {
    const root = document.getElementById('dino-game-root');
    if (!root) {
        console.warn('dino-game-root element not found. Skipping initialization.');
        return;
    }

    const screens = {
        lobby: document.getElementById('dino-lobby-screen'),
        game: document.getElementById('dino-game-screen'),
        review: document.getElementById('dino-review-screen'),
        results: document.getElementById('dino-results-screen'),
    };

    const cfg = window.DINO_GAME_CONFIG || {};
    const studentName = cfg.studentName || 'You';
    let subjectCategories = Array.isArray(cfg.subjectCategories) ? cfg.subjectCategories : [];
    let allFolders = Array.isArray(cfg.folders) ? cfg.folders : [];
    const questionsApiUrl = cfg.questionsApiUrl || '/api/dino-game/questions/';
    const saveAnswerUrl = cfg.saveAnswerUrl || '/api/dino-game/save-answer/';
    const batchSaveAnswerUrl = cfg.batchSaveAnswerUrl || '/api/dino-game/batch-save-answers/';
    const subjectsApiUrl = cfg.subjectsApiUrl || '/api/dino-game/subjects/';
    const academicYear = cfg.academicYear || '2025-2026';
    
    // Queue for failed answer saves with retry mechanism
    let answerSaveQueue = [];
    let isSavingQueue = false;

    // Lobby elements
    const subjectListEl = document.getElementById('dino-subject-list');
    const questionTypeGroupEl = document.getElementById('dino-question-type-group');
    const folderGroupEl = document.getElementById('dino-folder-group');
    const folderListEl = document.getElementById('dino-folder-list');
    const startBtn = document.getElementById('dino-start-btn');
    const semesterSelector = document.getElementById('semester-selector');
    const currentSemesterDisplay = document.getElementById('current-semester-display');
    
    console.log('=== QUIZ GAME INITIALIZATION ===');
    console.log('Config:', cfg);
    console.log('Subject categories loaded:', subjectCategories);
    console.log('Subject count:', subjectCategories.length);

    // Game HUD
    const scoreEl = document.getElementById('dino-score');
    const timeEl = document.getElementById('dino-time');
    const questionCountEl = document.getElementById('dino-question-count');

    // Quiz
    const quizPanelEl = document.getElementById('dino-quiz-panel');
    const quizSubjectLabelEl = document.getElementById('dino-quiz-subject-label');
    const quizQuestionEl = document.getElementById('dino-quiz-question');
    const quizOptionsEl = document.getElementById('dino-quiz-options');
    const quizTimerLabelEl = document.getElementById('dino-quiz-timer-label');
    const quizProgressBarEl = document.getElementById('dino-quiz-progress-bar');

    // Results
    const performanceListEl = document.getElementById('dino-performance-list');
    const resultsPlayAgainBtn = document.getElementById('dino-results-play-again');
    const resultsNewSubjectBtn = document.getElementById('dino-results-new-subject');
    
    // Review
    const reviewListEl = document.getElementById('dino-review-list');
    const reviewTimeEl = document.getElementById('dino-review-time');
    const reviewSubmitBtn = document.getElementById('dino-review-submit');
    const reviewBackBtn = document.getElementById('dino-review-back');

    // Simple game state
    let currentSubject = null;
    let currentQuestionType = '';
    let currentFolderId = '';
    let questionBank = [];
    let hasFoldersButNoAttempts = false; // Track if folders exist but all are exhausted
    
    // Initialize currentSubject from the active pill
    function updateFolderList(subjectId) {
        if (!folderListEl) return;
        
        // Filter folders for the selected subject
        const subjectFolders = allFolders.filter(f => String(f.subject_id) === String(subjectId));
        const availableFolders = subjectFolders.filter((folder) => {
            if (!(folder.max_attempts > 0)) return true;
            const attemptsLeft = folder.attempts_remaining !== null && folder.attempts_remaining !== undefined
                ? folder.attempts_remaining
                : folder.max_attempts;
            return attemptsLeft > 0;
        });
        
        // Clear existing folder pills
        folderListEl.innerHTML = '';
        currentFolderId = '';
        hasFoldersButNoAttempts = false;

        if (availableFolders.length === 0) {
            // Check if there are folders but all exhausted
            if (subjectFolders.length > 0) {
                hasFoldersButNoAttempts = true;
                folderListEl.innerHTML = '<p class="text-danger small mb-0"><i class="bi bi-exclamation-triangle-fill"></i> All folders for this subject have no remaining attempts. Please contact your instructor.</p>';
            } else {
                folderListEl.innerHTML = '<p class="text-muted small mb-0">No folders configured for this subject. Quiz will use all available questions.</p>';
            }
            return;
        }
        
        // Add folder pills
        availableFolders.forEach((folder, index) => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'dino-pill folder-pill';
            btn.setAttribute('data-folder-id', folder.id);
            
            // Make the first folder active by default
            if (index === 0) {
                btn.classList.add('active');
                currentFolderId = folder.id;
            }
            
            // Build detailed title with attempts info
            let titleText = folder.description || folder.name;
            if (folder.max_attempts > 0) {
                const attemptsLeft = folder.attempts_remaining !== null && folder.attempts_remaining !== undefined ? folder.attempts_remaining : folder.max_attempts;
                titleText += `\n\nAttempts: ${folder.max_attempts - attemptsLeft} / ${folder.max_attempts} used`;
                titleText += `\nRemaining: ${attemptsLeft}`;
            }
            btn.setAttribute('title', titleText);
            
            let folderHTML = folder.name;
            
            // Add badges for timer and feedback settings
            if (!folder.timer_enabled) {
                folderHTML += ' 🔕';
            }
            if (!folder.show_answer_feedback) {
                folderHTML += ' 🔒';
            }
            
            // Add attempts remaining badge
            console.log('Folder:', folder.name, 'max_attempts:', folder.max_attempts, 'attempts_remaining:', folder.attempts_remaining);
            if (folder.max_attempts > 0) {
                const attemptsLeft = folder.attempts_remaining !== null && folder.attempts_remaining !== undefined ? folder.attempts_remaining : folder.max_attempts;
                const badgeColor = attemptsLeft === 0 ? '#dc3545' : (attemptsLeft <= 1 ? '#ffc107' : '#10b981');
                const textColor = attemptsLeft === 0 ? 'white' : (attemptsLeft <= 1 ? '#000' : 'white');
                const lockIcon = attemptsLeft === 0 ? '🔒' : '';
                const badgeText = attemptsLeft === 0 ? lockIcon : attemptsLeft;
                folderHTML += ` <span class="attempts-badge" style="background-color: ${badgeColor}; color: ${textColor}; border-radius: 12px; min-width: 28px; height: 28px; display: inline-flex; align-items: center; justify-content: center; font-size: 0.85rem; font-weight: bold; margin-left: 8px; padding: 4px 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.2);">${badgeText}</span>`;
            }
            
            btn.innerHTML = folderHTML;
            
            // Add quiz count badge if available
            if (folder.quiz_count && folder.quiz_count > 0) {
                const badge = document.createElement('span');
                badge.className = 'quiz-count-badge';
                badge.textContent = folder.quiz_count;
                badge.title = `${folder.quiz_count} quiz${folder.quiz_count !== 1 ? 'zes' : ''} available`;
                btn.appendChild(badge);
            }
            
            folderListEl.appendChild(btn);
        });
    }
    
    async function loadSubjectsBySemester(semester) {
        try {
            const response = await fetch(`${subjectsApiUrl}?academic_year=${encodeURIComponent(academicYear)}&semester=${encodeURIComponent(semester)}`);
            if (!response.ok) {
                console.error('Failed to load subjects');
                return;
            }
            
            const data = await response.json();
            // Filter subjects to only show those with quizzes available
            subjectCategories = (data.subjects || []).filter(subject => subject.quiz_count && subject.quiz_count > 0);
            allFolders = data.folders || [];
            
            // Update subject list UI
            if (subjectListEl) {
                subjectListEl.innerHTML = '';
                
                if (subjectCategories.length > 0) {
                    subjectCategories.forEach((subject, index) => {
                        const btn = document.createElement('button');
                        btn.type = 'button';
                        btn.className = 'dino-pill subject-pill';
                        if (index === 0) btn.classList.add('active');
                        btn.setAttribute('data-subject-id', subject.id);
                        btn.setAttribute('data-subject-code', subject.code);
                        btn.setAttribute('title', subject.semester);
                        
                        // Create quiz count badge
                        const badge = document.createElement('span');
                        badge.className = 'quiz-count-badge';
                        badge.textContent = subject.quiz_count;
                        badge.title = `${subject.quiz_count} quiz${subject.quiz_count !== 1 ? 'zes' : ''} available`;
                        
                        btn.innerHTML = `${subject.name} (${subject.code}) <small class="ms-1 opacity-75">${subject.semester}</small>`;
                        btn.appendChild(badge);
                        subjectListEl.appendChild(btn);
                    });
                    
                    // Auto-select first subject with quizzes
                    currentSubject = subjectCategories[0];
                    updateFolderList(currentSubject.id);
                    
                    // Enable the continue button since we have a subject selected
                    const continueBtn = document.querySelector('[data-current-step="3"].step-next-btn');
                    if (continueBtn) {
                        continueBtn.disabled = false;
                    }
                } else {
                    subjectListEl.innerHTML = '<p class="text-muted small mb-0">No quizzes available for this semester. Please check back later.</p>';
                    currentSubject = null;
                }
            }
            
            console.log('Loaded subjects for semester:', semester, subjectCategories.length);
        } catch (error) {
            console.error('Error loading subjects:', error);
        }
    }

    function initializeCurrentSubject() {
        console.log('=== Initializing Current Subject ===');
        console.log('subjectListEl exists:', !!subjectListEl);
        
        if (!subjectListEl) {
            console.error('Subject list element not found!');
            return;
        }
        
        const activePill = subjectListEl.querySelector('.subject-pill.active');
        console.log('Active pill found:', !!activePill);
        
        if (activePill) {
            const subjectId = activePill.getAttribute('data-subject-id');
            console.log('Subject ID from pill:', subjectId);
            console.log('Available subjects:', subjectCategories.map(s => ({id: s.id, name: s.name})));
            currentSubject = subjectCategories.find((s) => String(s.id) === String(subjectId)) || null;
            console.log('✓ Initialized currentSubject:', currentSubject);
        } else if (subjectCategories.length > 0) {
            currentSubject = subjectCategories[0];
            console.log('✓ No active pill, defaulting to first subject:', currentSubject);
        } else {
            console.error('❌ No subjects available!');
        }
    }

    let quizTimerId = null;
    let gameTimerId = null;
    let footerTimeSyncIntervalId = null;
    let startTime = null;
    let timeLimitSeconds = 0;  // Time limit in seconds from folder settings
    let remainingTimeSeconds = 0;  // Countdown timer
    
    // Settings from folder
    let timerEnabled = true;
    let showAnswerFeedback = false;
    let enableNextButton = false;  // Manual navigation with next button

    const playerState = {
        score: 0,
        correct: 0,
        totalQuestions: 0,
        questionIndex: 0,
        questionStartTime: null,  // Track when question started
        answers: [],  // Track all answers for review
    };

    const QUESTION_TIME_LIMIT = 15; // seconds per question
    let MAX_QUESTIONS = 10; // Total questions per quiz (dynamically adjusted)

    let questionActive = false;
    let currentQuestion = null;

    function showScreen(name) {
        Object.values(screens).forEach((el) => el && el.classList.remove('active'));
        
        // Prevent showing game or review screens without proper setup
        if ((name === 'game' || name === 'review') && !validateQuizSetup()) {
            console.error('❌ Cannot show', name, 'screen - setup not complete');
            name = 'lobby';
        }
        
        if (screens[name]) {
            screens[name].classList.add('active');
            
            // When showing lobby, reset to step 1 to force proper setup
            if (name === 'lobby') {
                // Clear any lingering quiz state
                questionActive = false;
                currentQuestion = null;
                
                // Ensure step 1 is shown when returning to lobby
                setTimeout(() => {
                    if (typeof showStep === 'function') {
                        showStep(1);
                    }
                }, 10);
            }
        }
    }
    
    // Validate that all required quiz setup steps are completed
    function validateQuizSetup() {
        console.log('🔍 Validating quiz setup...');
        
        // Check if subject is selected (required)
        if (!currentSubject) {
            console.error('❌ Validation failed: No subject selected');
            return false;
        }
        
        // Check if semester is selected
        const selectedSemester = document.querySelector('.semester-card.active');
        if (!selectedSemester) {
            console.error('❌ Validation failed: No semester selected');
            return false;
        }
        
        // Check if subject pill is active
        const selectedSubjectPill = document.querySelector('.subject-pill.active');
        if (!selectedSubjectPill) {
            console.error('❌ Validation failed: No subject pill selected');
            return false;
        }
        
        console.log('✅ Quiz setup validation passed');
        console.log('  - Subject:', currentSubject.name);
        console.log('  - Semester:', selectedSemester.getAttribute('data-semester'));
        return true;
    }

    function formatTime(seconds) {
        const m = Math.floor(seconds / 60);
        const s = Math.floor(seconds % 60);
        return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
    }

    // Function to show quiz instruction modal before starting
    function showQuizInstructionModal() {
        // Load questions first to get accurate count
        loadQuestions().then(() => {
            const modal = document.getElementById('quizInstructionModal');
            if (!modal) {
                console.error('Quiz instruction modal not found');
                startGame(); // Fallback to starting directly
                return;
            }
            
            // Get current folder to check timer settings
            let timerMinutes = '∞ (No time limit)';
            let hasTimeLimit = false;
            
            if (currentFolderId) {
                const folder = allFolders.find(f => String(f.id) === String(currentFolderId));
                if (folder && folder.timer_enabled && folder.timer_minutes > 0) {
                    timerMinutes = `${folder.timer_minutes} minute${folder.timer_minutes !== 1 ? 's' : ''}`;
                    hasTimeLimit = true;
                }
            }
            
            // Update modal content
            const quizTimeDisplay = document.getElementById('quiz-time-display');
            const quizQuestionCount = document.getElementById('quiz-question-count');
            const quizDurationText = document.getElementById('quiz-duration-text');
            
            if (quizTimeDisplay) {
                quizTimeDisplay.textContent = timerMinutes;
            }
            
            if (quizQuestionCount) {
                quizQuestionCount.textContent = `${questionBank.length} question${questionBank.length !== 1 ? 's' : ''}`;
            }
            
            if (quizDurationText) {
                if (!hasTimeLimit) {
                    quizDurationText.innerHTML = `You have <strong id="quiz-time-display">${timerMinutes}</strong> for this quiz. Take your time!`;
                } else {
                    quizDurationText.innerHTML = `You will have <strong id="quiz-time-display">${timerMinutes}</strong> to complete this quiz.`;
                }
            }
            
            // Show the modal
            const bsModal = new bootstrap.Modal(modal);
            bsModal.show();
            
            // Setup confirm button
            const confirmBtn = document.getElementById('confirmStartQuiz');
            if (confirmBtn) {
                // Remove existing event listeners by cloning
                const newConfirmBtn = confirmBtn.cloneNode(true);
                confirmBtn.parentNode.replaceChild(newConfirmBtn, confirmBtn);
                
                // Add new event listener
                newConfirmBtn.addEventListener('click', () => {
                    bsModal.hide();
                    setTimeout(() => {
                        startGame();
                    }, 300); // Small delay for modal animation
                });
            }
        });
    }

    function resetState() {
        playerState.score = 0;
        playerState.correct = 0;
        playerState.totalQuestions = 0;
        playerState.questionIndex = 0;
        playerState.answers = [];
        questionActive = false;
        currentQuestion = null;
        if (scoreEl) scoreEl.textContent = '0';
        if (questionCountEl) questionCountEl.textContent = '0/' + MAX_QUESTIONS;
        if (timeEl) timeEl.textContent = '00:00';
        if (quizPanelEl) quizPanelEl.style.display = 'block';
    }

    async function startGame() {
        // CRITICAL: Validate quiz setup before starting
        // Ensure user has completed all required setup steps
        if (!validateQuizSetup()) {
            console.error('❌ Quiz setup validation failed - redirecting to lobby');
            showScreen('lobby');
            showStep(1);
            showCustomAlert('Setup Required', 'Please complete the quiz setup steps before starting!');
            return;
        }
        
        console.log('✅ Quiz setup validated - starting game');
        console.log('  Subject:', currentSubject.name);
        console.log('  Folder:', currentFolderId || 'All folders');
        console.log('  Question Type:', currentQuestionType || 'All types');
        
        resetState();
        await loadQuestions();
        
        if (questionBank.length === 0) {
            // Show custom notification modal
            showNoQuestionsNotification();
            return;
        }
        
        // Always show all questions at once
        // Disable per-question timer behavior for all-at-once mode
        const originalTimerEnabled = timerEnabled;
        timerEnabled = false;

        // Pre-populate answers with all questions (no selection yet)
        playerState.totalQuestions = questionBank.length;
        playerState.answers = questionBank.map((q) => ({
            question: q,
            selectedOption: null,
            isCorrect: false,
            timeTaken: 0,
            timestamp: Date.now()
        }));

        // Display all questions in game screen
        showScreen('game');
        startTime = Date.now();
        
        // Start timer update
        if (gameTimerId) clearInterval(gameTimerId);
        gameTimerId = setInterval(updateTimer, 1000);
        
        // Render all questions at once
        renderAllQuestions();
    }

    function showNoQuestionsNotification() {
        // Create modal overlay
        const overlay = document.createElement('div');
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.7);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 9999;
            animation: fadeIn 0.3s ease;
        `;

        // Create modal box
        const modal = document.createElement('div');
        modal.style.cssText = `
            background: white;
            border-radius: 20px;
            padding: 0;
            max-width: 550px;
            width: 90%;
            max-height: 90vh;
            box-shadow: 0 25px 70px rgba(0, 0, 0, 0.4);
            animation: slideIn 0.3s ease;
            overflow: hidden;
            display: flex;
            flex-direction: column;
        `;

        // Create header
        const header = document.createElement('div');
        header.style.cssText = `
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 32px 24px;
            text-align: center;
            position: relative;
            flex-shrink: 0;
        `;
        
        // Create close button
        const closeButton = document.createElement('button');
        closeButton.innerHTML = '×';
        closeButton.style.cssText = `
            position: absolute;
            top: 12px;
            right: 12px;
            background: rgba(255, 255, 255, 0.2);
            color: white;
            border: none;
            border-radius: 50%;
            width: 36px;
            height: 36px;
            font-size: 28px;
            line-height: 1;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: all 0.2s ease;
            font-weight: 300;
        `;
        
        closeButton.onmouseover = () => {
            closeButton.style.background = 'rgba(255, 255, 255, 0.3)';
            closeButton.style.transform = 'scale(1.1)';
        };
        
        closeButton.onmouseout = () => {
            closeButton.style.background = 'rgba(255, 255, 255, 0.2)';
            closeButton.style.transform = 'scale(1)';
        };
        
        closeButton.onclick = () => {
            overlay.style.animation = 'fadeOut 0.3s ease';
            setTimeout(() => overlay.remove(), 300);
        };
        
        header.appendChild(closeButton);
        
        const icon = document.createElement('div');
        icon.innerHTML = '📚';
        icon.style.cssText = `
            font-size: 64px;
            margin-bottom: 16px;
            animation: bounce 1s ease infinite;
        `;
        
        const title = document.createElement('h3');
        title.textContent = 'No Questions Available';
        title.style.cssText = `
            color: white;
            margin: 0;
            font-size: 28px;
            font-weight: 700;
        `;
        
        header.appendChild(icon);
        header.appendChild(title);

        // Create body
        const body = document.createElement('div');
        body.style.cssText = `
            padding: 32px 24px;
            color: #333;
            overflow-y: auto;
            flex: 1;
            min-height: 0;
        `;

        const message = document.createElement('p');
        message.style.cssText = `
            font-size: 17px;
            line-height: 1.6;
            margin: 0 0 24px 0;
            color: #555;
            text-align: center;
        `;
        message.innerHTML = `No questions were found for <strong>${currentSubject ? currentSubject.name : 'this subject'}</strong>${currentQuestionType ? ` with type <strong>${currentQuestionType}</strong>` : ''}${currentFolderId ? ' in the selected folder' : ''}.<br><br>This could mean the quiz hasn't been set up yet.`;
        body.appendChild(message);

        // Create suggestions list
        const suggestionsBox = document.createElement('div');
        suggestionsBox.style.cssText = `
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            padding: 24px;
            border-radius: 12px;
            margin-bottom: 20px;
        `;
        
        const suggestionsTitle = document.createElement('h5');
        suggestionsTitle.textContent = '💡 What you can do:';
        suggestionsTitle.style.cssText = `
            margin: 0 0 16px 0;
            color: #333;
            font-size: 18px;
            font-weight: 600;
        `;
        suggestionsBox.appendChild(suggestionsTitle);

        const suggestionsList = document.createElement('ul');
        suggestionsList.style.cssText = `
            margin: 0;
            padding-left: 20px;
            color: #444;
            font-size: 15px;
            line-height: 2;
        `;
        
        const suggestions = [
            'Try selecting a different subject or semester',
            'Choose "All Types" if you selected a specific question type',
            'Select a different folder or leave it unselected',
            'Contact your teacher to add questions for this quiz'
        ];
        
        suggestions.forEach(text => {
            const li = document.createElement('li');
            li.textContent = text;
            li.style.marginBottom = '8px';
            suggestionsList.appendChild(li);
        });
        
        suggestionsBox.appendChild(suggestionsList);
        body.appendChild(suggestionsBox);

        // Create footer with buttons
        const footer = document.createElement('div');
        footer.style.cssText = `
            padding: 0 24px 32px 24px;
            display: flex;
            gap: 12px;
            flex-shrink: 0;
        `;

        const backButton = document.createElement('button');
        backButton.innerHTML = '<i class="bi bi-arrow-left"></i> Go Back';
        backButton.style.cssText = `
            flex: 1;
            padding: 14px 20px;
            background: #6c757d;
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
        `;

        backButton.onmouseover = () => {
            backButton.style.background = '#5a6268';
            backButton.style.transform = 'translateY(-2px)';
            backButton.style.boxShadow = '0 8px 20px rgba(108, 117, 125, 0.3)';
        };
        
        backButton.onmouseout = () => {
            backButton.style.background = '#6c757d';
            backButton.style.transform = 'translateY(0)';
            backButton.style.boxShadow = 'none';
        };

        backButton.onclick = () => {
            overlay.style.animation = 'fadeOut 0.3s ease';
            setTimeout(() => overlay.remove(), 300);
        };

        const okButton = document.createElement('button');
        okButton.innerHTML = '<i class="bi bi-check-circle-fill"></i> Got It';
        okButton.style.cssText = `
            flex: 1;
            padding: 14px 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
        `;

        okButton.onmouseover = () => {
            okButton.style.transform = 'translateY(-2px)';
            okButton.style.boxShadow = '0 8px 20px rgba(102, 126, 234, 0.4)';
        };
        
        okButton.onmouseout = () => {
            okButton.style.transform = 'translateY(0)';
            okButton.style.boxShadow = 'none';
        };

        okButton.onclick = () => {
            overlay.style.animation = 'fadeOut 0.3s ease';
            setTimeout(() => overlay.remove(), 300);
        };

        footer.appendChild(backButton);
        footer.appendChild(okButton);

        // Assemble modal
        modal.appendChild(header);
        modal.appendChild(body);
        modal.appendChild(footer);
        overlay.appendChild(modal);

        // Add CSS animations
        const style = document.createElement('style');
        style.textContent = `
            @keyframes bounce {
                0%, 100% { transform: translateY(0); }
                50% { transform: translateY(-10px); }
            }
        `;
        
        if (!document.querySelector('#no-questions-animation-style')) {
            style.id = 'no-questions-animation-style';
            document.head.appendChild(style);
        }

        // Add to page
        document.body.appendChild(overlay);
        
        // Close on overlay click
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) {
                overlay.style.animation = 'fadeOut 0.3s ease';
                setTimeout(() => overlay.remove(), 300);
            }
        });
    }

    function updateTimer() {
        if (timeLimitSeconds > 0) {
            // Countdown mode - timer has a limit
            const elapsed = (Date.now() - startTime) / 1000;
            remainingTimeSeconds = Math.max(0, timeLimitSeconds - elapsed);
            
            if (timeEl) {
                timeEl.textContent = formatTime(remainingTimeSeconds);
                
                // Change color when time is running out
                if (remainingTimeSeconds <= 60) {
                    timeEl.style.color = '#dc2626';  // Red for last minute
                } else if (remainingTimeSeconds <= 300) {
                    timeEl.style.color = '#f59e0b';  // Orange for last 5 minutes
                } else {
                    timeEl.style.color = '#10b981';  // Green
                }
            }
            
            // Auto-submit when time runs out
            if (remainingTimeSeconds <= 0) {
                if (gameTimerId) clearInterval(gameTimerId);
                showCustomAlert(
                    'Time\'s Up!',
                    'The quiz time limit has been reached. Your answers will be submitted automatically.',
                    {}
                );
                // Auto-submit after a brief delay
                setTimeout(() => {
                    const submitBtn = document.getElementById('submit-all-answers-btn');
                    if (submitBtn) {
                        submitBtn.click();
                    }
                }, 2000);
            }
        } else {
            // Count-up mode - no time limit
            const elapsed = (Date.now() - startTime) / 1000;
            if (timeEl) {
                timeEl.textContent = formatTime(elapsed);
                timeEl.style.color = '#10b981';  // Green
            }
        }
    }

    async function endGame() {
        if (gameTimerId) clearInterval(gameTimerId);
        if (quizTimerId) clearInterval(quizTimerId);
        
        // If timer is disabled, go to review screen; otherwise save and show results
        if (!timerEnabled) {
            showReviewScreen();
        } else {
            // Timer enabled mode - batch save all answers now
            const savingIndicator = showPersistentIndicator('💾 Saving your answers...', 'info');
            
            // Calculate final total score from all answers
            let finalScore = 0;
            let correctCount = 0;
            for (const answer of playerState.answers) {
                if (answer.isCorrect) {
                    correctCount++;
                    finalScore += 1;  // 1 point per correct answer
                }
            }
            
            // Update playerState with final calculated values
            playerState.score = finalScore;
            playerState.correct = correctCount;
            if (scoreEl) scoreEl.textContent = finalScore.toString();
            
            // Prepare all answers for batch save with final score
            const answersToSave = playerState.answers.map(answer => ({
                question_id: answer.question.id,
                is_correct: answer.isCorrect,
                game_score: finalScore,  // Use final total score for all answers
                time_taken: answer.timeTaken,
                timestamp: answer.timestamp || Date.now()
            }));
            
            // Batch save all answers
            if (answersToSave.length > 0) {
                console.log(`✨ Batch saving ${answersToSave.length} answers at quiz completion...`);
                const result = await batchSaveAnswers(answersToSave);
                
                if (result.success) {
                    updatePersistentIndicator(savingIndicator, '✅ All answers saved!', 'success');
                } else {
                    updatePersistentIndicator(savingIndicator, '⚠️ Some answers may not be saved', 'warning');
                }
                
                setTimeout(() => closePersistentIndicator(savingIndicator), 2000);
            }
            
            // Clear backup since we successfully saved
            clearAnswersBackup();
            
            await buildResults();
            showScreen('results');
        }
    }

    async function loadQuestions() {
        if (!currentSubject) {
            questionBank = [];
            console.log('No subject selected, question bank is empty');
            return;
        }
        
        const params = new URLSearchParams({
            subject_id: currentSubject.id,
        });
        
        if (currentQuestionType) {
            params.append('question_type', currentQuestionType);
        }
        
        if (currentFolderId) {
            params.append('folder_id', currentFolderId);
        }
        
        console.log('Loading questions for:', currentSubject.name, 'with params:', params.toString());
        
        try {
            const response = await fetch(`${questionsApiUrl}?${params}`);
            if (response.ok) {
                const data = await response.json();
                questionBank = data.questions || [];
                
                // Capture folder settings from API response
                timerEnabled = data.timer_enabled !== undefined ? data.timer_enabled : true;
                showAnswerFeedback = data.show_answer_feedback !== undefined ? data.show_answer_feedback : false;
                enableNextButton = data.enable_next_button !== undefined ? data.enable_next_button : false;
                
                // Get time limit in minutes and convert to seconds
                const timeLimitMinutes = data.time_limit_minutes !== undefined ? data.time_limit_minutes : 0;
                timeLimitSeconds = timeLimitMinutes * 60;  // Convert to seconds
                remainingTimeSeconds = timeLimitSeconds;
                
                console.log('Timer enabled:', timerEnabled);
                console.log('Time limit (minutes):', timeLimitMinutes);
                console.log('Time limit (seconds):', timeLimitSeconds);
                console.log('Show answer feedback:', showAnswerFeedback);
                console.log('Enable next button:', enableNextButton);
                
                // Dynamically adjust MAX_QUESTIONS based on available questions
                if (data.max_questions) {
                    MAX_QUESTIONS = data.max_questions;
                }
                
                console.log(`Loaded ${questionBank.length} unique questions for ${currentSubject.name}`);
                console.log(`MAX_QUESTIONS set to: ${MAX_QUESTIONS}`);
                console.log('Question bank:', questionBank);
            } else {
                const errorData = await response.json().catch(() => ({}));
                
                // Check if max attempts reached
                if (errorData.max_attempts_reached) {
                    // Prepare details object with attempt information
                    const details = {
                        'Attempts Used': `${errorData.attempts_used} out of ${errorData.max_attempts}`
                    };
                    
                    // Add score information if available
                    if (errorData.highest_score > 0) {
                        details['Your Highest Score'] = errorData.highest_score;
                        details['Best Accuracy'] = `${errorData.best_accuracy}%`;
                    }
                    
                    // Show custom modal instead of alert
                    showCustomAlert(
                        'Maximum Attempts Reached',
                        errorData.error + '\n\nPlease try a different quiz or contact your instructor.',
                        details
                    );
                    
                    // Reset to lobby
                    questionBank = [];
                    MAX_QUESTIONS = 10;
                    timerEnabled = true;
                    showAnswerFeedback = false;
                    return; // Don't start the game
                }
                
                questionBank = [];
                MAX_QUESTIONS = 10; // Reset to default
                timerEnabled = true;
                showAnswerFeedback = false;
                console.error('Failed to load questions, status:', response.status, 'Error:', errorData);
            }
        } catch (error) {
            console.error('Failed to load questions:', error);
            questionBank = [];
            MAX_QUESTIONS = 10; // Reset to default
            timerEnabled = true;
            showAnswerFeedback = false;
        }
    }

    function randomQuestion() {
        if (questionBank.length === 0) return null;
        // Ensure each question is only used once
        if (playerState.questionIndex >= questionBank.length) {
            return null; // No more unique questions available
        }
        // Get the next question in sequence (already randomized by backend)
        const question = questionBank[playerState.questionIndex];
        return question;
    }

    function escapeHtml(value) {
        return String(value ?? '')
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    function escapeAttr(value) {
        return escapeHtml(value);
    }

    function renderAllQuestions() {
        const container = document.getElementById('all-questions-container');
        const submitBtn = document.getElementById('submit-all-answers-btn');
        
        if (!container) {
            console.error('all-questions-container not found');
            return;
        }
        
        console.log('Rendering all questions:', questionBank.length);
        
        container.innerHTML = '';
        
        // Update question count in header
        if (questionCountEl) {
            questionCountEl.textContent = `0/${questionBank.length}`;
        }
        
        // Sync footer time with header time
        const timeFooterEl = document.getElementById('dino-time-footer');
        if (timeFooterEl && timeEl) {
            if (footerTimeSyncIntervalId) {
                clearInterval(footerTimeSyncIntervalId);
            }
            footerTimeSyncIntervalId = setInterval(() => {
                timeFooterEl.textContent = timeEl.textContent;
            }, 1000);
        }
        
        // Group questions by type
        const questionsByType = {};
        const questionTypeLabels = {
            'multiple_choice': 'MULTIPLE CHOICE: Choose the correct answer that best describes the following statements.',
            'true_false': 'TRUE OR FALSE: Determine whether the following statements are true or false.',
            'identification': 'IDENTIFICATION: Provide the correct term or answer for the following.',
            'fill_blank': 'FILL IN THE BLANKS: Complete the following statements with the correct words.'
        };
        
        questionBank.forEach((question, index) => {
            const qType = question.question_type || 'multiple_choice';
            if (!questionsByType[qType]) {
                questionsByType[qType] = [];
            }
            questionsByType[qType].push({ question, originalIndex: index });
        });
        
        // Render questions grouped by type
        let globalQuestionNumber = 0;
        Object.keys(questionsByType).forEach(qType => {
            const questions = questionsByType[qType];
            
            // Create question type section
            const typeSection = document.createElement('div');
            typeSection.className = 'question-type-section';
            
            // Add purple header for this question type
            const typeHeader = document.createElement('div');
            typeHeader.className = 'question-type-header';
            typeHeader.innerHTML = `
                <h5>${questionTypeLabels[qType] || 'QUESTIONS'}</h5>
            `;
            typeSection.appendChild(typeHeader);
            
            // Render each question in this type
            questions.forEach(({ question, originalIndex }) => {
                globalQuestionNumber++;
                
                const questionCard = document.createElement('div');
                questionCard.className = 'quiz-question-card';
                
                const questionText = question.question || 'Question text not available';
                const options = question.options || [];
                const imageUrl = question.image || null;
                const points = question.points || 1;
                const savedAnswer = playerState.answers[originalIndex]?.selectedOption?.key;

                questionCard.innerHTML = `
                    <div class="quiz-question-text">
                        <span class="quiz-question-number">${globalQuestionNumber}</span>
                        <span style="flex: 1;">${escapeHtml(questionText)}</span>
                        <span class="quiz-question-points">${points} point${points !== 1 ? 's' : ''}</span>
                    </div>
                    ${imageUrl ? `
                        <div class="question-image mb-3" style="text-align: center; position: relative;">
                            <img src="${imageUrl}" 
                                 alt="Question image" 
                                 class="question-img-clickable" 
                                 data-image-url="${imageUrl}"
                                 style="max-width: 100%; max-height: 400px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); cursor: zoom-in; transition: transform 0.2s; display: block; margin: 0 auto;">
                            <div style="position: absolute; top: 10px; right: 10px; background: rgba(0,0,0,0.6); color: white; padding: 4px 8px; border-radius: 4px; font-size: 12px; pointer-events: none;">
                                <i class="bi bi-zoom-in"></i> Click to enlarge
                            </div>
                        </div>
                    ` : ''}
                    <div class="question-options" data-question-index="${originalIndex}">
                        ${options.length > 0 ? options.map((opt, optIndex) => `
                            <div class="quiz-option">
                                <input type="radio" 
                                       id="q${originalIndex}_opt${optIndex}" 
                                       name="question_${originalIndex}" 
                                       data-question-index="${originalIndex}"
                                       data-option-key="${escapeAttr(opt.key)}"
                                       value="${escapeAttr(opt.key)}"
                                       ${savedAnswer && String(savedAnswer) === String(opt.key) ? 'checked' : ''}>
                                <label class="quiz-option-label" for="q${originalIndex}_opt${optIndex}">
                                    <span class="quiz-option-marker"></span>
                                    <span class="quiz-option-prefix">${escapeHtml(opt.key)}</span>
                                    <span style="flex: 1;">${escapeHtml(opt.text || '')}</span>
                                </label>
                            </div>
                        `).join('') : '<div class="text-muted small">No options available for this question.</div>'}
                    </div>
                `;
                
                typeSection.appendChild(questionCard);
            });
            
            container.appendChild(typeSection);
        });
        
        console.log('Questions rendered, adding event listeners');
        
        // Add click handlers for all radio inputs
        container.querySelectorAll('input[type="radio"]').forEach(radio => {
            radio.addEventListener('change', function() {
                const questionIndex = parseInt(this.dataset.questionIndex || '', 10);
                const optionKey = String(this.dataset.optionKey || '');
                if (!Number.isInteger(questionIndex) || questionIndex < 0 || !optionKey) {
                    return;
                }
                
                console.log('Option selected:', questionIndex, optionKey);
                
                // Store the answer
                const question = questionBank[questionIndex];
                if (!question || !Array.isArray(question.options)) {
                    return;
                }
                const selectedOption = question.options.find(opt => String(opt.key) === optionKey);
                if (!selectedOption) {
                    return;
                }
                
                if (!playerState.answers[questionIndex]) {
                    playerState.answers[questionIndex] = {};
                }
                
                playerState.answers[questionIndex] = {
                    question: question,
                    selectedOption: selectedOption,
                    isCorrect: selectedOption ? selectedOption.correct : false,
                    timeTaken: 0,
                    timestamp: Date.now()
                };
                
                console.log('Answer stored:', playerState.answers[questionIndex]);
                
                // Update progress count
                const answeredCount = playerState.answers.filter(a => a && a.selectedOption).length;
                if (questionCountEl) {
                    questionCountEl.textContent = `${answeredCount}/${questionBank.length}`;
                }
            });
        });
        
                    this.style.background = '#f9fafb';
                    this.style.transform = 'translateX(0)';
                }
            });
        });
        
        // Add click handlers for images to open in modal
        container.querySelectorAll('.question-img-clickable').forEach(img => {
            img.addEventListener('click', function() {
                const imageUrl = this.dataset.imageUrl;
                if (imageUrl) {
                    openImageModal(imageUrl);
                }
            });
            
            // Add hover effect
            img.addEventListener('mouseenter', function() {
                this.style.transform = 'scale(1.02)';
            });
            
            img.addEventListener('mouseleave', function() {
                this.style.transform = 'scale(1)';
            });
        });
        
        // Submit button handler
        if (submitBtn) {
            submitBtn.onclick = async function() {
                const answeredCount = playerState.answers.filter(a => a && a.selectedOption).length;
                
                console.log('Submit clicked, answered:', answeredCount, 'total:', questionBank.length);
                
                if (answeredCount < questionBank.length) {
                    const unanswered = questionBank.length - answeredCount;
                    if (!confirm(`You have ${unanswered} unanswered question(s). Submit anyway?`)) {
                        return;
                    }
                }
                
                // Stop timer
                if (gameTimerId) clearInterval(gameTimerId);
                if (quizTimerId) clearInterval(quizTimerId);
                
                // Calculate scores
                playerState.correct = playerState.answers.filter(a => a && a.isCorrect).length;
                playerState.score = playerState.correct;
                playerState.totalQuestions = questionBank.length;
                
                console.log('Correct answers:', playerState.correct);
                console.log('Score:', playerState.score);
                
                // Show saving indicator
                const savingIndicator = showPersistentIndicator('💾 Submitting your answers...', 'info');
                
                // Store final score for use in all answers
                const finalScore = playerState.score;
                
                // Prepare all answers for batch save with final score
                const answersToSave = playerState.answers
                    .filter(answer => answer && answer.question && typeof answer.question.id !== 'undefined')
                    .map(answer => ({
                    question_id: answer.question.id,
                    is_correct: answer.isCorrect,
                    game_score: finalScore,
                    time_taken: answer.timeTaken || 0,
                    timestamp: answer.timestamp || Date.now()
                }));
                
                // Batch save all answers
                if (answersToSave.length > 0) {
                    console.log(`✨ Batch saving ${answersToSave.length} answers...`);
                    const result = await batchSaveAnswers(answersToSave);
                    
                    if (result.success) {
                        updatePersistentIndicator(savingIndicator, '✅ All answers saved!', 'success');
                    } else {
                        updatePersistentIndicator(savingIndicator, '⚠️ Some answers may not be saved', 'warning');
                    }
                    
                    setTimeout(() => closePersistentIndicator(savingIndicator), 2000);
                }
                
                // Clear backup since we successfully saved
                clearAnswersBackup();
                
                // Show results screen
                await buildResults();
                showScreen('results');
            };
        }
        
        console.log('All event listeners added');
    }

    function beginQuestion() {
        // Check if we've reached max questions
        if (playerState.totalQuestions >= MAX_QUESTIONS) {
            endGame();
            return;
        }

        questionActive = true;
        currentQuestion = randomQuestion();
        if (!currentQuestion) {
            questionActive = false;
            endGame();
            return;
        }
        // Increment counters AFTER successfully getting a question
        playerState.totalQuestions += 1;
        playerState.questionIndex += 1;
        playerState.questionStartTime = Date.now();  // Track when question started
        
        // Always use totalQuestions for display to ensure consistency
        if (questionCountEl) questionCountEl.textContent = playerState.totalQuestions + '/' + MAX_QUESTIONS;
        
        // Reset selected option for new question
        currentSelectedOption = null;
        
        // Hide next button when starting new question
        hideNextButton();

        // Show quiz panel
        if (quizPanelEl) quizPanelEl.style.display = 'block';

        quizSubjectLabelEl.textContent = currentQuestion.subjectLabel + ' Quiz';
        quizQuestionEl.textContent = currentQuestion.question;
        quizOptionsEl.innerHTML = '';

        currentQuestion.options.forEach((opt) => {
            const btn = document.createElement('button');
            btn.className = 'dino-option-btn';
            btn.dataset.key = opt.key;
            btn.setAttribute('data-key', opt.key);
            const textSpan = document.createElement('span');
            textSpan.className = 'option-text';
            textSpan.textContent = opt.text;
            btn.appendChild(textSpan);
            btn.addEventListener('click', () => answerQuestion(opt));
            btn.addEventListener('mousedown', () => {
                btn.style.transform = 'scale(0.98)';
            });
            btn.addEventListener('mouseup', () => {
                btn.style.transform = '';
            });
            btn.addEventListener('mouseleave', () => {
                btn.style.transform = '';
            });
            quizOptionsEl.appendChild(btn);
        });

        // Handle timer based on timerEnabled setting
        if (timerEnabled) {
            let remaining = QUESTION_TIME_LIMIT;
            quizTimerLabelEl.textContent = `${remaining}s`;
            quizProgressBarEl.style.width = '100%';
            quizTimerLabelEl.parentElement.style.display = '';

            if (quizTimerId) clearInterval(quizTimerId);
            quizTimerId = setInterval(() => {
                remaining -= 0.1;
                if (remaining <= 0) {
                    clearInterval(quizTimerId);
                    quizTimerId = null;
                    if (questionActive) {
                        handleQuestionTimeout();
                    }
                    return;
                }
                quizTimerLabelEl.textContent = `${Math.ceil(remaining)}s`;
                const ratio = remaining / QUESTION_TIME_LIMIT;
                quizProgressBarEl.style.width = `${Math.max(0, Math.min(1, ratio)) * 100}%`;
            }, 100);
        } else {
            // Hide timer when disabled
            if (quizTimerLabelEl && quizTimerLabelEl.parentElement) {
                quizTimerLabelEl.parentElement.style.display = 'none';
            }
            quizProgressBarEl.style.width = '0%';
        }
    }

    function handleQuestionTimeout() {
        questionActive = false;
        // Move to next question after a short delay
        setTimeout(() => {
            beginQuestion();
        }, 1000);
    }
    
    function showNextButton() {
        // Create or show next button in the quiz panel
        let nextBtn = document.getElementById('quiz-next-btn');
        if (!nextBtn) {
            nextBtn = document.createElement('button');
            nextBtn.id = 'quiz-next-btn';
            nextBtn.className = 'quiz-next-button';
            nextBtn.textContent = 'Next Question →';
            nextBtn.onclick = handleNextButtonClick;
            
            // Insert after options container
            if (quizOptionsEl && quizOptionsEl.parentElement) {
                quizOptionsEl.parentElement.appendChild(nextBtn);
            }
        }
        nextBtn.style.display = 'block';
    }
    
    function hideNextButton() {
        const nextBtn = document.getElementById('quiz-next-btn');
        if (nextBtn) {
            nextBtn.style.display = 'none';
        }
    }
    
    function handleNextButtonClick() {
        if (!currentSelectedOption) return;  // Require an answer before proceeding
        
        hideNextButton();
        questionActive = false;
        
        const isCorrect = !!(currentSelectedOption && currentSelectedOption.correct);
        const timeTaken = playerState.questionStartTime ? (Date.now() - playerState.questionStartTime) / 1000 : 0;
        
        // Store the final answer
        playerState.answers.push({
            question: currentQuestion,
            selectedOption: currentSelectedOption,
            isCorrect: isCorrect,
            timeTaken: timeTaken
        });
        
        // Update score
        if (isCorrect) {
            playerState.correct += 1;
            playerState.score += 1;  // 1 point per correct answer
        }
        if (scoreEl) scoreEl.textContent = playerState.score.toString();
        
        // Save answer to backend if timer is enabled OR on mobile devices
        if (timerEnabled || isMobileDevice()) {
            // Show save indicator on mobile
            if (isMobileDevice() && !timerEnabled) {
                showSaveIndicator('💾 Saving answer...', 'info');
            }
            saveAnswerToBackend(currentQuestion.id, isCorrect, playerState.score, timeTaken);
        }
        
        // Auto-save quiz session after each answer
        saveQuizSession();
        
        // Reset for next question
        currentSelectedOption = null;
        const optionButtons = quizOptionsEl.querySelectorAll('.dino-option-btn');
        optionButtons.forEach((btn) => {
            btn.classList.remove('selected');
            btn.style.background = '';
            btn.style.borderColor = '';
            btn.style.borderWidth = '';
            btn.style.transform = '';
            btn.style.fontWeight = '';
            btn.style.color = '';
            btn.style.pointerEvents = '';
        });
        
        // Show next question
        beginQuestion();
    }

    function answerQuestion(option) {
        if (!questionActive || !currentQuestion) return;
        
        // If Next button is enabled, allow changing answers
        if (enableNextButton && !timerEnabled) {
            // Update the selected option
            currentSelectedOption = option;
            
            // Update visual feedback - remove selection from all buttons first
            const optionButtons = quizOptionsEl.querySelectorAll('.dino-option-btn');
            optionButtons.forEach((btn) => {
                btn.classList.remove('selected');
                btn.style.background = '';
                btn.style.borderColor = '';
                btn.style.borderWidth = '';
                btn.style.transform = '';
                btn.style.fontWeight = '';
            });
            
            // Highlight the newly selected option
            optionButtons.forEach((btn) => {
                const btnKey = btn.getAttribute('data-key');
                if (btnKey === option.key) {
                    btn.classList.add('selected');
                    btn.style.background = 'linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%)';
                    btn.style.borderColor = '#3b82f6';
                    btn.style.borderWidth = '2px';
                    btn.style.transform = 'scale(1.02)';
                    btn.style.fontWeight = '600';
                }
            });
            
            // Show Next button if not already visible
            showNextButton();
            return;
        }
        
        // Original logic for timer-enabled or feedback mode
        questionActive = false;
        
        // Clear timer
        if (quizTimerId) {
            clearInterval(quizTimerId);
            quizTimerId = null;
        }
        
        const correctOpt = currentQuestion.options.find((o) => o.correct);
        const isCorrect = !!(option && option.correct);

        // Calculate time taken for this question
        const timeTaken = playerState.questionStartTime ? (Date.now() - playerState.questionStartTime) / 1000 : 0;
        
        // Store answer locally ONLY - NO network calls during quiz for smooth experience
        // All answers will be saved in batch at the end to prevent delays and network errors
        playerState.answers.push({
            question: currentQuestion,
            selectedOption: option,
            isCorrect: isCorrect,
            timeTaken: timeTaken,
            timestamp: Date.now()
        });
        
        // Save to sessionStorage as backup to prevent data loss
        saveAnswersToSessionStorage();

        // Visual feedback: Always highlight the selected option
        const optionButtons = quizOptionsEl.querySelectorAll('.dino-option-btn');
        
        if (showAnswerFeedback) {
            // Show correct/incorrect feedback
            optionButtons.forEach((btn) => {
                const btnKey = btn.getAttribute('data-key');
                const opt = currentQuestion.options.find((o) => o.key === btnKey);
                
                // Add "selected" class to the option student clicked
                if (btnKey === option.key) {
                    btn.classList.add('selected');
                }
                
                if (opt && opt.correct) {
                    btn.style.background = 'linear-gradient(135deg, #dcfce7 0%, #bbf7d0 100%)';
                    btn.style.borderColor = '#22c55e';
                    btn.style.color = '#166534';
                } else if (btnKey === option.key && !isCorrect) {
                    btn.style.background = 'linear-gradient(135deg, #fee2e2 0%, #fecaca 100%)';
                    btn.style.borderColor = '#ef4444';
                    btn.style.color = '#991b1b';
                }
                btn.style.pointerEvents = 'none';
            });
        } else {
            // No feedback mode - just highlight the selected option
            optionButtons.forEach((btn) => {
                const btnKey = btn.getAttribute('data-key');
                if (btnKey === option.key) {
                    // Add "selected" class for letter badge styling
                    btn.classList.add('selected');
                    
                    // Highlight the selected option with blue
                    btn.style.background = 'linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%)';
                    btn.style.borderColor = '#3b82f6';
                    btn.style.borderWidth = '2px';
                    btn.style.transform = 'scale(1.02)';
                    btn.style.fontWeight = '600';
                }
                btn.style.pointerEvents = 'none';
            });
        }

        // Wait a moment (or skip if no feedback), then continue
        const delayTime = showAnswerFeedback ? 1200 : 300;
        
        // Auto-save quiz session after each answer
        saveQuizSession();
        
        // Auto-advance after delay when timer is enabled
        if (timerEnabled || showAnswerFeedback) {
            // Auto-advance after delay
            setTimeout(() => {
                if (isCorrect) {
                    playerState.correct += 1;
                    playerState.score += 1;  // 1 point per correct answer
                }

                if (scoreEl) scoreEl.textContent = playerState.score.toString();
                
                // Reset button styles
                optionButtons.forEach((btn) => {
                    btn.style.background = '';
                    btn.style.borderColor = '';
                    btn.style.color = '';
                    btn.style.pointerEvents = '';
                });
                
                // Show next question
                beginQuestion();
            }, delayTime);
        }
    }

    function showReviewScreen() {
        // Validate setup before showing review screen
        if (!currentSubject && playerState.answers.length === 0) {
            console.error('❌ Cannot show review screen without setup');
            showScreen('lobby');
            showStep(1);
            return;
        }
        if (!reviewListEl) return;
        
        reviewListEl.innerHTML = '';
        
        // Start timer if in "all questions" mode and timer hasn't started yet
        if (cfg.showAllQuestions && !startTime) {
            startTime = Date.now();
            if (gameTimerId) clearInterval(gameTimerId);
            gameTimerId = setInterval(updateTimer, 1000);
        }
        
        // Show time taken
        if (reviewTimeEl && timeEl) {
            reviewTimeEl.textContent = timeEl.textContent || '00:00';
        }
        
        // Update UI text for "all questions at once" mode
        if (cfg.showAllQuestions) {
            const titleText = document.getElementById('review-title-text');
            const subtitleText = document.getElementById('review-subtitle-text');
            const instructions = document.getElementById('review-instructions');
            
            if (titleText) titleText.innerHTML = 'Answer All Questions';
            if (subtitleText) subtitleText.textContent = 'Select your answer for each question';
            if (instructions) {
                instructions.innerHTML = '<i class="bi bi-info-circle"></i> <strong>Quiz Mode:</strong> Select one answer for each question below. Click any option to select it. Submit when you\'re ready.';
            }
        }
        
        // Build review list
        playerState.answers.forEach((answer, index) => {
            const reviewItem = document.createElement('div');
            reviewItem.className = 'dino-review-item';
            reviewItem.style.cssText = 'border: 2px solid #e5e7eb; border-radius: 12px; padding: 20px; margin-bottom: 16px; background: white;';
            
            // Question header
            const questionHeader = document.createElement('div');
            questionHeader.style.cssText = 'display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;';
            questionHeader.innerHTML = `
                <span style="font-weight: 600; color: #6366f1;">Question ${index + 1}</span>
                <span style="font-size: 0.875rem; color: #6b7280;">${answer.question.subjectLabel}</span>
            `;
            reviewItem.appendChild(questionHeader);
            
            // Question text
            const questionText = document.createElement('div');
            questionText.style.cssText = 'font-size: 1.125rem; font-weight: 500; margin-bottom: 16px; color: #1f2937;';
            questionText.textContent = answer.question.question;
            reviewItem.appendChild(questionText);

            // Question image (if available)
            if (answer.question.image) {
                const questionImage = document.createElement('div');
                questionImage.style.cssText = 'margin-bottom: 16px; text-align: center;';
                questionImage.innerHTML = `<img src="${answer.question.image}" alt="Question image" style="max-width: 100%; max-height: 400px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">`;
                reviewItem.appendChild(questionImage);
            }

            // Options
            const optionsContainer = document.createElement('div');
            optionsContainer.style.cssText = 'display: flex; flex-direction: column; gap: 8px;';
            
            answer.question.options.forEach((opt) => {
                const optBtn = document.createElement('button');
                optBtn.className = 'dino-review-option';
                optBtn.style.cssText = 'padding: 12px 16px; border: 2px solid #e5e7eb; border-radius: 8px; background: white; cursor: pointer; text-align: left; transition: all 0.2s; font-size: 1rem;';
                
                // Highlight selected answer
                if (opt.key === answer.selectedOption?.key) {
                    optBtn.style.borderColor = '#6366f1';
                    optBtn.style.background = '#eef2ff';
                    optBtn.style.fontWeight = '600';
                }
                
                optBtn.innerHTML = `<strong>${opt.key}:</strong> ${opt.text}`;
                
                // Allow changing answer
                optBtn.addEventListener('click', () => {
                    // Update the answer
                    playerState.answers[index].selectedOption = opt;
                    playerState.answers[index].isCorrect = opt.correct;
                    
                    // Re-render review screen
                    showReviewScreen();
                });
                
                optBtn.addEventListener('mouseenter', () => {
                    if (opt.key !== answer.selectedOption?.key) {
                        optBtn.style.borderColor = '#c7d2fe';
                        optBtn.style.background = '#f5f7ff';
                    }
                });
                
                optBtn.addEventListener('mouseleave', () => {
                    if (opt.key !== answer.selectedOption?.key) {
                        optBtn.style.borderColor = '#e5e7eb';
                        optBtn.style.background = 'white';
                    }
                });
                
                optionsContainer.appendChild(optBtn);
            });
            
            reviewItem.appendChild(optionsContainer);
            reviewListEl.appendChild(reviewItem);
        });
        
        showScreen('review');
        
        // Save review session to backend to prevent data loss on refresh
        saveReviewSession();
    }
    
    async function submitReviewAnswers() {
        // Show saving indicator
        const savingIndicator = showPersistentIndicator('💾 Submitting your answers...', 'info');
        
        // Calculate final score and correct answers
        playerState.score = 0;
        playerState.correct = 0;
        
        // First pass: calculate total score
        for (const answer of playerState.answers) {
            if (answer.isCorrect) {
                playerState.correct += 1;
                playerState.score += 1;  // 1 point per correct answer
            }
        }
        
        // Store final score for use in all answers
        const finalScore = playerState.score;
        
        // Second pass: prepare all answers for batch save with final score
        const answersToSave = playerState.answers.map(answer => ({
            question_id: answer.question.id,
            is_correct: answer.isCorrect,
            game_score: finalScore,  // Use final total score for all answers
            time_taken: answer.timeTaken,
            timestamp: answer.timestamp || Date.now()
        }));
        
        // Use batch save for better performance and reliability
        if (answersToSave.length > 0) {
            console.log(`✨ Batch saving ${answersToSave.length} answers...`);
            updatePersistentIndicator(savingIndicator, `💾 Saving ${answersToSave.length} answers...`, 'info');
            
            const result = await batchSaveAnswers(answersToSave);
            
            if (!result.success) {
                console.error('Batch save failed, trying individual saves...');
                updatePersistentIndicator(savingIndicator, '🔄 Retrying...', 'warning');
                
                // Fall back to individual saves with progress
                let saved = 0;
                for (const answerData of answersToSave) {
                    const success = await saveAnswerToBackend(
                        answerData.question_id,
                        answerData.is_correct,
                        answerData.game_score,
                        answerData.time_taken
                    );
                    if (success) {
                        saved++;
                        updatePersistentIndicator(savingIndicator, `💾 Saved ${saved}/${answersToSave.length}...`, 'info');
                    }
                }
                
                if (saved === answersToSave.length) {
                    updatePersistentIndicator(savingIndicator, '✅ All answers saved!', 'success');
                } else {
                    updatePersistentIndicator(savingIndicator, `⚠️ Saved ${saved}/${answersToSave.length}`, 'warning');
                }
            } else {
                updatePersistentIndicator(savingIndicator, '✅ All answers saved successfully!', 'success');
            }
        }
        
        // Close indicator after delay
        setTimeout(() => closePersistentIndicator(savingIndicator), 2000);
        
        // Update score display
        scoreEl.textContent = playerState.score.toString();
        
        // Clear saved review session since we're submitting
        await clearReviewSession();
        
        // Clear backup since we successfully submitted
        clearAnswersBackup();
        
        // Show results
        await buildResults();
        showScreen('results');
    }

    // Save answers to sessionStorage as backup (no network call)
    function saveAnswersToSessionStorage() {
        try {
            const backupData = {
                answers: playerState.answers,
                score: playerState.score,
                correct: playerState.correct,
                totalQuestions: playerState.totalQuestions,
                questionIndex: playerState.questionIndex,
                timestamp: Date.now(),
                subject_id: currentSubject?.id,
                folder_id: currentFolderId
            };
            sessionStorage.setItem('quiz_answers_backup', JSON.stringify(backupData));
            console.log(`💾 Backed up ${playerState.answers.length} answers to sessionStorage`);
        } catch (e) {
            console.warn('Failed to save answers to sessionStorage:', e);
        }
    }
    
    // Restore answers from sessionStorage if available
    function restoreAnswersFromSessionStorage() {
        try {
            const backupData = sessionStorage.getItem('quiz_answers_backup');
            if (backupData) {
                const data = JSON.parse(backupData);
                // Check if backup is recent (within 2 hours)
                if (Date.now() - data.timestamp < 2 * 60 * 60 * 1000) {
                    playerState.answers = data.answers || [];
                    playerState.score = data.score || 0;
                    playerState.correct = data.correct || 0;
                    playerState.totalQuestions = data.totalQuestions || 0;
                    playerState.questionIndex = data.questionIndex || 0;
                    console.log(`✅ Restored ${playerState.answers.length} answers from backup`);
                    return true;
                }
            }
        } catch (e) {
            console.warn('Failed to restore answers:', e);
        }
        return false;
    }
    
    // Clear sessionStorage backup
    function clearAnswersBackup() {
        try {
            sessionStorage.removeItem('quiz_answers_backup');
            console.log('🗑️ Cleared answers backup');
        } catch (e) {
            console.warn('Failed to clear backup:', e);
        }
    }

    async function saveAnswerToBackend(questionId, isCorrect, score, timeTaken, retryCount = 0) {
        const maxRetries = 3;
        const answerData = {
            question_id: questionId,
            is_correct: isCorrect,
            game_score: score,
            time_taken: timeTaken,
            timestamp: Date.now()
        };
        
        // Save to sessionStorage as backup immediately
        try {
            const backupKey = `answer_backup_${currentSubject?.id}_${questionId}_${Date.now()}`;
            sessionStorage.setItem(backupKey, JSON.stringify(answerData));
        } catch (e) {
            console.warn('Failed to save answer to sessionStorage:', e);
        }
        
        try {
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
            const response = await fetch(saveAnswerUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || ''
                },
                body: JSON.stringify(answerData)
            });
            
            if (response.ok) {
                const data = await response.json();
                console.log('✅ Answer saved successfully:', questionId);
                
                // Show save indicator on mobile
                if (isMobileDevice() && retryCount === 0) {
                    showSaveIndicator('💾 Answer saved', 'success');
                }
                
                // Process any queued answers on successful save
                if (answerSaveQueue.length > 0 && !isSavingQueue) {
                    processAnswerSaveQueue();
                }
                
                return true;
            } else {
                throw new Error('Server returned error: ' + response.status);
            }
        } catch (error) {
            console.error(`Error saving answer (attempt ${retryCount + 1}/${maxRetries}):`, error);
            
            // Retry logic
            if (retryCount < maxRetries) {
                const delay = Math.min(1000 * Math.pow(2, retryCount), 5000); // Exponential backoff
                console.log(`Retrying in ${delay}ms...`);
                
                if (isMobileDevice()) {
                    showSaveIndicator('🔄 Retrying save...', 'warning');
                }
                
                await new Promise(resolve => setTimeout(resolve, delay));
                return await saveAnswerToBackend(questionId, isCorrect, score, timeTaken, retryCount + 1);
            } else {
                // Max retries exceeded, add to queue
                console.error('Max retries exceeded, adding to queue');
                answerSaveQueue.push(answerData);
                
                if (isMobileDevice()) {
                    showSaveIndicator('⚠️ Will retry later', 'error');
                    // Update connection status bar to show queue
                    updateConnectionStatusBar();
                }
                
                // Try to save queue to localStorage for persistence
                try {
                    localStorage.setItem(ANSWER_QUEUE_KEY, JSON.stringify(answerSaveQueue));
                } catch (e) {
                    console.warn('Failed to persist answer queue:', e);
                }
                
                return false;
            }
        }
    }
    
    // Batch save multiple answers at once
    async function batchSaveAnswers(answers) {
        if (!answers || answers.length === 0) {
            return { success: true, saved: 0 };
        }
        
        try {
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
            const response = await fetch(batchSaveAnswerUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || ''
                },
                body: JSON.stringify({ answers })
            });
            
            if (response.ok) {
                const data = await response.json();
                console.log(`✅ Batch saved ${data.saved_count} of ${data.total_count} answers`);
                
                if (isMobileDevice()) {
                    showSaveIndicator(`💾 Saved ${data.saved_count} answers`, 'success');
                }
                
                return {
                    success: true,
                    saved: data.saved_count,
                    total: data.total_count,
                    failed: data.failed_answers || []
                };
            } else {
                throw new Error('Batch save failed: ' + response.status);
            }
        } catch (error) {
            console.error('Error in batch save:', error);
            if (isMobileDevice()) {
                showSaveIndicator('⚠️ Batch save failed', 'error');
            }
            return { success: false, saved: 0, error };
        }
    }
    
    // Process queued answer saves
    async function processAnswerSaveQueue() {
        if (isSavingQueue || answerSaveQueue.length === 0) {
            return;
        }
        
        isSavingQueue = true;
        console.log(`Processing ${answerSaveQueue.length} queued answer saves...`);
        
        // Show mobile indicator for queue processing
        if (isMobileDevice() && answerSaveQueue.length > 0) {
            showSaveIndicator(`📤 Syncing ${answerSaveQueue.length} answer${answerSaveQueue.length > 1 ? 's' : ''}...`, 'info');
        }
        
        const queueCopy = [...answerSaveQueue];
        answerSaveQueue = [];
        
        // Use batch save if there are 3 or more answers
        if (queueCopy.length >= 3) {
            console.log('Using batch save for queue processing');
            const result = await batchSaveAnswers(queueCopy);
            
            if (!result.success) {
                // If batch save completely failed, add all back to queue
                answerSaveQueue.push(...queueCopy);
                if (isMobileDevice()) {
                    showSaveIndicator('⚠️ Sync failed - will retry', 'error');
                }
            } else if (result.failed && result.failed.length > 0) {
                // If some failed, add those back to queue
                const failedAnswers = result.failed.map(f => f.answer);
                answerSaveQueue.push(...failedAnswers);
                if (isMobileDevice()) {
                    showSaveIndicator(`✅ ${result.saved}/${result.total} synced`, 'warning');
                }
            } else {
                // All succeeded
                if (isMobileDevice()) {
                    showSaveIndicator(`✅ All ${result.saved} answers synced`, 'success');
                }
            }
        } else {
            // Process one by one for small queues
            let successCount = 0;
            for (const answerData of queueCopy) {
                try {
                    const success = await saveAnswerToBackend(
                        answerData.question_id,
                        answerData.is_correct,
                        answerData.game_score,
                        answerData.time_taken,
                        0 // Reset retry count for queued items
                    );
                    
                    if (success) {
                        successCount++;
                    } else {
                        // Will be re-added to queue by saveAnswerToBackend
                        console.log('Failed to save queued answer:', answerData.question_id);
                    }
                    
                    // Small delay between saves to avoid overwhelming server
                    await new Promise(resolve => setTimeout(resolve, 200));
                } catch (error) {
                    console.error('Error processing queued answer:', error);
                    answerSaveQueue.push(answerData); // Re-add to queue
                }
            }
            
            // Show result for individual processing
            if (isMobileDevice() && queueCopy.length > 0) {
                if (successCount === queueCopy.length) {
                    showSaveIndicator(`✅ All ${successCount} answers synced`, 'success');
                } else if (successCount > 0) {
                    showSaveIndicator(`⚠️ ${successCount}/${queueCopy.length} synced`, 'warning');
                } else {
                    showSaveIndicator('❌ Sync failed - will retry', 'error');
                }
            }
        }
        
        // Update localStorage with remaining queue
        try {
            if (answerSaveQueue.length > 0) {
                localStorage.setItem(ANSWER_QUEUE_KEY, JSON.stringify(answerSaveQueue));
            } else {
                localStorage.removeItem(ANSWER_QUEUE_KEY);
            }
        } catch (e) {
            console.warn('Failed to update answer queue:', e);
        }
        
        // Update connection status bar after queue processing
        if (isMobileDevice()) {
            updateConnectionStatusBar();
        }
        
        isSavingQueue = false;
    }
    
    // Restore answer save queue from localStorage on page load
    function restoreAnswerSaveQueue() {
        try {
            const savedQueue = localStorage.getItem(ANSWER_QUEUE_KEY);
            if (savedQueue) {
                answerSaveQueue = JSON.parse(savedQueue);
                console.log(`Restored ${answerSaveQueue.length} queued answer saves`);
                
                // Update connection status bar to show queue
                if (isMobileDevice() && answerSaveQueue.length > 0) {
                    updateConnectionStatusBar();
                }
                
                if (answerSaveQueue.length > 0) {
                    // Process queue after a short delay
                    setTimeout(() => processAnswerSaveQueue(), 2000);
                }
            }
        } catch (e) {
            console.warn('Failed to restore answer queue:', e);
        }
    }

    async function buildResults() {
        const accuracy = playerState.totalQuestions
            ? Math.round((playerState.correct / playerState.totalQuestions) * 100)
            : 0;

        const durationSeconds = timeEl.textContent
            ? (() => {
                  const [m, s] = timeEl.textContent.split(':').map((x) => parseInt(x || '0', 10));
                  return m * 60 + s;
              })()
            : 0;

        performanceListEl.innerHTML = '';
        
        // Summary section
        const summaryContainer = document.createElement('div');
        summaryContainer.style.cssText = `
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 24px;
            border-radius: 12px;
            margin-bottom: 24px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        `;
        
        const perfItems = [
            `Total Questions: ${playerState.totalQuestions}`,
            `Correct Answers: ${playerState.correct}`,
            `Wrong Answers: ${playerState.totalQuestions - playerState.correct}`,
            `Accuracy: ${accuracy}%`,
            `Total Score: ${playerState.score}`,
            `Time Taken: ${timeEl ? timeEl.textContent : '00:00'}`,
        ];
        
        perfItems.forEach((txt) => {
            const li = document.createElement('li');
            li.textContent = txt;
            li.style.fontSize = '1.1rem';
            li.style.padding = '8px 0';
            li.style.listStyle = 'none';
            summaryContainer.appendChild(li);
        });
        
        performanceListEl.appendChild(summaryContainer);
        
        // Add detailed question-by-question breakdown
        const breakdownTitle = document.createElement('h5');
        breakdownTitle.textContent = 'Question Breakdown';
        breakdownTitle.style.cssText = `
            margin-top: 24px;
            margin-bottom: 16px;
            color: #1f2937;
            font-weight: 600;
        `;
        performanceListEl.appendChild(breakdownTitle);
        
        // Show each question with answer
        playerState.answers.forEach((answer, index) => {
            if (!answer || !answer.question) return;
            
            const questionCard = document.createElement('div');
            const isCorrect = answer.isCorrect;
            
            questionCard.style.cssText = `
                background: ${isCorrect ? '#f0fdf4' : '#fef2f2'};
                border: 2px solid ${isCorrect ? '#10b981' : '#ef4444'};
                border-radius: 8px;
                padding: 16px;
                margin-bottom: 12px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.05);
            `;
            
            const questionNumber = document.createElement('div');
            questionNumber.style.cssText = `
                font-weight: 700;
                font-size: 0.9rem;
                color: ${isCorrect ? '#059669' : '#dc2626'};
                margin-bottom: 8px;
            `;
            questionNumber.innerHTML = `
                <span style="display: inline-flex; align-items: center; gap: 8px;">
                    ${isCorrect ? '✅' : '❌'} Question ${index + 1}
                    <span style="font-size: 0.85rem; font-weight: 500;">${isCorrect ? 'Correct' : 'Wrong'}</span>
                </span>
            `;
            
            const questionText = document.createElement('div');
            questionText.style.cssText = `
                color: #374151;
                font-size: 1rem;
                margin-bottom: 12px;
                font-weight: 500;
            `;
            questionText.textContent = answer.question.question || 'Question text not available';

            // Question image (if available)
            const questionImage = document.createElement('div');
            if (answer.question.image) {
                questionImage.style.cssText = 'margin-bottom: 12px; text-align: center;';
                questionImage.innerHTML = `<img src="${answer.question.image}" alt="Question image" style="max-width: 100%; max-height: 300px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">`;
            }

            const answerInfo = document.createElement('div');
            answerInfo.style.cssText = `
                font-size: 0.95rem;
                line-height: 1.6;
            `;
            
            if (answer.selectedOption) {
                const yourAnswer = document.createElement('div');
                yourAnswer.style.marginBottom = '8px';
                yourAnswer.innerHTML = `
                    <strong>Your Answer:</strong> 
                    <span style="color: ${isCorrect ? '#059669' : '#dc2626'};">
                        ${answer.selectedOption.key}. ${answer.selectedOption.text || ''}
                    </span>
                `;
                answerInfo.appendChild(yourAnswer);
            } else {
                const noAnswer = document.createElement('div');
                noAnswer.style.cssText = 'color: #6b7280; font-style: italic; margin-bottom: 8px;';
                noAnswer.textContent = 'No answer selected';
                answerInfo.appendChild(noAnswer);
            }
            
            // Correct answer display removed for security purposes
            // This prevents answer sharing and maintains quiz integrity
            /*
            // Show correct answer if wrong
            if (!isCorrect && answer.question.options) {
                const correctOption = answer.question.options.find(opt => opt.correct);
                if (correctOption) {
                    const correctAnswer = document.createElement('div');
                    correctAnswer.innerHTML = `
                        <strong style="color: #059669;">Correct Answer:</strong> 
                        <span style="color: #059669;">
                            ${correctOption.key}. ${correctOption.text || ''}
                        </span>
                    `;
                    answerInfo.appendChild(correctAnswer);
                }
            }
            */
            
            questionCard.appendChild(questionNumber);
            questionCard.appendChild(questionText);
            if (answer.question.image) {
                questionCard.appendChild(questionImage);
            }
            questionCard.appendChild(answerInfo);
            
            performanceListEl.appendChild(questionCard);
        });
        
        // Call API to complete quiz and update attempts
        await completeQuiz();
        
        // Clear saved quiz session since quiz is complete
        await clearQuizSession();
    }
    
    async function completeQuiz() {
        try {
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
            const response = await fetch('/api/dino-game/complete-quiz/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || ''
                },
                body: JSON.stringify({
                    subject_id: currentSubject?.id,
                    folder_id: currentFolderId || null,
                    total_score: playerState.score,
                    total_questions: playerState.totalQuestions,
                    correct_answers: playerState.correct
                })
            });
            
            if (response.ok) {
                const data = await response.json();
                console.log('Quiz completed:', data);
                
                // Show if this is a new high score
                if (data.is_new_high_score) {
                    const highScoreBadge = document.createElement('li');
                    highScoreBadge.innerHTML = '<strong style="color: #10b981;">🎉 New High Score!</strong>';
                    highScoreBadge.style.fontSize = '1.2rem';
                    highScoreBadge.style.padding = '8px 0';
                    performanceListEl.insertBefore(highScoreBadge, performanceListEl.firstChild);
                } else if (data.highest_score > 0) {
                    const bestScoreInfo = document.createElement('li');
                    bestScoreInfo.textContent = `Best Score: ${data.highest_score}`;
                    bestScoreInfo.style.fontSize = '1.1rem';
                    bestScoreInfo.style.padding = '8px 0';
                    bestScoreInfo.style.color = '#6366f1';
                    performanceListEl.appendChild(bestScoreInfo);
                }
            } else {
                console.error('Failed to complete quiz:', await response.text());
            }
        } catch (error) {
            console.error('Error completing quiz:', error);
        }
    }

    // Lobby interactions
    if (subjectListEl) {
        subjectListEl.addEventListener('click', (e) => {
            const btn = e.target.closest('.subject-pill');
            if (!btn) return;
            console.log('=== Subject Pill Clicked ===');
            subjectListEl.querySelectorAll('.subject-pill').forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');
            const subjectId = btn.getAttribute('data-subject-id');
            console.log('Selected subject ID:', subjectId);
            currentSubject = subjectCategories.find((s) => String(s.id) === String(subjectId)) || null;
            console.log('✓ Subject changed to:', currentSubject);
            
            // Update folder list for this subject
            updateFolderList(subjectId);
            
            questionBank = [];
        });
    }

    if (folderGroupEl) {
        folderGroupEl.addEventListener('click', (e) => {
            const btn = e.target.closest('.folder-pill');
            if (!btn) return;
            folderGroupEl.querySelectorAll('.folder-pill').forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');
            currentFolderId = btn.getAttribute('data-folder-id') || '';
            console.log('Selected folder ID:', currentFolderId);
            questionBank = [];
        });
    }

    if (questionTypeGroupEl) {
        questionTypeGroupEl.addEventListener('click', (e) => {
            const btn = e.target.closest('.question-type-pill');
            if (!btn) return;
            questionTypeGroupEl.querySelectorAll('.question-type-pill').forEach((b) => b.classList.remove('active'));
            btn.classList.add('active');
            currentQuestionType = btn.getAttribute('data-question-type') || '';
            questionBank = [];
        });
    }

    if (startBtn) {
        startBtn.addEventListener('click', () => {
            console.log('=== Start Quiz Clicked ===');
            console.log('currentSubject before check:', currentSubject);
            
            // Validate that user has completed all required steps
            // Step 1: Academic Year (always set by default)
            const academicYearDisplay = document.getElementById('academic-year-display');
            if (!academicYearDisplay || !academicYearDisplay.textContent.trim()) {
                showCustomAlert('Step 1 Required', 'Please complete Step 1: Academic Year selection');
                showStep(1);
                return;
            }
            
            // Step 2: Semester selection
            const selectedSemester = document.querySelector('.semester-card.active');
            if (!selectedSemester) {
                showCustomAlert('Step 2 Required', 'Please complete Step 2: Select a semester');
                showStep(2);
                return;
            }
            
            // Step 3: Subject selection (required)
            const selectedSubject = document.querySelector('.subject-pill.active');
            if (!selectedSubject) {
                showCustomAlert('Step 3 Required', 'Please complete Step 3: Select a subject');
                showStep(3);
                return;
            }
            
            if (!currentSubject) {
                console.log('currentSubject is null, attempting to re-initialize...');
                initializeCurrentSubject();
            }
            
            if (!currentSubject) {
                console.error('❌ Still no subject after re-initialization');
                showCustomAlert('Subject Required', 'Please select a subject first! If you already selected one, please refresh the page.');
                showStep(3);
                return;
            }
            
            // Check if there are folders but all have no attempts
            if (hasFoldersButNoAttempts) {
                showCustomAlert('No Attempts Available', 'All folders for this subject have no remaining attempts. Please contact your instructor or select a different subject.');
                showStep(4);
                return;
            }
            
            if (currentFolderId) {
                const selectedFolder = allFolders.find((f) => String(f.id) === String(currentFolderId));
                if (selectedFolder && selectedFolder.max_attempts > 0) {
                    const attemptsLeft = selectedFolder.attempts_remaining !== null && selectedFolder.attempts_remaining !== undefined
                        ? selectedFolder.attempts_remaining
                        : selectedFolder.max_attempts;
                    if (attemptsLeft <= 0) {
                        showCustomAlert('No Attempts Remaining', 'This folder has no attempts left. Please choose another folder or continue without a folder filter.');
                        showStep(4);
                        return;
                    }
                }
            }
            
            // Show instruction modal before starting quiz
            showQuizInstructionModal();
            
            console.log('✓ Starting quiz with subject:', currentSubject);
            
            // On mobile, add history entry for better back button handling
            if (isMobileDevice()) {
                // Push a state entry so back button can be handled
                history.pushState({ screen: 'game', quiz: true }, '', window.location.href);
                console.log('📱 Mobile: Added history state for quiz');
            }
            
            startGame();
        });
    }

    if (resultsPlayAgainBtn) {
        resultsPlayAgainBtn.addEventListener('click', () => {
            // Clear saved states and return to fresh setup
            clearGameState();
            if (window.clearQuizState) window.clearQuizState();
            showScreen('lobby');
            console.log('🔄 Play Again - returning to setup');
        });
    }

    if (resultsNewSubjectBtn) {
        resultsNewSubjectBtn.addEventListener('click', () => {
            // Clear saved states and return to fresh setup
            clearGameState();
            if (window.clearQuizState) window.clearQuizState();
            showScreen('lobby');
            console.log('🔄 New Subject - returning to setup');
        });
    }
    
    if (reviewSubmitBtn) {
        reviewSubmitBtn.addEventListener('click', () => {
            submitReviewAnswers();
        });
    }
    
    if (reviewBackBtn) {
        reviewBackBtn.addEventListener('click', () => {
            // Clear saved states and return to fresh setup
            clearGameState();
            if (window.clearQuizState) window.clearQuizState();
            clearReviewSession();
            showScreen('lobby');
            console.log('🔄 Back to Lobby - returning to setup');
        });
    }
    
    // ====================
    // STEP-BY-STEP NAVIGATION
    // ====================
    
    let currentStep = 1;
    const totalSteps = 5;
    
    function showStep(stepNumber) {
        // Hide all steps
        document.querySelectorAll('.step-section').forEach(section => {
            section.style.display = 'none';
        });
        
        // Show current step
        const stepSection = document.getElementById(`step-${stepNumber}`);
        if (stepSection) {
            stepSection.style.display = 'block';
        }
        
        // Update progress indicators
        document.querySelectorAll('.step-item').forEach((item, index) => {
            const step = index + 1;
            if (step < stepNumber) {
                item.classList.add('completed');
                item.classList.remove('active');
            } else if (step === stepNumber) {
                item.classList.add('active');
                item.classList.remove('completed');
            } else {
                item.classList.remove('active', 'completed');
            }
        });
        
        // Update info text
        const infoText = document.getElementById('step-info-text');
        if (infoText) {
            const stepTexts = {
                1: 'Review the academic year',
                2: 'Select which semester to study',
                3: 'Choose a subject from available courses',
                4: 'Optionally select a specific folder',
                5: 'Choose question type or select all types'
            };
            infoText.textContent = stepTexts[stepNumber] || 'Complete each step to configure your quiz';
        }
        
        currentStep = stepNumber;
    }
    
    // Next button handlers
    const stepNextButtons = document.querySelectorAll('.step-next-btn');
    console.log('Found step-next-btn buttons:', stepNextButtons.length);
    stepNextButtons.forEach((btn, index) => {
        console.log(`Attaching listener to button ${index + 1}, step:`, btn.getAttribute('data-current-step'));
        btn.addEventListener('click', async (e) => {
            console.log('Step button clicked!', e.currentTarget);
            const step = parseInt(e.currentTarget.getAttribute('data-current-step'));
            console.log('Current step:', step);
            
            // Validate step before moving forward
            if (step === 3) {
                // Check if subject is selected
                const selectedSubject = document.querySelector('.subject-pill.active');
                if (!selectedSubject) {
                    showCustomAlert('Selection Required', 'Please select a subject first!');
                    return;
                }
            }
            
            if (step < totalSteps) {
                // Special handling when moving from step 2 (semester) to step 3 (subject)
                if (step === 2) {
                    const selectedSemester = document.querySelector('.semester-card.active');
                    if (selectedSemester) {
                        const semester = selectedSemester.getAttribute('data-semester');
                        // Reload subjects for selected semester
                        await loadSubjectsBySemester(semester);
                        // Update display
                        const semesterDisplay = document.getElementById('selected-semester-display');
                        if (semesterDisplay) {
                            semesterDisplay.textContent = semester;
                        }
                    }
                }
                
                showStep(step + 1);
                
                // Update folder list when moving to step 4
                if (step + 1 === 4) {
                    if (currentSubject) {
                        updateFolderList(currentSubject.id);
                    }
                }
            }
        });
    });
    
    // Back button handlers
    document.querySelectorAll('.step-back-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const step = parseInt(e.currentTarget.getAttribute('data-current-step'));
            if (step > 1) {
                showStep(step - 1);
            }
        });
    });
    
    // Subject selection validation for step 3
    if (subjectListEl) {
        subjectListEl.addEventListener('click', (e) => {
            if (e.target.classList.contains('subject-pill')) {
                // Enable next button when subject is selected
                const nextBtn = document.querySelector('.step-next-btn[data-current-step="3"]');
                if (nextBtn) {
                    nextBtn.disabled = false;
                }
            }
        });
    }
    
    // Semester card selection
    document.querySelectorAll('.semester-card').forEach(card => {
        card.addEventListener('click', async function() {
            // Remove active from all cards
            document.querySelectorAll('.semester-card').forEach(c => c.classList.remove('active'));
            // Add active to clicked card
            this.classList.add('active');
            
            // Update hidden input
            const semester = this.getAttribute('data-semester');
            const semesterInput = document.getElementById('semester-selector');
            if (semesterInput) {
                semesterInput.value = semester;
            }
            
            // Reload subjects for the selected semester
            await loadSubjectsBySemester(semester);
            
            // Update the subject list in step 2 to reflect the semester change
            // This will happen automatically through loadSubjectsBySemester
        });
    });
    
    // Initialize with step 1
    showStep(1);
    
    // Semester selector (kept for compatibility)
    if (semesterSelector) {
        semesterSelector.addEventListener('change', async (e) => {
            const selectedSemester = e.target.value;
            const currentSemesterDisplay = document.getElementById('current-semester-display');
            if (currentSemesterDisplay) {
                currentSemesterDisplay.textContent = selectedSemester;
            }
            await loadSubjectsBySemester(selectedSemester);
        });
    }

    // Keyboard controls for answers
    window.addEventListener('keydown', (e) => {
        if (!screens.game.classList.contains('active')) return;
        const key = e.key.toLowerCase();
        
        // Question answer keys (Q, W, E, R)
        if (key === 'q' || key === 'w' || key === 'e' || key === 'r') {
            const optionKey = key.toUpperCase();
            if (!currentQuestion) return;
            const opt = currentQuestion.options.find((o) => o.key === optionKey);
            if (opt) answerQuestion(opt);
        }
    });
    
    // ========================================
    // STATE PERSISTENCE - Survive Page Refresh
    // ========================================
    
    // Use unique student ID to ensure complete data isolation between users
    const STUDENT_ID = window.DINO_GAME_CONFIG?.studentId || 'guest';
    const GAME_STATE_KEY = 'dino_game_state_' + STUDENT_ID;
    const ANSWER_QUEUE_KEY = 'answer_save_queue_' + STUDENT_ID;
    const QUIZ_SESSION_KEY = 'quiz_session_key_' + STUDENT_ID;
    const REVIEW_SESSION_KEY = 'quiz_review_session_key_' + STUDENT_ID;
    
    // Clean up old quiz data on page load to ensure fresh start
    function cleanupOldQuizData() {
        console.log('🧹 Cleaning up old quiz data for fresh start...');
        try {
            // Clear game state
            localStorage.removeItem(GAME_STATE_KEY);
            // Clear sessions (users must go through setup)
            localStorage.removeItem(QUIZ_SESSION_KEY);
            localStorage.removeItem(REVIEW_SESSION_KEY);
            console.log('✅ Old quiz data cleaned - users will start fresh at setup');
        } catch (e) {
            console.warn('Failed to cleanup old data:', e);
        }
    }
    
    // Run cleanup on page load
    cleanupOldQuizData();
    
    // Clean up localStorage data from other users on page load
    function cleanupOtherUsersData() {
        console.log('🧹 Cleaning up data from other users...');
        const keysToClean = [];
        
        // Scan all localStorage keys
        for (let i = 0; i < localStorage.length; i++) {
            const key = localStorage.key(i);
            
            // Check if it's a dino game key
            if (key && (
                key.startsWith('dino_game_state_') ||
                key.startsWith('answer_save_queue_') ||
                key.startsWith('quiz_session_key_') ||
                key.startsWith('quiz_review_session_key_')
            )) {
                // If it doesn't belong to current user, mark for deletion
                if (!key.endsWith('_' + STUDENT_ID)) {
                    keysToClean.push(key);
                }
            }
        }
        
        // Remove other users' data
        keysToClean.forEach(key => {
            localStorage.removeItem(key);
            console.log('  Removed:', key);
        });
        
        if (keysToClean.length > 0) {
            console.log(`✅ Cleaned up ${keysToClean.length} items from other users`);
        } else {
            console.log('✅ No cleanup needed - storage is clean');
        }
    }
    
    // Run cleanup on initialization
    cleanupOtherUsersData();
    
    // Detect if user is on mobile device
    function isMobileDevice() {
        return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent) ||
               (window.innerWidth <= 768);
    }
    
    // Monitor network connection status on mobile
    let isOnline = navigator.onLine;
    let networkStatusIndicatorShown = false;
    
    // Show/update persistent connection status bar for mobile
    function updateConnectionStatusBar() {
        if (!isMobileDevice()) return;
        
        const existingBar = document.getElementById('connection-status-bar');
        
        if (!isOnline || answerSaveQueue.length > 0) {
            // Show status bar
            let bar = existingBar;
            if (!bar) {
                bar = document.createElement('div');
                bar.id = 'connection-status-bar';
                bar.style.cssText = `
                    position: fixed;
                    bottom: 0;
                    left: 0;
                    right: 0;
                    background: ${!isOnline ? '#f59e0b' : '#3b82f6'};
                    color: white;
                    padding: 8px 16px;
                    text-align: center;
                    font-size: 13px;
                    font-weight: 600;
                    z-index: 9999;
                    box-shadow: 0 -2px 8px rgba(0,0,0,0.1);
                    animation: slideUp 0.3s ease;
                `;
                document.body.appendChild(bar);
                
                // Add slideUp animation
                const style = document.createElement('style');
                style.textContent = `
                    @keyframes slideUp {
                        from { transform: translateY(100%); }
                        to { transform: translateY(0); }
                    }
                `;
                document.head.appendChild(style);
            }
            
            // Update bar content and color
            if (!isOnline) {
                bar.style.background = '#f59e0b';
                bar.textContent = `📴 Offline${answerSaveQueue.length > 0 ? ` - ${answerSaveQueue.length} answer${answerSaveQueue.length > 1 ? 's' : ''} pending` : ''}`;
            } else if (answerSaveQueue.length > 0) {
                bar.style.background = '#3b82f6';
                bar.innerHTML = `📤 Syncing ${answerSaveQueue.length} answer${answerSaveQueue.length > 1 ? 's' : ''}... <span style="animation: pulse 1.5s infinite;">●</span>`;
            }
        } else if (existingBar) {
            // Remove bar when online and queue is empty
            existingBar.style.animation = 'slideDown 0.3s ease';
            setTimeout(() => existingBar.remove(), 300);
        }
    }
    
    if (isMobileDevice()) {
        // Initial status check
        updateConnectionStatusBar();
        
        window.addEventListener('online', () => {
            isOnline = true;
            updateConnectionStatusBar();
            showSaveIndicator('🌐 Back online', 'success');
            // Process any queued saves
            if (answerSaveQueue.length > 0) {
                setTimeout(() => {
                    processAnswerSaveQueue();
                    // Update bar after processing
                    setTimeout(() => updateConnectionStatusBar(), 500);
                }, 1000);
            }
        });
        
        window.addEventListener('offline', () => {
            isOnline = false;
            updateConnectionStatusBar();
            showSaveIndicator('📴 Offline - answers will be saved when reconnected', 'warning');
        });
        
        // Periodically update connection status bar
        setInterval(updateConnectionStatusBar, 2000);
    }
    
    // Show mobile-friendly save indicator
    function showSaveIndicator(message = '💾 Saved', type = 'success') {
        // Remove existing indicator
        const existing = document.getElementById('mobile-save-indicator');
        if (existing) existing.remove();
        
        // Determine background color based on type
        let bgColor;
        switch(type) {
            case 'success':
                bgColor = '#10b981'; // green
                break;
            case 'error':
                bgColor = '#ef4444'; // red
                break;
            case 'warning':
                bgColor = '#f59e0b'; // amber
                break;
            case 'info':
                bgColor = '#3b82f6'; // blue
                break;
            default:
                bgColor = '#10b981';
        }
        
        const indicator = document.createElement('div');
        indicator.id = 'mobile-save-indicator';
        indicator.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: ${bgColor};
            color: white;
            padding: 12px 20px;
            border-radius: 8px;
            font-size: 14px;
            font-weight: 600;
            z-index: 10000;
            box-shadow: 0 4px 12px rgba(0,0,0,0.2);
            animation: slideInRight 0.3s ease, fadeOut 0.3s ease 2.7s;
            pointer-events: none;
        `;
        indicator.textContent = message;
        document.body.appendChild(indicator);
        
        // Auto-remove after 3 seconds (info type stays shorter)
        const duration = type === 'info' ? 2000 : 3000;
        setTimeout(() => {
            indicator.remove();
        }, duration);
    }
    
    // Generate unique session key for review sessions
    function getSessionKey() {
        if (!currentSubject) return null;
        const folderPart = currentFolderId || 'all';
        const timestamp = Date.now();
        return `review_${currentSubject.id}_${folderPart}_${timestamp}`;
    }
    
    // Save review session to backend
    async function saveReviewSession() {
        if (!currentSubject || playerState.answers.length === 0) {
            console.log('No review data to save');
            return;
        }
        
        try {
            const sessionKey = getSessionKey();
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
            
            const reviewData = {
                subject_id: currentSubject.id,
                folder_id: currentFolderId || null,
                session_key: sessionKey,
                answers_data: playerState.answers,
                player_state: {
                    score: playerState.score,
                    correct: playerState.correct,
                    totalQuestions: playerState.totalQuestions,
                    questionIndex: playerState.questionIndex
                },
                timer_data: {
                    timeElapsed: timeEl.textContent,
                    timerEnabled: timerEnabled,
                    showAnswerFeedback: showAnswerFeedback
                }
            };
            
            // Save to sessionStorage as fallback (for offline/network issues)
            try {
                sessionStorage.setItem('quiz_review_backup', JSON.stringify(reviewData));
            } catch (e) {
                console.warn('Failed to save to sessionStorage:', e);
            }
            
            const response = await fetch('/api/dino-game/save-review-session/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || ''
                },
                body: JSON.stringify(reviewData)
            });
            
            if (response.ok) {
                const data = await response.json();
                // Store session key in localStorage for retrieval
                localStorage.setItem(REVIEW_SESSION_KEY, data.session_key);
                console.log('✅ Review session saved successfully:', data.session_key);
                
                // Show mobile-friendly indicator on first save
                if (isMobileDevice() && !sessionStorage.getItem('save_indicator_shown')) {
                    showSaveIndicator('💾 Auto-saving answers');
                    sessionStorage.setItem('save_indicator_shown', 'true');
                }
            } else {
                console.error('Failed to save review session:', await response.text());
                if (isMobileDevice()) {
                    showSaveIndicator('⚠️ Save failed', 'error');
                }
            }
        } catch (error) {
            console.error('Error saving review session:', error);
            if (isMobileDevice()) {
                showSaveIndicator('⚠️ Network error', 'error');
            }
        }
    }
    
    // Save active quiz session for auto-save and recovery
    async function saveQuizSession() {
        if (!currentSubject || !questionBank || questionBank.length === 0) {
            console.log('No quiz data to save');
            return;
        }
        
        try {
            const sessionKey = getSessionKey();
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
            
            const quizData = {
                subject_id: currentSubject.id,
                folder_id: currentFolderId || null,
                session_key: sessionKey,
                answers_data: playerState.answers,
                player_state: {
                    score: playerState.score,
                    correct: playerState.correct,
                    totalQuestions: playerState.totalQuestions,
                    questionIndex: playerState.questionIndex
                },
                timer_data: {
                    timeElapsed: timeEl.textContent,
                    timerEnabled: timerEnabled,
                    showAnswerFeedback: showAnswerFeedback
                },
                question_bank: questionBank,
                used_question_ids: usedQuestionIds,
                current_question_index: playerState.questionIndex
            };
            
            // Save to sessionStorage as fallback (for offline/network issues)
            try {
                sessionStorage.setItem('quiz_session_backup', JSON.stringify(quizData));
            } catch (e) {
                console.warn('Failed to save to sessionStorage:', e);
            }
            
            const response = await fetch('/api/dino-game/save-quiz-session/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || ''
                },
                body: JSON.stringify(quizData)
            });
            
            if (response.ok) {
                const data = await response.json();
                // Store session key in localStorage for retrieval
                localStorage.setItem(QUIZ_SESSION_KEY, data.session_key);
                console.log('✅ Quiz session auto-saved:', data.session_key);
                
                // Show mobile-friendly indicator on first save
                if (isMobileDevice() && !sessionStorage.getItem('quiz_save_indicator_shown')) {
                    showSaveIndicator('💾 Auto-saving progress');
                    sessionStorage.setItem('quiz_save_indicator_shown', 'true');
                }
            } else {
                console.error('Failed to save quiz session:', await response.text());
                if (isMobileDevice()) {
                    showSaveIndicator('⚠️ Save failed', 'error');
                }
            }
        } catch (error) {
            console.error('Error saving quiz session:', error);
            if (isMobileDevice()) {
                showSaveIndicator('⚠️ Network error', 'error');
            }
        }
    }
    
    // Restore review session from backend
    async function restoreReviewSession() {
        const sessionKey = localStorage.getItem(REVIEW_SESSION_KEY);
        if (!sessionKey) {
            console.log('No saved review session found');
            // Try sessionStorage fallback
            return await restoreFromSessionStorage();
        }
        
        try {
            const response = await fetch(`/api/dino-game/get-review-session/?session_key=${encodeURIComponent(sessionKey)}`);
            
            if (!response.ok) {
                if (response.status === 404 || response.status === 410) {
                    // Session not found or expired
                    localStorage.removeItem(REVIEW_SESSION_KEY);
                    console.log('Review session expired or not found');
                    // Try sessionStorage fallback
                    return await restoreFromSessionStorage();
                }
                return false;
            }
            
            const data = await response.json();
            
            // Restore subject
            currentSubject = subjectCategories.find(s => s.id === data.subject_id);
            currentFolderId = data.folder_id || '';
            
            // Restore player state
            if (data.player_state) {
                Object.assign(playerState, data.player_state);
            }
            
            // Restore answers
            if (data.answers_data && data.answers_data.length > 0) {
                playerState.answers = data.answers_data;
            }
            
            // Restore timer data
            if (data.timer_data) {
                timerEnabled = data.timer_data.timerEnabled;
                showAnswerFeedback = data.timer_data.showAnswerFeedback;
                if (data.timer_data.timeElapsed) {
                    timeEl.textContent = data.timer_data.timeElapsed;
                }
            }
            
            // Update UI
            scoreEl.textContent = playerState.score.toString();
            
            // Show review screen with restored data
            showReviewScreen();
            
            console.log('✅ Review session restored successfully');
            
            // Show mobile notification
            if (isMobileDevice()) {
                showSaveIndicator('✅ Session restored', 'success');
            }
            
            return true;
        } catch (error) {
            console.error('Error restoring review session:', error);
            localStorage.removeItem(REVIEW_SESSION_KEY);
            // Try sessionStorage fallback
            return await restoreFromSessionStorage();
        }
    }
    
    // Restore from sessionStorage as fallback (for offline scenarios)
    async function restoreFromSessionStorage() {
        try {
            const backup = sessionStorage.getItem('quiz_review_backup');
            if (!backup) {
                console.log('No sessionStorage backup found');
                return false;
            }
            
            const data = JSON.parse(backup);
            
            // Restore subject
            currentSubject = subjectCategories.find(s => s.id === data.subject_id);
            currentFolderId = data.folder_id || '';
            
            // Restore player state
            if (data.player_state) {
                Object.assign(playerState, data.player_state);
            }
            
            // Restore answers
            if (data.answers_data && data.answers_data.length > 0) {
                playerState.answers = data.answers_data;
            }
            
            // Restore timer data
            if (data.timer_data) {
                timerEnabled = data.timer_data.timerEnabled;
                showAnswerFeedback = data.timer_data.showAnswerFeedback;
                if (data.timer_data.timeElapsed) {
                    timeEl.textContent = data.timer_data.timeElapsed;
                }
            }
            
            // Update UI
            scoreEl.textContent = playerState.score.toString();
            
            // Show review screen with restored data
            showReviewScreen();
            
            console.log('✅ Review session restored from sessionStorage backup');
            
            // Show mobile notification
            if (isMobileDevice()) {
                showSaveIndicator('✅ Session restored (offline)', 'success');
            }
            
            return true;
        } catch (error) {
            console.error('Error restoring from sessionStorage:', error);
            return false;
        }
    }
    
    // Clear review session from backend
    async function clearReviewSession() {
        const sessionKey = localStorage.getItem(REVIEW_SESSION_KEY);
        
        // Clear sessionStorage backup regardless
        try {
            sessionStorage.removeItem('quiz_review_backup');
            sessionStorage.removeItem('save_indicator_shown');
        } catch (e) {
            console.warn('Failed to clear sessionStorage:', e);
        }
        
        if (!sessionKey) return;
        
        try {
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
            
            const response = await fetch('/api/dino-game/clear-review-session/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || ''
                },
                body: JSON.stringify({ session_key: sessionKey })
            });
            
            if (response.ok) {
                localStorage.removeItem(REVIEW_SESSION_KEY);
                console.log('✅ Review session cleared successfully');
            }
        } catch (error) {
            console.error('Error clearing review session:', error);
        }
    }
    
    // Restore active quiz session from backend
    async function restoreQuizSession() {
        const sessionKey = localStorage.getItem(QUIZ_SESSION_KEY);
        if (!sessionKey) {
            console.log('No saved quiz session found');
            return false;
        }
        
        try {
            const response = await fetch(`/api/dino-game/get-review-session/?session_key=${encodeURIComponent(sessionKey)}`);
            
            if (!response.ok) {
                if (response.status === 404 || response.status === 410) {
                    // Session not found or expired
                    localStorage.removeItem(QUIZ_SESSION_KEY);
                    sessionStorage.removeItem('quiz_session_backup');
                    console.log('Quiz session expired or not found');
                }
                return false;
            }
            
            const data = await response.json();
            
            // Check if it's an active quiz session
            if (!data.is_active_quiz) {
                console.log('Not an active quiz session');
                return false;
            }
            
            // Restore subject
            currentSubject = subjectCategories.find(s => s.id === data.subject_id);
            currentFolderId = data.folder_id || '';
            
            // Restore question bank and used IDs
            if (data.question_bank) {
                questionBank = data.question_bank;
                usedQuestionIds = data.used_question_ids || [];
            }
            
            // Restore player state
            if (data.player_state) {
                Object.assign(playerState, data.player_state);
            }
            
            // IMPORTANT: Restore current question index from backend
            // This ensures we continue from the correct question after refresh
            if (data.current_question_index !== undefined) {
                playerState.questionIndex = data.current_question_index;
                console.log('✅ Restored question index:', playerState.questionIndex);
            }
            
            // Restore answers
            if (data.answers_data && data.answers_data.length > 0) {
                playerState.answers = data.answers_data;
            }
            
            // Restore timer data
            if (data.timer_data) {
                timerEnabled = data.timer_data.timerEnabled;
                showAnswerFeedback = data.timer_data.showAnswerFeedback;
                if (data.timer_data.timeElapsed) {
                    timeEl.textContent = data.timer_data.timeElapsed;
                }
            }
            
            // Update UI
            scoreEl.textContent = playerState.score.toString();
            questionCountEl.textContent = playerState.totalQuestions + '/' + MAX_QUESTIONS;
            
            console.log('✅ Quiz session restored successfully');
            
            // Show mobile notification
            if (isMobileDevice()) {
                showSaveIndicator('✅ Quiz restored', 'success');
            }
            
            return true;
        } catch (error) {
            console.error('Error restoring quiz session:', error);
            return false;
        }
    }
    
    // Clear quiz session from backend
    async function clearQuizSession() {
        const sessionKey = localStorage.getItem(QUIZ_SESSION_KEY);
        
        // Clear sessionStorage backup regardless
        try {
            sessionStorage.removeItem('quiz_session_backup');
            sessionStorage.removeItem('quiz_save_indicator_shown');
        } catch (e) {
            console.warn('Failed to clear sessionStorage:', e);
        }
        
        if (!sessionKey) return;
        
        try {
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
            
            const response = await fetch('/api/dino-game/clear-review-session/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || ''
                },
                body: JSON.stringify({ session_key: sessionKey })
            });
            
            if (response.ok) {
                localStorage.removeItem(QUIZ_SESSION_KEY);
                console.log('✅ Quiz session cleared successfully');
            }
        } catch (error) {
            console.error('Error clearing quiz session:', error);
        }
    }
    
    // Show notification to user about recovered quiz session
    function showQuizRecoveryNotification() {
        // Create modal overlay
        const overlay = document.createElement('div');
        overlay.style.cssText = `
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.75);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 9999;
            animation: fadeIn 0.3s ease;
        `;

        // Create modal box
        const modal = document.createElement('div');
        modal.style.cssText = `
            background: white;
            border-radius: 20px;
            padding: 0;
            max-width: 550px;
            width: 90%;
            box-shadow: 0 25px 70px rgba(0, 0, 0, 0.4);
            animation: slideIn 0.3s ease;
            overflow: hidden;
        `;

        // Create header
        const header = document.createElement('div');
        header.style.cssText = `
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 32px 24px;
            text-align: center;
        `;
        
        const icon = document.createElement('div');
        icon.innerHTML = '💾';
        icon.style.cssText = `
            font-size: 64px;
            margin-bottom: 16px;
        `;
        
        const title = document.createElement('h2');
        title.textContent = 'Quiz Session Recovered!';
        title.style.cssText = `
            color: white;
            margin: 0;
            font-size: 28px;
            font-weight: 700;
        `;
        
        header.appendChild(icon);
        header.appendChild(title);

        // Create body
        const body = document.createElement('div');
        body.style.cssText = `
            padding: 32px 24px;
            color: #333;
        `;

        const message = document.createElement('p');
        message.innerHTML = `
            We found a saved quiz session with <strong>${playerState.answers.length} answered questions</strong>. 
            Would you like to continue where you left off, or start a new quiz?
        `;
        message.style.cssText = `
            font-size: 17px;
            line-height: 1.6;
            margin: 0 0 24px 0;
            color: #555;
            text-align: center;
        `;
        body.appendChild(message);
        
        const info = document.createElement('div');
        info.style.cssText = `
            background: #f8f9fa;
            padding: 16px;
            border-radius: 12px;
            margin-bottom: 24px;
            border-left: 4px solid #667eea;
        `;
        info.innerHTML = `
            <div style="margin: 8px 0;"><strong>Subject:</strong> ${currentSubject ? currentSubject.name : 'Unknown'}</div>
            <div style="margin: 8px 0;"><strong>Progress:</strong> ${playerState.totalQuestions}/${MAX_QUESTIONS} questions</div>
            <div style="margin: 8px 0;"><strong>Score:</strong> ${playerState.score} points</div>
        `;
        body.appendChild(info);

        // Create buttons container
        const buttonsContainer = document.createElement('div');
        buttonsContainer.style.cssText = `
            display: flex;
            gap: 12px;
            justify-content: center;
        `;

        // Continue button
        const continueBtn = document.createElement('button');
        continueBtn.textContent = '▶️ Continue Quiz';
        continueBtn.style.cssText = `
            flex: 1;
            padding: 16px 24px;
            font-size: 18px;
            font-weight: 600;
            color: white;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border: none;
            border-radius: 12px;
            cursor: pointer;
            transition: all 0.3s ease;
        `;
        continueBtn.onmouseover = () => {
            continueBtn.style.transform = 'translateY(-2px)';
            continueBtn.style.boxShadow = '0 8px 16px rgba(102, 126, 234, 0.4)';
        };
        continueBtn.onmouseout = () => {
            continueBtn.style.transform = '';
            continueBtn.style.boxShadow = '';
        };
        continueBtn.onclick = () => {
            document.body.removeChild(overlay);
            // Resume quiz from where we left off
            showScreen('game');
            
            // Restart timer
            if (gameTimerId) clearInterval(gameTimerId);
            gameTimerId = setInterval(updateTimer, 1000);
            
            // Show next question
            beginQuestion();
        };

        // Start Fresh button
        const startFreshBtn = document.createElement('button');
        startFreshBtn.textContent = '🔄 Start Fresh';
        startFreshBtn.style.cssText = `
            flex: 1;
            padding: 16px 24px;
            font-size: 18px;
            font-weight: 600;
            color: #667eea;
            background: white;
            border: 2px solid #667eea;
            border-radius: 12px;
            cursor: pointer;
            transition: all 0.3s ease;
        `;
        startFreshBtn.onmouseover = () => {
            startFreshBtn.style.transform = 'translateY(-2px)';
            startFreshBtn.style.background = '#f8f9fa';
        };
        startFreshBtn.onmouseout = () => {
            startFreshBtn.style.transform = '';
            startFreshBtn.style.background = 'white';
        };
        startFreshBtn.onclick = async () => {
            document.body.removeChild(overlay);
            // Clear saved session
            await clearQuizSession();
            // Reset and start fresh
            resetState();
            initializeCurrentSubject();
            if (currentSubject) {
                updateFolderList(currentSubject.id);
            }
            showScreen('lobby');
        };

        buttonsContainer.appendChild(continueBtn);
        buttonsContainer.appendChild(startFreshBtn);
        body.appendChild(buttonsContainer);

        modal.appendChild(header);
        modal.appendChild(body);
        overlay.appendChild(modal);
        document.body.appendChild(overlay);
    }
    
    // Save game state to localStorage
    function saveGameState() {
        const state = {
            playerState: playerState,
            questionBank: questionBank,
            usedQuestionIds: usedQuestionIds,
            currentQuestion: currentQuestion,
            questionActive: questionActive,
            startTime: startTime,
            timerEnabled: timerEnabled,
            showAnswerFeedback: showAnswerFeedback,
            currentSubject: currentSubject,
            currentFolderId: currentFolderId,
            currentQuestionType: currentQuestionType,
            MAX_QUESTIONS: MAX_QUESTIONS,
            timestamp: Date.now(),
            activeScreen: Object.keys(screens).find(key => screens[key]?.classList.contains('active'))
        };
        
        try {
            localStorage.setItem(GAME_STATE_KEY, JSON.stringify(state));
            console.log('Game state saved');
        } catch (err) {
            console.error('Failed to save game state:', err);
        }
    }
    
    // Restore game state from localStorage
    function restoreGameState() {
        try {
            const saved = localStorage.getItem(GAME_STATE_KEY);
            if (!saved) return false;
            
            const state = JSON.parse(saved);
            
            // Check if state is recent (within 2 hours, or 4 hours on mobile for better experience)
            const expiryTime = isMobileDevice() ? (4 * 60 * 60 * 1000) : (2 * 60 * 60 * 1000);
            if (Date.now() - state.timestamp > expiryTime) {
                console.log('Game state expired');
                clearGameState();
                return false;
            }
            
            // On mobile, restore even from lobby if recent (within 30 minutes)
            const recentTime = 30 * 60 * 1000;
            const isRecent = (Date.now() - state.timestamp) < recentTime;
            
            // Only restore if user was actively in game or review mode
            // OR on mobile if state is very recent (handles quick back navigation)
            if (!state.activeScreen || 
                (state.activeScreen !== 'game' && state.activeScreen !== 'review' && 
                 !(isMobileDevice() && isRecent && questionBank.length > 0))) {
                console.log('No active quiz to restore');
                return false;
            }
            
            // Restore all state variables
            Object.assign(playerState, state.playerState);
            questionBank = state.questionBank || [];
            usedQuestionIds = state.usedQuestionIds || [];
            currentQuestion = state.currentQuestion;
            questionActive = state.questionActive;
            startTime = state.startTime;
            timerEnabled = state.timerEnabled;
            showAnswerFeedback = state.showAnswerFeedback;
            currentSubject = state.currentSubject;
            currentFolderId = state.currentFolderId;
            currentQuestionType = state.currentQuestionType;
            MAX_QUESTIONS = state.MAX_QUESTIONS;
            
            // Restore UI elements
            scoreEl.textContent = playerState.score.toString();
            questionCountEl.textContent = playerState.totalQuestions + '/' + MAX_QUESTIONS;
            
            // Update timer display
            if (startTime) {
                const elapsed = Math.floor((Date.now() - startTime) / 1000);
                timeEl.textContent = formatTime(elapsed);
                
                // Restart the game timer interval
                if (gameTimerId) clearInterval(gameTimerId);
                gameTimerId = setInterval(updateTimer, 1000);
            }
            
            // IMPORTANT: Skip lobby and go directly to the active screen
            // Force game screen on mobile even if state says lobby (for back button handling)
            const targetScreen = (isMobileDevice() && state.activeScreen === 'lobby' && questionBank.length > 0) 
                ? 'game' 
                : state.activeScreen;
            
            showScreen(targetScreen);
            
            // If in game screen, restore current question and continue
            if (targetScreen === 'game' || state.activeScreen === 'game') {
                if (currentQuestion) {
                    displayCurrentQuestion();
                    
                    // Resume question timer if it was active
                    if (questionActive && timerEnabled) {
                        // Restart question timer from where it left off
                        startQuestionTimer();
                    }
                } else if (questionBank.length > 0) {
                    // If no current question but we have questions, show next one
                    beginQuestion();
                }
                
                console.log('📱 Game resumed at question', playerState.totalQuestions, 'of', MAX_QUESTIONS);
            } 
            // If in review screen, restore the review display
            else if (state.activeScreen === 'review') {
                displayReviewAnswers();
                console.log('Review mode restored');
            }
            
            console.log('Quiz session fully restored - resuming from where you left off!');
            return true;
        } catch (err) {
            console.error('Failed to restore game state:', err);
            clearGameState();
            return false;
        }
    }
    
    // Display current question (helper for restore)
    function displayCurrentQuestion() {
        if (!currentQuestion) return;
        
        quizSubjectLabelEl.textContent = currentQuestion.subjectLabel + ' Quiz';
        quizQuestionEl.textContent = currentQuestion.question;
        quizOptionsEl.innerHTML = '';
        
        currentQuestion.options.forEach((opt) => {
            const btn = document.createElement('button');
            btn.className = 'dino-option-btn';
            btn.setAttribute('data-key', opt.key);
            btn.innerHTML = `<strong>${opt.key}.</strong> ${opt.text}`;
            btn.addEventListener('click', () => answerQuestion(opt));
            quizOptionsEl.appendChild(btn);
        });
    }
    
    // Clear game state
    function clearGameState() {
        try {
            localStorage.removeItem(GAME_STATE_KEY);
            console.log('Game state cleared');
        } catch (err) {
            console.error('Failed to clear game state:', err);
        }
    }
    
    // Save state periodically during game
    setInterval(() => {
        const gameScreen = screens['game'];
        const reviewScreen = screens['review'];
        if (gameScreen?.classList.contains('active')) {
            saveGameState();
            if (window.saveQuizState) window.saveQuizState();
        } else if (reviewScreen?.classList.contains('active')) {
            // Save review session when in review mode
            saveReviewSession();
        }
    }, 3000); // Save every 3 seconds
    
    // Mobile-specific: Save state when page visibility changes (back button, tab switch, etc.)
    if (isMobileDevice()) {
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                // User navigated away or minimized - save state immediately
                const gameScreen = screens['game'];
                const reviewScreen = screens['review'];
                if (gameScreen?.classList.contains('active')) {
                    saveGameState();
                    saveQuizSession();
                    console.log('📱 Mobile: State saved on visibility change');
                } else if (reviewScreen?.classList.contains('active')) {
                    saveReviewSession();
                    console.log('📱 Mobile: Review state saved on visibility change');
                }
            } else {
                // User came back - state will auto-restore on load
                console.log('📱 Mobile: Page visible again');
                // Update connection status bar if needed
                if (typeof updateConnectionStatusBar === 'function') {
                    updateConnectionStatusBar();
                }
            }
        });
        
        // Save state before page unload on mobile
        window.addEventListener('beforeunload', () => {
            const gameScreen = screens['game'];
            const reviewScreen = screens['review'];
            if (gameScreen?.classList.contains('active')) {
                saveGameState();
                saveQuizSession();
            } else if (reviewScreen?.classList.contains('active')) {
                saveReviewSession();
            }
        });
        
        // Save state on mobile back button (popstate)
        window.addEventListener('popstate', (event) => {
            console.log('📱 Mobile: Back button pressed', event.state);
            
            const gameScreen = screens['game'];
            const reviewScreen = screens['review'];
            
            // Save current state before handling back
            if (gameScreen?.classList.contains('active')) {
                saveGameState();
                saveQuizSession();
                console.log('📱 Mobile: State saved on back button');
                
                // Prevent actual navigation - keep user on quiz
                event.preventDefault();
                
                // Push state back to keep user in quiz
                history.pushState({ screen: 'game', quiz: true }, '', window.location.href);
                
                // Show confirmation if they really want to leave
                if (confirm('Are you sure you want to exit the quiz? Your progress is saved.')) {
                    // User confirmed - go back to lobby
                    clearGameState();
                    showScreen('lobby');
                } else {
                    // User cancelled - stay on question
                    console.log('📱 Mobile: User chose to continue quiz');
                }
            } else if (reviewScreen?.classList.contains('active')) {
                saveReviewSession();
                console.log('📱 Mobile: Review state saved on back');
            }
        });
    }
    
    // Clear state when quiz completes
    const originalCompleteQuiz = completeQuiz;
    completeQuiz = function() {
        clearGameState();
        if (window.clearQuizState) window.clearQuizState();
        window.dispatchEvent(new Event('quizCompleted'));
        return originalCompleteQuiz.apply(this, arguments);
    };
    
    // Try to restore state on page load FIRST (before normal initialization)
    let quizRestored = false;
    setTimeout(async () => {
        // Restore any queued answer saves from previous session
        restoreAnswerSaveQueue();
        
        // First restore quiz state (violations, session key, etc.) from template
        if (typeof window.restoreQuizState === 'function') {
            const quizState = window.restoreQuizState();
            if (quizState) {
                console.log('✅ Quiz state restored (violations, session key)');
            }
        }
        
        // ALWAYS start at lobby screen first - NO AUTO-RESTORATION
        console.log('📋 Initializing quiz - FORCING lobby setup screen');
        console.log('🔒 All auto-restore features DISABLED - user must complete setup');
        
        // Clear any previous quiz sessions to force fresh setup
        clearGameState();
        if (window.clearQuizState) window.clearQuizState();
        
        // Show lobby at step 1
        showScreen('lobby');
        showStep(1);
        
        // Initialize lobby with current subject if available
        initializeCurrentSubject();
        if (currentSubject) {
            updateFolderList(currentSubject.id);
        }
        console.log('=== Final currentSubject state:', currentSubject, '===');
        console.log('=== Folders available:', allFolders.length, '===');
        
        // DO NOT AUTO-RESTORE - Users must explicitly go through setup
        // This prevents bypassing the setup process
        console.log('✅ Lobby initialized - user must complete 5 setup steps before quiz');
    }, 100);
    
    // ========================================
    // PERSISTENT INDICATOR FUNCTIONS
    // ========================================
    
    function showPersistentIndicator(message, type = 'info') {
        const indicator = document.createElement('div');
        indicator.className = 'persistent-save-indicator';
        indicator.style.cssText = `
            position: fixed;
            top: 80px;
            right: 20px;
            background: ${type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : type === 'warning' ? '#f59e0b' : '#3b82f6'};
            color: white;
            padding: 16px 24px;
            border-radius: 12px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
            z-index: 10000;
            font-weight: 600;
            font-size: 15px;
            display: flex;
            align-items: center;
            gap: 10px;
            animation: slideInRight 0.3s ease;
            max-width: 90%;
        `;
        
        indicator.innerHTML = `
            <span style="font-size: 20px;">${type === 'success' ? '✅' : type === 'error' ? '❌' : type === 'warning' ? '⚠️' : 'ℹ️'}</span>
            <span>${message}</span>
        `;
        
        document.body.appendChild(indicator);
        return indicator;
    }
    
    function updatePersistentIndicator(indicator, message, type = 'info') {
        if (!indicator) return;
        
        indicator.style.background = type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : type === 'warning' ? '#f59e0b' : '#3b82f6';
        indicator.innerHTML = `
            <span style="font-size: 20px;">${type === 'success' ? '✅' : type === 'error' ? '❌' : type === 'warning' ? '⚠️' : 'ℹ️'}</span>
            <span>${message}</span>
        `;
    }
    
    function closePersistentIndicator(indicator) {
        if (!indicator) return;
        
        indicator.style.animation = 'slideOutRight 0.3s ease';
        setTimeout(() => {
            if (indicator && indicator.parentElement) {
                indicator.remove();
            }
        }, 300);
    }
    
    // Add animation styles for indicators if not already present
    if (!document.getElementById('persistent-indicator-styles')) {
        const style = document.createElement('style');
        style.id = 'persistent-indicator-styles';
        style.textContent = `
            @keyframes slideInRight {
                from {
                    transform: translateX(100%);
                    opacity: 0;
                }
                to {
                    transform: translateX(0);
                    opacity: 1;
                }
            }
            @keyframes slideOutRight {
                from {
                    transform: translateX(0);
                    opacity: 1;
                }
                to {
                    transform: translateX(100%);
                    opacity: 0;
                }
            }
            @media (max-width: 768px) {
                .persistent-save-indicator {
                    top: 60px !important;
                    right: 10px !important;
                    left: 10px !important;
                    max-width: none !important;
                    font-size: 14px !important;
                }
            }
        `;
        document.head.appendChild(style);
    }
})();
}); // End of DOMContentLoaded