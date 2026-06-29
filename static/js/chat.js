// chat.js
document.addEventListener("DOMContentLoaded", () => {
    // Determine the current view
    const isChatView = !!document.getElementById("messages-container");
    const isDashboardView = !!document.getElementById("stat-conversations");

    // Initialize Theme
    initTheme();

    if (isChatView) {
        initChat();
    }
    if (isDashboardView) {
        initDashboard();
    }
});

// ==========================================
// Theme Management
// ==========================================
function initTheme() {
    const themeToggleBtn = document.getElementById("theme-toggle-btn");
    const themeIcon = document.getElementById("theme-icon");
    const currentTheme = localStorage.getItem("theme") || "light";

    // Set initial theme
    document.documentElement.setAttribute("data-theme", currentTheme);
    updateThemeIcon(currentTheme, themeIcon);

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener("click", () => {
            const theme = document.documentElement.getAttribute("data-theme");
            const newTheme = theme === "dark" ? "light" : "dark";
            document.documentElement.setAttribute("data-theme", newTheme);
            localStorage.setItem("theme", newTheme);
            updateThemeIcon(newTheme, themeIcon);
        });
    }
}

function updateThemeIcon(theme, iconEl) {
    if (!iconEl) return;
    if (theme === "dark") {
        iconEl.className = "fa-solid fa-sun text-yellow-400";
        const label = document.querySelector("#theme-toggle-btn span");
        if (label) label.textContent = "Light Mode";
    } else {
        iconEl.className = "fa-solid fa-moon text-muted";
        const label = document.querySelector("#theme-toggle-btn span");
        if (label) label.textContent = "Dark Mode";
    }
}

