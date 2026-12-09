const LOCAL_API_URL = "http://127.0.0.1:8000";
const API_BASE_URL = window.location.protocol === "file:" ||
    window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1"
    ? LOCAL_API_URL
    : window.location.origin;
const MAX_CHARS = 500;
const DRAFT_STORAGE_KEY = "ttsInputDraft";

let currentAudioUrl = "";
let voiceCatalog = {};
let voicesLoaded = false;

// DOM Elements
const ttsInput = document.getElementById("ttsInput");
const wordCountEl = document.getElementById("wordCount");
const charCountEl = document.getElementById("charCount");
const charCountWrapper = document.getElementById("charCountWrapper");
const clearBtn = document.getElementById("clearBtn");
const languageSelect = document.getElementById("languageSelect");
const voiceSelect = document.getElementById("voiceSelect");
const generateBtn = document.getElementById("generateBtn");
const generateBtnText = document.getElementById("generateBtnText");
const generateSpinner = document.getElementById("generateSpinner");
const errorBox = document.getElementById("errorBox");
const errorText = document.getElementById("errorText");
const closeErrorBtn = document.getElementById("closeErrorBtn");
const outputSection = document.getElementById("outputSection");
const selectedMeta = document.getElementById("selectedMeta");
const audioPlayer = document.getElementById("audioPlayer");
const downloadBtn = document.getElementById("downloadBtn");

// Sirf control characters hatata hai, normal text aur scripts ko touch nahi karta
function sanitizeText(rawText) {
    return rawText.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "");
}

function updateCounts() {
    const raw = ttsInput.value;
    const charLen = raw.length;
    const words = raw.trim() ? raw.trim().split(/\s+/).length : 0;

    charCountEl.textContent = charLen;
    wordCountEl.textContent = words;

    const isOverLimit = charLen > MAX_CHARS;
    charCountWrapper.classList.toggle("text-rose-700", isOverLimit);
    charCountWrapper.classList.toggle("font-semibold", isOverLimit);
    charCountWrapper.classList.toggle("text-slate-900", !isOverLimit);
    charCountEl.classList.toggle("text-rose-700", isOverLimit);
    charCountEl.classList.toggle("text-slate-950", !isOverLimit);
}

function populateVoices(langCode) {
    voiceSelect.innerHTML = "";
    const voices = voiceCatalog[langCode]?.voices || [];
    voices.forEach((voice) => {
        const option = document.createElement("option");
        option.value = voice.id;
        option.textContent = voice.name;
        voiceSelect.appendChild(option);
    });
}

async function loadVoicesFromBackend() {
    generateBtn.disabled = true;
    try {
        const response = await fetch(`${API_BASE_URL}/api/voices`);
        const data = await readResponseJson(response);
        if (!response.ok) {
            throw new Error(data.detail || `Could not load Edge TTS voices (HTTP ${response.status}).`);
        }

        const list = data.voices;
        if (!Array.isArray(list) || !list.length) {
            throw new Error("No male or female Edge TTS voices are available.");
        }

        voiceCatalog = {};
        languageSelect.innerHTML = "";
        list.forEach((item) => {
            voiceCatalog[item.language] = {
                label: item.label,
                voices: item.voices || []
            };
            const option = document.createElement("option");
            option.value = item.language;
            option.textContent = item.label;
            languageSelect.appendChild(option);
        });

        populateVoices(languageSelect.value);
        voicesLoaded = true;
        generateBtn.disabled = false;
    } catch (error) {
        const message = error instanceof TypeError
            ? "Could not reach the backend. Start it and check your internet connection."
            : error.message || "Could not load Edge TTS voices.";
        showError(message);
    }
}

function validateInput(rawText) {
    const cleaned = sanitizeText(rawText).trim();
    if (!cleaned) {
        return { valid: false, message: "Please enter some text first." };
    }
    if (cleaned.length > MAX_CHARS) {
        return {
            valid: false,
            message: `Text exceeds ${MAX_CHARS} characters (currently ${cleaned.length}).`
        };
    }
    return { valid: true, cleanedText: cleaned };
}

function showError(msg) {
    errorText.textContent = msg;
    errorBox.classList.remove("hidden");
}

