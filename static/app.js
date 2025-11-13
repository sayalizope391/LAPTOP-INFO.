class TechSpecsApp {
  constructor() {
    this.isListening = false;
    this.recognition = null;
    this.pipelineStatus = "idle";
    this.laptopData = null;
    this.init();
  }

  init() {
    this.bindEvents();
    this.initSpeechRecognition();
    this.startStatusPolling();
    this.checkInitialData();
  }

  bindEvents() {
    // AI Panel Toggle
    document.getElementById("aiToggle").addEventListener("click", () => {
      document.getElementById("aiPanel").classList.toggle("active");
    });

    // Pipeline Control
    document.getElementById("startPipeline").addEventListener("click", () => {
      this.startPipeline();
    });

    // Assistant Control
    document
      .getElementById("startAssistantBtn")
      .addEventListener("click", () => {
        this.startAssistant();
      });

    // Refresh Data
    document.getElementById("refreshDataBtn").addEventListener("click", () => {
      this.refreshData();
    });

    // Voice Recognition
    document.getElementById("aiMicrophone").addEventListener("click", () => {
      this.toggleVoiceRecognition();
    });

    // Close AI panel when clicking outside
    document.addEventListener("click", (e) => {
      const aiPanel = document.getElementById("aiPanel");
      const aiToggle = document.getElementById("aiToggle");
      if (
        aiPanel.classList.contains("active") &&
        !aiPanel.contains(e.target) &&
        !aiToggle.contains(e.target)
      ) {
        aiPanel.classList.remove("active");
      }
    });
  }

  async checkInitialData() {
    try {
      const response = await fetch("/api/status");
      const status = await response.json();

      if (status.laptop_data) {
        this.laptopData = status.laptop_data;
        this.updateDashboard(status.laptop_data);
        this.updateAssistantMessage(true);
      }

      // Load conversation history
      if (status.conversation_history) {
        this.loadConversationHistory(status.conversation_history);
      }
    } catch (error) {
      console.error("Error checking initial data:", error);
    }
  }

  initSpeechRecognition() {
    if ("webkitSpeechRecognition" in window || "SpeechRecognition" in window) {
      const SpeechRecognition =
        window.SpeechRecognition || window.webkitSpeechRecognition;
      this.recognition = new SpeechRecognition();
      this.recognition.continuous = false;
      this.recognition.interimResults = true;
      this.recognition.lang = "en-US";

      this.recognition.onstart = () => {
        this.isListening = true;
        document.getElementById("aiMicrophone").classList.add("active");
        document.getElementById("aiCaptions").classList.add("active");
        document.getElementById("aiCaptions").textContent =
          "Listening... Speak now";
        this.showMessage("Voice recognition started", "success");
      };

      this.recognition.onresult = (event) => {
        let transcript = "";
        for (let i = event.resultIndex; i < event.results.length; i++) {
          transcript += event.results[i][0].transcript;
        }
        document.getElementById("aiCaptions").textContent =
          transcript || "Listening...";

        // Process final results
        for (let i = event.resultIndex; i < event.results.length; i++) {
          if (event.results[i].isFinal) {
            const finalTranscript = event.results[i][0].transcript;
            this.processVoiceCommand(finalTranscript);
          }
        }
      };

      this.recognition.onerror = (event) => {
        console.error("Speech error:", event.error);
        let errorMessage = "Speech recognition error";

        switch (event.error) {
          case "not-allowed":
            errorMessage =
              "Microphone access denied. Please allow microphone permissions.";
            break;
          case "audio-capture":
            errorMessage =
              "No microphone found. Please check your audio devices.";
            break;
          case "network":
            errorMessage = "Network error occurred during speech recognition.";
            break;
          default:
            errorMessage = `Error: ${event.error}`;
        }

        this.showMessage(errorMessage, "error");
        this.resetMicrophone();
      };

      this.recognition.onend = () => {
        this.resetMicrophone();
      };
    } else {
      this.showMessage(
        "Speech recognition not supported in your browser. Try Chrome or Edge.",
        "error"
      );
      document.getElementById("aiMicrophone").style.opacity = "0.5";
      document.getElementById("aiMicrophone").style.cursor = "not-allowed";
    }
  }

  async startPipeline() {
    const button = document.getElementById("startPipeline");
    const originalText = button.innerHTML;

    button.disabled = true;
    button.innerHTML = `
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 4V1L8 5l4 4V6c3.31 0 6 2.69 6 6 0 1.01-.25 1.97-.7 2.8l1.46 1.46C19.54 15.03 20 13.57 20 12c0-4.42-3.58-8-8-8zm0 14c-3.31 0-6-2.69-6-6 0-1.01.25-1.97.7-2.8L5.24 7.74C4.46 8.97 4 10.43 4 12c0 4.42 3.58 8 8 8v3l4-4-4-4v3z"/>
            </svg>
            Starting Detection...
        `;

    try {
      const response = await fetch("/api/start-pipeline", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      });

      const result = await response.json();

      if (result.success) {
        this.showMessage(
          "Detection pipeline started successfully! Look at your camera for 3 seconds.",
          "success"
        );
        this.addConversationMessage(
          "system",
          "Laptop detection pipeline started. Please look at your camera..."
        );
      } else {
        this.showMessage(result.message, "error");
        this.addConversationMessage("error", result.message);
      }
    } catch (error) {
      console.error("Error starting pipeline:", error);
      this.showMessage(
        "Failed to start pipeline. Check console for details.",
        "error"
      );
      this.addConversationMessage(
        "error",
        "Failed to start detection pipeline."
      );
    } finally {
      // Button will be re-enabled by status polling
    }
  }

  async startAssistant() {
    const button = document.getElementById("startAssistantBtn");
    const originalText = button.innerHTML;

    button.disabled = true;
    button.innerHTML = `
            <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 4V1L8 5l4 4V6c3.31 0 6 2.69 6 6 0 1.01-.25 1.97-.7 2.8l1.46 1.46C19.54 15.03 20 13.57 20 12c0-4.42-3.58-8-8-8zm0 14c-3.31 0-6-2.69-6-6 0-1.01.25-1.97.7-2.8L5.24 7.74C4.46 8.97 4 10.43 4 12c0 4.42 3.58 8 8 8v3l4-4-4-4v3z"/>
            </svg>
            Starting...
        `;

    try {
      const response = await fetch("/api/start-assistant", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      });

      const result = await response.json();

      if (result.success) {
        this.showMessage(
          "Voice assistant started! You can now ask questions.",
          "success"
        );
        this.updateAssistantMessage(true);
        this.addConversationMessage(
          "system",
          "Voice assistant activated. You can now ask questions about your laptop."
        );
      } else {
        this.showMessage(result.message, "error");
        this.addConversationMessage("error", result.message);
      }
    } catch (error) {
      console.error("Error starting assistant:", error);
      this.showMessage(
        "Failed to start assistant. Make sure detection is complete.",
        "error"
      );
      this.addConversationMessage("error", "Failed to start voice assistant.");
    } finally {
      button.disabled = false;
      button.innerHTML = originalText;
    }
  }

  async refreshData() {
    try {
      const response = await fetch("/api/laptop-data");
      const data = await response.json();

      if (data.error) {
        this.showMessage(data.error, "error");
      } else {
        this.laptopData = data;
        this.updateDashboard(data);
        this.showMessage("Data refreshed successfully!", "success");
        this.addConversationMessage("system", "Laptop data refreshed.");
      }
    } catch (error) {
      console.error("Error refreshing data:", error);
      this.showMessage("Failed to refresh data", "error");
    }
  }

  toggleVoiceRecognition() {
    if (!this.recognition) {
      this.showMessage("Speech recognition not available", "error");
      return;
    }

    if (!this.laptopData) {
      this.showMessage(
        "Please run detection first to get laptop data",
        "error"
      );
      this.addConversationMessage(
        "system",
        "No laptop data available. Please run detection first."
      );
      return;
    }

    if (this.isListening) {
      this.recognition.stop();
    } else {
      try {
        this.recognition.start();
      } catch (error) {
        console.error("Error starting recognition:", error);
        this.showMessage("Error starting voice recognition", "error");
      }
    }
  }

  resetMicrophone() {
    this.isListening = false;
    document.getElementById("aiMicrophone").classList.remove("active");
    document.getElementById("aiCaptions").classList.remove("active");

    // Reset caption after a delay
    setTimeout(() => {
      if (!this.isListening) {
        document.getElementById("aiCaptions").textContent = this.laptopData
          ? "Click the microphone to ask questions"
          : "Start detection first, then ask questions";
      }
    }, 2000);
  }

  async processVoiceCommand(command) {
    if (!command.trim()) return;

    // Add user message to conversation
    this.addConversationMessage("user", command);

    try {
      const response = await fetch("/api/voice-command", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ command: command }),
      });

      const result = await response.json();

      // Add assistant response to conversation
      this.addConversationMessage("assistant", result.response);

      // Update captions with the response
      document.getElementById("aiCaptions").textContent = result.response;
      document.getElementById("aiCaptions").classList.add("active");

      // Reset captions after delay
      setTimeout(() => {
        if (!this.isListening) {
          document.getElementById("aiCaptions").classList.remove("active");
          document.getElementById("aiCaptions").textContent =
            "Click the microphone to ask more questions";
        }
      }, 5000);
    } catch (error) {
      console.error("Error processing voice command:", error);
      const errorMessage =
        "Sorry, I encountered an error processing your request.";
      this.addConversationMessage("assistant", errorMessage);
      this.showMessage("Error processing voice command", "error");
    }
  }

  addConversationMessage(type, message) {
    const history = document.getElementById("conversationHistory");
    const messageDiv = document.createElement("div");
    messageDiv.className = `conversation-message ${type}`;

    const timestamp = new Date().toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });

    messageDiv.innerHTML = `
            <div class="message-bubble ${type}">
                <div class="message-content">${this.escapeHtml(message)}</div>
                <div class="message-time">${timestamp}</div>
            </div>
        `;

    history.appendChild(messageDiv);
    history.scrollTop = history.scrollHeight;

    // Auto-expand conversation history
    if (history.children.length > 10) {
      history.style.maxHeight = "300px";
    }
  }

  loadConversationHistory(history) {
    const container = document.getElementById("conversationHistory");
    container.innerHTML = "";

    history.forEach((msg) => {
      this.addConversationMessage(msg.type, msg.message);
    });
  }

  escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }

  updateAssistantMessage(hasData = false) {
    const welcomeMessage = document.getElementById("aiWelcomeMessage");
    const captions = document.getElementById("aiCaptions");

    if (hasData && this.laptopData) {
      const model = this.laptopData.laptop_model || "your laptop";
      welcomeMessage.textContent = `Hello! I can help you explore the specifications of your ${model}. What would you like to know?`;
      captions.textContent =
        "Click the microphone to ask questions about your laptop";
    } else {
      welcomeMessage.textContent =
        "Hi! I'm your TechSpecs AI assistant. Start the detection pipeline to get your laptop specifications, then I can help answer your questions.";
      captions.textContent =
        "Start the detection pipeline first, then ask questions";
    }
  }

  showMessage(message, type = "info") {
    // Remove existing toasts
    document.querySelectorAll(".toast").forEach((toast) => toast.remove());

    // Create new toast
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    document.body.appendChild(toast);

    // Auto remove after 4 seconds
    setTimeout(() => {
      if (toast.parentNode) {
        toast.remove();
      }
    }, 4000);
  }

  updateDashboard(data) {
    const container = document.getElementById("specs-container");

    if (!data || !data.specifications) {
      container.innerHTML = `
                <div class="spec-card glass placeholder">
                    <h3><span class="spec-icon">💻</span>No Data Available</h3>
                    <p>Start the detection pipeline to see your laptop specifications</p>
                </div>
            `;
      return;
    }

    container.innerHTML = "";

    // Model Card
    const modelCard = document.createElement("div");
    modelCard.className = "spec-card glass";
    modelCard.innerHTML = `
            <h3><span class="spec-icon">💻</span>${
              data.laptop_model || "Unknown Model"
            }</h3>
            <div class="spec-item">
                <span class="spec-label">Last Updated</span>
                <span class="spec-value">${
                  data.research_timestamp || "Just now"
                }</span>
            </div>
            <div class="spec-item">
                <span class="spec-label">Detection Status</span>
                <span class="spec-value">Completed Successfully</span>
            </div>
        `;
    container.appendChild(modelCard);

    // Core Specifications Card
    const specsCard = document.createElement("div");
    specsCard.className = "spec-card glass";
    specsCard.innerHTML =
      '<h3><span class="spec-icon">⚡</span>Core Specifications</h3>';

    const coreSpecs = ["cpu", "gpu", "ram", "storage", "screen"];
    coreSpecs.forEach((key) => {
      if (data.specifications[key]) {
        const specItem = document.createElement("div");
        specItem.className = "spec-item";
        specItem.innerHTML = `
                    <span class="spec-label">${this.formatLabel(key)}</span>
                    <span class="spec-value">${data.specifications[key]}</span>
                `;
        specsCard.appendChild(specItem);
      }
    });
    container.appendChild(specsCard);

    // Additional Details Card
    const detailsCard = document.createElement("div");
    detailsCard.className = "spec-card glass";
    detailsCard.innerHTML =
      '<h3><span class="spec-icon">🔧</span>Additional Details</h3>';

    Object.entries(data.specifications).forEach(([key, value]) => {
      if (!coreSpecs.includes(key) && value) {
        const specItem = document.createElement("div");
        specItem.className = "spec-item";
        specItem.innerHTML = `
                    <span class="spec-label">${this.formatLabel(key)}</span>
                    <span class="spec-value">${value}</span>
                `;
        detailsCard.appendChild(specItem);
      }
    });
    container.appendChild(detailsCard);

    // Update assistant message
    this.updateAssistantMessage(true);
  }

  formatLabel(label) {
    const labelMap = {
      cpu: "Processor",
      gpu: "Graphics",
      ram: "Memory",
      storage: "Storage",
      screen: "Display",
      uses_type: "Use Type",
      battery: "Battery",
      weight: "Weight",
      price: "Price Range",
      release_year: "Release Year",
      operating_system: "Operating System",
      connectivity: "Connectivity",
    };

    return (
      labelMap[label] ||
      label
        .split("_")
        .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
        .join(" ")
    );
  }

  async checkStatus() {
    try {
      const response = await fetch("/api/status");
      const status = await response.json();

      this.updateStatusDisplay(status);

      if (
        status.laptop_data &&
        JSON.stringify(status.laptop_data) !== JSON.stringify(this.laptopData)
      ) {
        this.laptopData = status.laptop_data;
        this.updateDashboard(status.laptop_data);
      }

      // Update conversation history
      if (status.conversation_history) {
        // Only update if there are new messages
        const currentHistory = Array.from(
          document.getElementById("conversationHistory").children
        );
        if (status.conversation_history.length > currentHistory.length) {
          this.loadConversationHistory(status.conversation_history);
        }
      }
    } catch (error) {
      console.error("Error checking status:", error);
    }
  }

  updateStatusDisplay(status) {
    const statusElement = document.getElementById("pipelineStatus");
    const liveStatus = document.getElementById("liveStatus");
    const liveStatusBadge = document.getElementById("liveStatusBadge");
    const startButton = document.getElementById("startPipeline");

    if (status.is_running) {
      statusElement.innerHTML =
        '<div class="status-dot running"></div><span>Running</span>';
      liveStatus.textContent = `Processing: ${status.current_stage}`;
      liveStatusBadge.style.background = "rgba(245, 158, 11, 0.1)";
      liveStatusBadge.style.borderColor = "rgba(245, 158, 11, 0.3)";
      startButton.disabled = true;
    } else if (status.laptop_data) {
      statusElement.innerHTML =
        '<div class="status-dot"></div><span>Ready</span>';
      liveStatus.textContent = "Detection Complete";
      liveStatusBadge.style.background = "rgba(34, 197, 94, 0.1)";
      liveStatusBadge.style.borderColor = "rgba(34, 197, 94, 0.3)";
      startButton.disabled = false;
      startButton.innerHTML =
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg> Run Again';
    } else {
      statusElement.innerHTML =
        '<div class="status-dot"></div><span>Ready</span>';
      liveStatus.textContent = "Ready for Detection";
      liveStatusBadge.style.background = "rgba(99, 102, 241, 0.1)";
      liveStatusBadge.style.borderColor = "rgba(99, 102, 241, 0.3)";
      startButton.disabled = false;
      startButton.innerHTML =
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg> Start Detection';
    }
  }

  startStatusPolling() {
    // Check immediately
    this.checkStatus();

    // Then check every 2 seconds
    setInterval(() => {
      this.checkStatus();
    }, 2000);
  }
}

// Initialize the application when DOM is loaded
document.addEventListener("DOMContentLoaded", () => {
  window.techSpecsApp = new TechSpecsApp();
  console.log("TechSpecs Pro Dashboard initialized");
});