// ==========================================
// Chat Logic
// ==========================================
function initChat() {
    const messagesContainer = document.getElementById("messages-container");
    const messageInput = document.getElementById("message-input");
    const sendBtn = document.getElementById("send-btn");
    const newChatBtn = document.getElementById("new-chat-btn");
    const clearChatBtn = document.getElementById("clear-chat-btn");
    
    // Search elements
    const searchInput = document.getElementById("search-input");
    const searchOverlay = document.getElementById("search-overlay");
    const searchResultsList = document.getElementById("search-results-list");
    const closeSearchBtn = document.getElementById("close-search-btn");

    // Get or create session ID
    let sessionId = sessionStorage.getItem("session_id");
    if (!sessionId) {
        sessionId = "session_" + Math.random().toString(36).substring(2, 11);
        sessionStorage.setItem("session_id", sessionId);
    }

    // Scroll to bottom
    const scrollToBottom = () => {
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    };

    // Send Message
    async function sendMessage() {
        const text = messageInput.value.trim();
        if (!text) return;

        // Clear input
        messageInput.value = "";

        // Render User Message
        const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        appendUserMessage(text, timestamp);
        scrollToBottom();

        // Render Typing Indicator
        const typingEl = appendTypingIndicator();
        scrollToBottom();

        try {
            const response = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text, session_id: sessionId })
            });
            const data = await response.json();
            
            // Remove typing indicator
            typingEl.remove();

            if (response.ok) {
                appendBotMessage(data.reply, data.sentiment, data.confidence, timestamp);
            } else {
                appendBotMessage("Sorry, I encountered an error predicting that sentiment. 😞 Details: " + data.error, "Neutral", 0.0, timestamp);
            }
        } catch (err) {
            typingEl.remove();
            appendBotMessage("An error occurred while connecting to the endpoint. Please check if the server is running.", "Neutral", 0.0, timestamp);
        }
        scrollToBottom();
    }

    // Event Listeners
    sendBtn.addEventListener("click", sendMessage);
    messageInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") sendMessage();
    });

    newChatBtn.addEventListener("click", () => {
        // Create new ID and wipe UI
        sessionId = "session_" + Math.random().toString(36).substring(2, 11);
        sessionStorage.setItem("session_id", sessionId);
        
        // Reset container except welcome message
        messagesContainer.innerHTML = `
            <div class="message-row bot">
                <div class="avatar">AI</div>
                <div class="message-card">
                    <div class="bubble">
                        Hello! I'm your Sentiment Analysis Chatbot. 🤖 <br>
                        Type a message and I'll analyze its mood in real time and respond accordingly. Try sharing how you're feeling right now!
                    </div>
                    <div class="message-meta">
                        <span>System</span>
                        <span class="sentiment-badge neutral">
                            <i class="fa-solid fa-face-meh"></i> Neutral
                        </span>
                    </div>
                </div>
            </div>
        `;
    });

    clearChatBtn.addEventListener("click", async () => {
        if (confirm("Are you sure you want to clear your current conversation?")) {
            try {
                await fetch("/api/clear", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ session_id: sessionId })
                });
                newChatBtn.click();
            } catch (err) {
                console.error("Failed to clear chat log", err);
            }
        }
    });

    // Search History implementation
    if (searchInput) {
        searchInput.addEventListener("keydown", async (e) => {
            if (e.key === "Enter") {
                const query = searchInput.value.trim();
                if (!query) return;

                try {
                    const res = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
                    const data = await res.json();
                    
                    // Show search overlay
                    searchResultsList.innerHTML = "";
                    searchOverlay.style.display = "block";

                    if (data.length === 0) {
                        searchResultsList.innerHTML = `<p style="color:var(--text-secondary); text-align:center; padding: 20px;">No matching conversation history found.</p>`;
                    } else {
                        data.forEach(item => {
                            const dateStr = new Date(item.timestamp).toLocaleString();
                            const itemEl = document.createElement("div");
                            itemEl.className = `search-item`;
                            
                            const badgeClass = item.sentiment.toLowerCase();
                            const badgeIcon = item.sentiment === "Positive" ? "face-smile" : (item.sentiment === "Negative" ? "face-frown" : "face-meh");
                            
                            itemEl.innerHTML = `
                                <div class="meta">
                                    <span>Session: ${item.session_id} (${item.role.toUpperCase()}) - ${dateStr}</span>
                                    <span class="sentiment-badge ${badgeClass}">
                                        <i class="fa-solid fa-${badgeIcon}"></i> ${item.sentiment} (${item.confidence}%)
                                    </span>
                                </div>
                                <div style="font-size:14.5px; font-weight:500; color:var(--text-primary);">${escapeHtml(item.message)}</div>
                            `;
                            searchResultsList.appendChild(itemEl);
                        });
                    }
                } catch (err) {
                    console.error("Search failed", err);
                }
            }
        });
    }

    if (closeSearchBtn) {
        closeSearchBtn.addEventListener("click", () => {
            searchOverlay.style.display = "none";
            searchInput.value = "";
        });
    }

    // Helper functions for appending messages
    function appendUserMessage(text, timestamp) {
        const row = document.createElement("div");
        row.className = "message-row user";
        row.innerHTML = `
            <div class="avatar">ME</div>
            <div class="message-card">
                <div class="bubble">${escapeHtml(text)}</div>
                <div class="message-meta">
                    <span>${timestamp}</span>
                </div>
            </div>
        `;
        messagesContainer.appendChild(row);
    }

    function appendBotMessage(reply, sentiment, confidence, timestamp) {
        const row = document.createElement("div");
        row.className = "message-row bot";
        
        const badgeClass = sentiment.toLowerCase();
        const badgeIcon = sentiment === "Positive" ? "face-smile" : (sentiment === "Negative" ? "face-frown" : "face-meh");
        
        row.innerHTML = `
            <div class="avatar">AI</div>
            <div class="message-card">
                <div class="bubble">${escapeHtml(reply)}</div>
                <div class="message-meta">
                    <span>${timestamp}</span>
                    <span class="sentiment-badge ${badgeClass}">
                        <i class="fa-solid fa-${badgeIcon}"></i> ${sentiment} (${confidence}%)
                    </span>
                </div>
            </div>
        `;
        messagesContainer.appendChild(row);
    }

    function appendTypingIndicator() {
        const row = document.createElement("div");
        row.className = "message-row bot";
        row.innerHTML = `
            <div class="avatar">AI</div>
            <div class="message-card">
                <div class="bubble">
                    <div class="typing-indicator-container">
                        <span></span>
                        <span></span>
                        <span></span>
                    </div>
                </div>
            </div>
        `;
        messagesContainer.appendChild(row);
        return row;
    }
}