function hideError() {
    errorBox.classList.add("hidden");
}

async function readResponseJson(response) {
    try {
        return await response.json();
    } catch {
        throw new Error(`The server returned an invalid response (HTTP ${response.status}).`);
    }
}

function setLoading(isLoading) {
    generateBtn.disabled = isLoading || !voicesLoaded;
    generateSpinner.classList.toggle("hidden", !isLoading);
    generateBtnText.textContent = isLoading ? "Generating..." : "Generate Speech";
}

async function handleGenerateSpeech(e) {
    if (e) e.preventDefault();
    hideError();

    const validation = validateInput(ttsInput.value);
    if (!validation.valid) {
        showError(validation.message);
        ttsInput.focus();
        return;
    }

    const payload = {
        text: validation.cleanedText,
        language: languageSelect.value,
        voice: voiceSelect.value
    };

    setLoading(true);

    try {
        const res = await fetch(`${API_BASE_URL}/api/tts`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        const data = await readResponseJson(res);
        if (!res.ok || !data.success || !data.audio_url) {
            throw new Error(data.detail || data.message || `Audio generation failed (HTTP ${res.status}).`);
        }

        const fullUrl = data.audio_url.startsWith("http")
            ? data.audio_url
            : `${API_BASE_URL}${data.audio_url}`;

        currentAudioUrl = fullUrl;
        audioPlayer.pause();
        audioPlayer.src = fullUrl;
        audioPlayer.load();

        const langText = languageSelect.options[languageSelect.selectedIndex]?.text || payload.language;
        const voiceText = voiceSelect.options[voiceSelect.selectedIndex]?.text || payload.voice;
        selectedMeta.textContent = `${langText} • ${voiceText}`;
        outputSection.classList.remove("hidden");
        outputSection.scrollIntoView({ behavior: "smooth", block: "nearest" });
        audioPlayer.play().catch((playError) => {
            if (playError.name === "NotAllowedError") {
                showError("Audio is ready. Press Play in the audio player to listen.");
                return;
            }
            showError("Audio was generated, but playback failed. Use the player controls to try again.");
        });
    } catch (err) {
        const message = err instanceof TypeError
            ? "Could not reach the backend. Start it and check your internet connection."
            : err.message || "Could not connect to the backend server.";
        showError(message);
    } finally {
        setLoading(false);
    }
}

ttsInput.addEventListener("input", () => {
    const cleaned = sanitizeText(ttsInput.value);
    if (cleaned !== ttsInput.value) {
        ttsInput.value = cleaned;
    }
    sessionStorage.setItem(DRAFT_STORAGE_KEY, ttsInput.value);
    updateCounts();
    if (ttsInput.value.trim() && ttsInput.value.trim().length <= MAX_CHARS) {
        hideError();
    }
});

clearBtn.addEventListener("click", () => {
    ttsInput.value = "";
    sessionStorage.removeItem(DRAFT_STORAGE_KEY);
    currentAudioUrl = "";
    updateCounts();
    hideError();
    outputSection.classList.add("hidden");
    audioPlayer.pause();
    audioPlayer.removeAttribute("src");
    audioPlayer.load();
    ttsInput.focus();
});

languageSelect.addEventListener("change", () => {
    populateVoices(languageSelect.value);
});

generateBtn.addEventListener("click", handleGenerateSpeech);
closeErrorBtn.addEventListener("click", hideError);

if (downloadBtn) {
    downloadBtn.addEventListener("click", async (e) => {
        e.preventDefault();
        if (!currentAudioUrl) return;

        try {
            const res = await fetch(currentAudioUrl);
            if (!res.ok) throw new Error("Download failed.");

            const blob = await res.blob();
            const blobUrl = URL.createObjectURL(blob);

            const a = document.createElement("a");
            a.href = blobUrl;
            a.download = `speech-${Date.now()}.mp3`;
            document.body.appendChild(a);
            a.click();
            a.remove();

            setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
        } catch {
            showError("Could not download complete audio file.");
        }
    });
}

const savedDraft = sessionStorage.getItem(DRAFT_STORAGE_KEY);
if (savedDraft !== null) {
    ttsInput.value = savedDraft;
}
updateCounts();
loadVoicesFromBackend();