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

(function () {
    const root = document.getElementById('dino-game-root');
    if (!root) return;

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
    const subjectsApiUrl = cfg.subjectsApiUrl || '/api/dino-game/subjects/';
    const academicYear = cfg.academicYear || '2025-2026';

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
    
    // Initialize currentSubject from the active pill
    function updateFolderList(subjectId) {
        if (!folderListEl) return;
        
        // Filter folders for the selected subject
        const subjectFolders = allFolders.filter(f => String(f.subject_id) === String(subjectId));
        
        // Clear existing folder pills
        folderListEl.innerHTML = '';
        
        // Add folder pills
        subjectFolders.forEach(folder => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'dino-pill folder-pill';
            btn.setAttribute('data-folder-id', folder.id);
            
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
            folderListEl.appendChild(btn);
        });
        
        // Reset folder selection to "All Folders"
        if (folderGroupEl) {
            folderGroupEl.querySelectorAll('.folder-pill').forEach(b => b.classList.remove('active'));
            const allFoldersBtn = folderGroupEl.querySelector('[data-folder-id=""]');
            if (allFoldersBtn) allFoldersBtn.classList.add('active');
        }
        currentFolderId = '';
    }
    
    async function loadSubjectsBySemester(semester) {
        try {
            const response = await fetch(`${subjectsApiUrl}?academic_year=${encodeURIComponent(academicYear)}&semester=${encodeURIComponent(semester)}`);
            if (!response.ok) {
                console.error('Failed to load subjects');
                return;
            }
            
            const data = await response.json();
            subjectCategories = data.subjects || [];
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
                        btn.innerHTML = `${subject.name} (${subject.code}) <small class="ms-1 opacity-75">${subject.semester}</small>`;
                        subjectListEl.appendChild(btn);
                    });
                    
                    // Set current subject to first one
                    currentSubject = subjectCategories[0];
                    updateFolderList(currentSubject.id);
                } else {
                    subjectListEl.innerHTML = '<p class="text-muted small mb-0">No subjects available for this semester.</p>';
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
    let startTime = null;
    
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
        if (screens[name]) {
            screens[name].classList.add('active');
        }
    }

    function formatTime(seconds) {
        const m = Math.floor(seconds / 60);
        const s = Math.floor(seconds % 60);
        return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
    }

    function resetState() {
        playerState.score = 0;
        playerState.correct = 0;
        playerState.totalQuestions = 0;
        playerState.questionIndex = 0;
        playerState.answers = [];
        questionActive = false;
        currentQuestion = null;
        scoreEl.textContent = '0';
        questionCountEl.textContent = '0/' + MAX_QUESTIONS;
        timeEl.textContent = '00:00';
        if (quizPanelEl) quizPanelEl.style.display = 'block';
    }

    async function startGame() {
        resetState();
        await loadQuestions();
        
        if (questionBank.length === 0) {
            // Show custom notification modal
            showNoQuestionsNotification();
            return;
        }
        
        showScreen('game');
        startTime = Date.now();
        
        // Save initial quiz state
        if (typeof window.saveQuizState === 'function') {
            window.saveQuizState();
        }
        
        // Start timer update
        if (gameTimerId) clearInterval(gameTimerId);
        gameTimerId = setInterval(updateTimer, 1000);
        
        // Show first question
        beginQuestion();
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
        const elapsed = (Date.now() - startTime) / 1000;
        timeEl.textContent = formatTime(elapsed);
    }

    async function endGame() {
        if (gameTimerId) clearInterval(gameTimerId);
        if (quizTimerId) clearInterval(quizTimerId);
        
        // Clear quiz state when game ends
        if (typeof window.clearQuizState === 'function') {
            window.clearQuizState();
        }
        
        // If timer is disabled, go to review screen; otherwise go directly to results
        if (!timerEnabled) {
            showReviewScreen();
        } else {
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
                
                console.log('Timer enabled:', timerEnabled);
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
        playerState.totalQuestions += 1;
        playerState.questionIndex += 1;
        playerState.questionStartTime = Date.now();  // Track when question started
        questionCountEl.textContent = playerState.totalQuestions + '/' + MAX_QUESTIONS;
        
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
            playerState.score += 100;
        }
        scoreEl.textContent = playerState.score.toString();
        
        // Save answer to backend if timer is enabled
        if (timerEnabled) {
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
        
        // Store answer for review (only save to backend in review mode or when timer enabled)
        playerState.answers.push({
            question: currentQuestion,
            selectedOption: option,
            isCorrect: isCorrect,
            timeTaken: timeTaken
        });

        // Save answer to backend only if timer is enabled (immediate submission)
        if (timerEnabled) {
            saveAnswerToBackend(currentQuestion.id, isCorrect, playerState.score, timeTaken);
        }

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
                    playerState.score += 100;
                }

                scoreEl.textContent = playerState.score.toString();
                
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
        if (!reviewListEl) return;
        
        reviewListEl.innerHTML = '';
        
        // Show time taken
        if (reviewTimeEl) {
            reviewTimeEl.textContent = timeEl.textContent;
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
        // Calculate final score and correct answers
        playerState.score = 0;
        playerState.correct = 0;
        
        // Save all answers to backend
        for (const answer of playerState.answers) {
            if (answer.isCorrect) {
                playerState.correct += 1;
                playerState.score += 100;
            }
            
            // Save to backend
            await saveAnswerToBackend(
                answer.question.id,
                answer.isCorrect,
                playerState.score,
                answer.timeTaken
            );
        }
        
        // Update score display
        scoreEl.textContent = playerState.score.toString();
        
        // Clear saved review session since we're submitting
        await clearReviewSession();
        
        // Show results
        await buildResults();
        showScreen('results');
    }

    async function saveAnswerToBackend(questionId, isCorrect, score, timeTaken) {
        try {
            const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
            const response = await fetch(saveAnswerUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || ''
                },
                body: JSON.stringify({
                    question_id: questionId,
                    is_correct: isCorrect,
                    game_score: score,
                    time_taken: timeTaken
                })
            });
            
            if (!response.ok) {
                console.error('Failed to save answer:', await response.text());
            }
        } catch (error) {
            console.error('Error saving answer:', error);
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
        const perfItems = [
            `Total Questions: ${playerState.totalQuestions}`,
            `Correct Answers: ${playerState.correct}`,
            `Wrong Answers: ${playerState.totalQuestions - playerState.correct}`,
            `Accuracy: ${accuracy}%`,
            `Total Score: ${playerState.score}`,
            `Time Taken: ${timeEl.textContent}`,
        ];
        perfItems.forEach((txt) => {
            const li = document.createElement('li');
            li.textContent = txt;
            li.style.fontSize = '1.1rem';
            li.style.padding = '8px 0';
            performanceListEl.appendChild(li);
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
            
            if (!currentSubject) {
                console.log('currentSubject is null, attempting to re-initialize...');
                initializeCurrentSubject();
            }
            
            if (!currentSubject) {
                console.error('❌ Still no subject after re-initialization');
                alert('Please select a subject first!\n\nIf you already selected one, please refresh the page.');
                return;
            }
            
            console.log('✓ Starting quiz with subject:', currentSubject);
            startGame();
        });
    }

    if (resultsPlayAgainBtn) {
        resultsPlayAgainBtn.addEventListener('click', () => {
            showScreen('lobby');
        });
    }

    if (resultsNewSubjectBtn) {
        resultsNewSubjectBtn.addEventListener('click', () => {
            showScreen('lobby');
        });
    }
    
    if (reviewSubmitBtn) {
        reviewSubmitBtn.addEventListener('click', () => {
            submitReviewAnswers();
        });
    }
    
    if (reviewBackBtn) {
        reviewBackBtn.addEventListener('click', () => {
            showScreen('lobby');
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
    document.querySelectorAll('.step-next-btn').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            const step = parseInt(e.currentTarget.getAttribute('data-current-step'));
            
            // Validate step before moving forward
            if (step === 3) {
                // Check if subject is selected
                const selectedSubject = document.querySelector('.subject-pill.active');
                if (!selectedSubject) {
                    alert('Please select a subject first!');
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
    
    const GAME_STATE_KEY = 'dino_game_state_' + (window.DINO_GAME_CONFIG?.studentName || 'guest');
    
    // Detect if user is on mobile device
    function isMobileDevice() {
        return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent) ||
               (window.innerWidth <= 768);
    }
    
    // Show mobile-friendly save indicator
    function showSaveIndicator(message = '💾 Saved', type = 'success') {
        // Remove existing indicator
        const existing = document.getElementById('mobile-save-indicator');
        if (existing) existing.remove();
        
        const indicator = document.createElement('div');
        indicator.id = 'mobile-save-indicator';
        indicator.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: ${type === 'success' ? '#10b981' : '#ef4444'};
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
        
        // Auto-remove after 3 seconds
        setTimeout(() => {
            indicator.remove();
        }, 3000);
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
                localStorage.setItem('quiz_review_session_key', data.session_key);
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
                localStorage.setItem('quiz_session_key', data.session_key);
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
        const sessionKey = localStorage.getItem('quiz_review_session_key');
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
                    localStorage.removeItem('quiz_review_session_key');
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
            localStorage.removeItem('quiz_review_session_key');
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
        const sessionKey = localStorage.getItem('quiz_review_session_key');
        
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
                localStorage.removeItem('quiz_review_session_key');
                console.log('✅ Review session cleared successfully');
            }
        } catch (error) {
            console.error('Error clearing review session:', error);
        }
    }
    
    // Restore active quiz session from backend
    async function restoreQuizSession() {
        const sessionKey = localStorage.getItem('quiz_session_key');
        if (!sessionKey) {
            console.log('No saved quiz session found');
            return false;
        }
        
        try {
            const response = await fetch(`/api/dino-game/get-review-session/?session_key=${encodeURIComponent(sessionKey)}`);
            
            if (!response.ok) {
                if (response.status === 404 || response.status === 410) {
                    // Session not found or expired
                    localStorage.removeItem('quiz_session_key');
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
            questionCountEl.textContent = playerState.questionIndex + '/' + MAX_QUESTIONS;
            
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
        const sessionKey = localStorage.getItem('quiz_session_key');
        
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
                localStorage.removeItem('quiz_session_key');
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
            <div style="margin: 8px 0;"><strong>Progress:</strong> ${playerState.questionIndex}/${MAX_QUESTIONS} questions</div>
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
            
            // Check if state is recent (within 2 hours)
            const twoHours = 2 * 60 * 60 * 1000;
            if (Date.now() - state.timestamp > twoHours) {
                console.log('Game state expired');
                clearGameState();
                return false;
            }
            
            // Only restore if user was actively in game or review mode
            if (!state.activeScreen || (state.activeScreen !== 'game' && state.activeScreen !== 'review')) {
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
            questionCountEl.textContent = playerState.questionIndex + '/' + MAX_QUESTIONS;
            
            // Update timer display
            if (startTime) {
                const elapsed = Math.floor((Date.now() - startTime) / 1000);
                timeEl.textContent = formatTime(elapsed);
                
                // Restart the game timer interval
                if (gameTimerId) clearInterval(gameTimerId);
                gameTimerId = setInterval(updateTimer, 1000);
            }
            
            // IMPORTANT: Skip lobby and go directly to the active screen
            showScreen(state.activeScreen);
            
            // If in game screen, restore current question and continue
            if (state.activeScreen === 'game') {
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
                
                console.log('Game resumed at question', playerState.questionIndex + 1, 'of', MAX_QUESTIONS);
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
        // First restore quiz state (violations, session key, etc.) from template
        if (typeof window.restoreQuizState === 'function') {
            const quizState = window.restoreQuizState();
            if (quizState) {
                console.log('✅ Quiz state restored (violations, session key)');
            }
        }
        
        // Check for active quiz session first (highest priority)
        const activeQuizRestored = await restoreQuizSession();
        if (activeQuizRestored) {
            console.log('✅ Active quiz session restored - resuming quiz');
            // Show notification and offer to continue or start fresh
            showQuizRecoveryNotification();
            return;
        }
        
        // Then try to restore review session
        const reviewRestored = await restoreReviewSession();
        if (reviewRestored) {
            console.log('✅ Review session restored - you can continue reviewing your answers');
            return;
        }
        
        // Then try to restore game state from localStorage
        quizRestored = restoreGameState();
        if (quizRestored) {
            // Show success notification that quiz was restored
            console.log('✅ Quiz session restored from previous page - continuing from where you left off');
            
            // Don't initialize lobby if quiz was restored
            return;
        }
        
        // Only initialize lobby if no quiz was restored
        initializeCurrentSubject();
        if (currentSubject) {
            updateFolderList(currentSubject.id);
        }
        console.log('=== Final currentSubject state:', currentSubject, '===');
        console.log('=== Folders available:', allFolders.length, '===');
    }, 100);
})();