// ==========================================
// Dashboard Logic
// ==========================================
function initDashboard() {
    let sentimentChart = null;

    // Load metrics
    loadAnalyticsData();

    // Setup drag-and-drop CSV upload
    initCSVUpload();

    async function loadAnalyticsData() {
        try {
            const response = await fetch("/api/analytics");
            const data = await response.json();

            // Load counts
            document.getElementById("stat-conversations").textContent = data.total_conversations;
            document.getElementById("stat-messages").textContent = data.total_messages;
            document.getElementById("stat-positive").textContent = data.sentiment_distribution.Positive;
            document.getElementById("stat-negative").textContent = data.sentiment_distribution.Negative;

            // Load Charts
            const dist = data.sentiment_distribution;
            renderSentimentChart(dist.Positive, dist.Neutral, dist.Negative);

            // Load Top Words
            renderWordLists(data.frequent_words);

            // Load Comparison Table
            renderComparisonTable(data.model_comparison);

        } catch (err) {
            console.error("Failed to load analytics dashboard data", err);
        }
    }

    function renderSentimentChart(pos, neu, neg) {
        const ctx = document.getElementById("sentimentChart");
        if (!ctx) return;

        // Destroy previous chart if exists
        if (sentimentChart) {
            sentimentChart.destroy();
        }

        const isDark = document.documentElement.getAttribute("data-theme") === "dark";
        const gridColor = isDark ? "#2d3748" : "#e2e8f0";
        const labelColor = isDark ? "#f9fafb" : "#0f172a";

        // Doughnut Chart represents sentiment visually
        sentimentChart = new Chart(ctx, {
            type: "doughnut",
            data: {
                labels: ["Positive 😊", "Neutral 😐", "Negative 😞"],
                datasets: [{
                    data: [pos, neu, neg],
                    backgroundColor: [
                        "#10b981",  // Green
                        "#3b82f6",  // Blue
                        "#ef4444"   // Red
                    ],
                    borderWidth: 2,
                    borderColor: isDark ? "#1f2937" : "#ffffff"
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "bottom",
                        labels: {
                            color: labelColor,
                            font: {
                                family: "'Plus Jakarta Sans', sans-serif",
                                size: 12
                            }
                        }
                    }
                },
                cutout: "60%"
            }
        });
    }

    function renderWordLists(freqWords) {
        const posContainer = document.getElementById("pos-words-container");
        const negContainer = document.getElementById("neg-words-container");

        const makeTags = (words, container) => {
            if (!container) return;
            container.innerHTML = "";
            if (!words || words.length === 0) {
                container.innerHTML = `<span style="font-size:12px; color:var(--text-muted);">Not enough data yet.</span>`;
                return;
            }
            words.forEach(item => {
                const tagEl = document.createElement("span");
                tagEl.className = "word-tag";
                tagEl.innerHTML = `${escapeHtml(item.word)} <span>(${item.count})</span>`;
                container.appendChild(tagEl);
            });
        };

        makeTags(freqWords.Positive, posContainer);
        makeTags(freqWords.Negative, negContainer);
    }

    function renderComparisonTable(comparisonData) {
        const tbody = document.getElementById("comparison-tbody");
        if (!tbody || !comparisonData || !comparisonData.metrics) return;

        tbody.innerHTML = "";
        
        const bestModelName = comparisonData.best_model;
        const metrics = comparisonData.metrics;

        Object.keys(metrics).forEach(modelName => {
            const m = metrics[modelName];
            const isBest = modelName === bestModelName;
            
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td style="font-weight:600; display:flex; align-items:center;">
                    ${modelName}
                    ${isBest ? `<span class="best-badge"><i class="fa-solid fa-crown"></i> Best</span>` : ""}
                </td>
                <td>${(m.accuracy * 100).toFixed(2)}%</td>
                <td>${(m.precision * 100).toFixed(2)}%</td>
                <td>${(m.recall * 100).toFixed(2)}%</td>
                <td>${(m.f1_score * 100).toFixed(2)}%</td>
            `;
            tbody.appendChild(tr);
        });
    }

    function initCSVUpload() {
        const dropZone = document.getElementById("drop-zone");
        const fileInput = document.getElementById("csv-file-input");
        const uploadActions = document.getElementById("upload-actions");
        const analyzeBtn = document.getElementById("analyze-csv-btn");
        const cancelBtn = document.getElementById("cancel-upload-btn");
        const loadingContainer = document.getElementById("csv-loading");
        const previewCard = document.getElementById("csv-preview-card");
        const previewTable = document.getElementById("csv-preview-table");

        let selectedFile = null;

        // Custom action for click on drop area
        dropZone.addEventListener("click", () => fileInput.click());

        dropZone.addEventListener("dragover", (e) => {
            e.preventDefault();
            dropZone.classList.add("dragover");
        });

        dropZone.addEventListener("dragleave", () => {
            dropZone.classList.remove("dragover");
        });

        dropZone.addEventListener("drop", (e) => {
            e.preventDefault();
            dropZone.classList.remove("dragover");
            const files = e.dataTransfer.files;
            if (files.length > 0 && files[0].name.endsWith(".csv")) {
                handleFileSelect(files[0]);
            } else {
                alert("Please drop a valid .csv file.");
            }
        });

        fileInput.addEventListener("change", (e) => {
            if (e.target.files.length > 0) {
                handleFileSelect(e.target.files[0]);
            }
        });

        function handleFileSelect(file) {
            selectedFile = file;
            dropZone.querySelector(".drop-zone-text").textContent = `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
            uploadActions.classList.remove("hidden");
            previewCard.style.display = "none";
        }

        cancelBtn.addEventListener("click", () => {
            resetUploadUI();
        });

        function resetUploadUI() {
            selectedFile = null;
            fileInput.value = "";
            dropZone.querySelector(".drop-zone-text").textContent = "Drag CSV file here or click to browse";
            uploadActions.classList.add("hidden");
            loadingContainer.classList.add("hidden");
        }

        analyzeBtn.addEventListener("click", async () => {
            if (!selectedFile) return;

            const formData = new FormData();
            formData.append("file", selectedFile);

            uploadActions.classList.add("hidden");
            loadingContainer.classList.remove("hidden");

            try {
                const response = await fetch("/api/upload", {
                    method: "POST",
                    body: formData
                });
                const data = await response.json();
                
                loadingContainer.classList.add("hidden");

                if (response.ok) {
                    alert(`Analyzed ${data.total} rows! Prediction results ready.`);
                    
                    // Display preview table
                    renderUploadedCSVPreview(data.preview);
                    
                    // Reload dashboard statistics to show new batch numbers!
                    loadAnalyticsData();
                    
                    // Update wordcloud urls to bust cache (just in case they were regenerated)
                    const posCloud = document.getElementById("wordcloud-pos");
                    const negCloud = document.getElementById("wordcloud-neg");
                    if (posCloud) posCloud.src = "/static/images/wordcloud_positive.png?t=" + new Date().getTime();
                    if (negCloud) negCloud.src = "/static/images/wordcloud_negative.png?t=" + new Date().getTime();
                    
                } else {
                    alert("Error: " + data.error);
                    uploadActions.classList.remove("hidden");
                }
            } catch (err) {
                loadingContainer.classList.add("hidden");
                uploadActions.classList.remove("hidden");
                alert("Failed to analyze CSV. Server error occurred.");
            }
        });

        function renderUploadedCSVPreview(previewData) {
            if (!previewData || previewData.length === 0) return;

            const thead = previewTable.querySelector("thead");
            const tbody = previewTable.querySelector("tbody");

            thead.innerHTML = "";
            tbody.innerHTML = "";

            // Get headers from first row keys
            const keys = Object.keys(previewData[0]);
            
            // Generate headers
            const headerRow = document.createElement("tr");
            keys.forEach(key => {
                const th = document.createElement("th");
                th.textContent = key;
                headerRow.appendChild(th);
            });
            thead.appendChild(headerRow);

            // Generate rows
            previewData.forEach(row => {
                const tr = document.createElement("tr");
                keys.forEach(key => {
                    const td = document.createElement("td");
                    let val = row[key];
                    
                    // Format sentiment column beautifully
                    if (key === 'Predicted_Sentiment') {
                        const icon = val === "Positive" ? "face-smile" : (val === "Negative" ? "face-frown" : "face-meh");
                        td.innerHTML = `<span class="sentiment-badge ${val.toLowerCase()}"><i class="fa-solid fa-${icon}"></i> ${val}</span>`;
                    } else if (key === 'Confidence_Percent') {
                        td.textContent = `${val}%`;
                    } else {
                        // Truncate long tweets for preview
                        if (typeof val === 'string' && val.length > 120) {
                            val = val.substring(0, 120) + "...";
                        }
                        td.textContent = val;
                    }
                    tr.appendChild(td);
                });
                tbody.appendChild(tr);
            });

            // Show table card
            previewCard.style.display = "block";
            
            // Scroll to preview card
            previewCard.scrollIntoView({ behavior: 'smooth' });
        }
    }
}

// Helper: Escape HTML
function escapeHtml(unsafe) {
    return unsafe
         .replace(/&/g, "&amp;")
         .replace(/</g, "&lt;")
         .replace(/>/g, "&gt;")
         .replace(/"/g, "&quot;")
         .replace(/'/g, "&#039;");
}
