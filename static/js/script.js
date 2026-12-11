
let currentQuestion = 0;
let currentLanguage = "id";
let userAnswers = { ...savedAnswers };

let timeLeft = Math.max(0, Number(remainingSeconds) || 0);
let timerInterval = null;
let isFinishing = false;

const pendingSaves = {};

// DISPLAY QUESTION
function showQuestion(index) {
    currentQuestion = index;

    const question = questions[index];

    // Tampilkan soal sesuai bahasa
    document.querySelector(".quiz-question").textContent =
        question.question[currentLanguage];

    const optionsContainer = document.querySelector(".quiz-options");
    optionsContainer.innerHTML = "";

    // Tampilkan pilihan sesuai urutan yang sudah diacak
    question.option_order.forEach((originalIndex, displayIndex) => {
        const option = question.options[currentLanguage][originalIndex];

        const button = document.createElement("button");

        button.type = "button";
        button.className = "quiz-option";
        button.textContent =
            `${["A", "B", "C", "D"][displayIndex]}. ${option}`;

        // Tandai jawaban yang sudah dipilih
        if (Number(userAnswers[index]) === originalIndex) {
            button.classList.add("selected");
        }

        // Simpan jawaban ketika diklik
        button.addEventListener("click", function () {
            userAnswers[index] = originalIndex;

            document.querySelectorAll(".quiz-option").forEach(item => {
                item.classList.remove("selected");
            });

            button.classList.add("selected");

            // Simpan jawaban ke database
            const previousSave = pendingSaves[index] || Promise.resolve();

            pendingSaves[index] = previousSave
                .catch(error => {
                    console.error("Previous save error:", error);
                })
                .then(() => {
                    return fetch(`/save-answer/${quizId}`, {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({
                            question_index: index,
                            answer: originalIndex
                        })
                    });
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error("Failed to save answer.");
                    }

                    return response.json();
                })
                .then(data => {
                    if (!data.success) {
                        console.error(data.message);
                    }
                })
                .catch(error => {
                    console.error("Error saving answer:", error);
                });
        });

        optionsContainer.appendChild(button);
    });

    // Update nomor soal
    document.querySelector(".quiz-progress span").textContent =
        `Question ${index + 1} of ${questions.length}`;

    // Update progress bar
    document.querySelector(".progress-fill").style.width =
        `${((index + 1) / questions.length) * 100}%`;

    // Update tombol Previous
    document.querySelector(".previous-question-btn").disabled =
        index === 0;

    // Update tombol Next
    document.querySelector(".next-question-btn").textContent =
        index === questions.length - 1
            ? "Finish Quiz"
            : "Next Question →";
}

// LANGUAGE TOGGLE
function changeLanguage(language) {
    currentLanguage = language;

    document.getElementById("language-id").classList.toggle(
        "active",
        language === "id"
    );

    document.getElementById("language-en").classList.toggle(
        "active",
        language === "en"
    );

    showQuestion(currentQuestion);
}

document.getElementById("language-id").addEventListener("click", function () {
    changeLanguage("id");
});

document.getElementById("language-en").addEventListener("click", function () {
    changeLanguage("en");
});

// TIMER
function updateTimer() {
    const minutes = Math.floor(timeLeft / 60);
    const seconds = timeLeft % 60;

    document.getElementById("timer").textContent =
        `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

function startTimer() {
    updateTimer();

    if (timeLeft <= 0) {
        finishQuiz();
        return;
    }

    timerInterval = setInterval(function () {
        timeLeft--;

        updateTimer();

        if (timeLeft <= 0) {
            clearInterval(timerInterval);
            finishQuiz();
        }
    }, 1000);
}

// NEXT QUESTION
function nextQuestion() {
    if (isFinishing) return;

    if (currentQuestion < questions.length - 1) {
        showQuestion(currentQuestion + 1);
    } else {
        const unanswered =
            questions.length - Object.keys(userAnswers).length;

        if (unanswered > 0) {
            const confirmFinish = confirm(
                `You still have ${unanswered} unanswered questions. Are you sure you want to finish the quiz?`
            );

            if (!confirmFinish) {
                return;
            }
        }

        finishQuiz();
    }
}

// FINISH QUIZ
async function finishQuiz() {
    if (isFinishing) return;

    isFinishing = true;

    if (timerInterval !== null) {
        clearInterval(timerInterval);
    }

    // Tunggu semua jawaban selesai disimpan
    await Promise.all(
        Object.values(pendingSaves)
    );

    try {
        const response = await fetch(`/finish-quiz/${quizId}`, {
            method: "POST"
        });

        if (!response.ok) {
            throw new Error("Failed to finish quiz.");
        }

        const html = await response.text();

        document.open();
        document.write(html);
        document.close();

    } catch (error) {
        console.error("Error finishing quiz:", error);
        alert("Something went wrong. Please try again.");
        isFinishing = false;
    }
}

// PREVIOUS QUESTION
function previousQuestion() {
    if (currentQuestion > 0 && !isFinishing) {
        showQuestion(currentQuestion - 1);
    }
}

// DISPLAY FIRST QUESTION
showQuestion(0);

// START COUNTDOWN
startTimer();
