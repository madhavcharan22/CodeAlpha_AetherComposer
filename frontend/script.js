// AetherComposer — Frontend Logic
const API_URL = 'http://127.0.0.1:5000/api';

// Audio State
let synth = null;
let reverb = null;
let analyser = null;
let currentPart = null;
let isPlaying = false;
let loadedNotes = [];
let totalDuration = 0;
let progressInterval = null;

// Visualizer State
let canvas, ctx;
let animationFrameId = null;

// UI Elements
const connectionDot = document.getElementById('connection-dot');
const connectionText = document.getElementById('connection-text');
const midiCountText = document.getElementById('midi-count');
const modelStatusText = document.getElementById('model-status');
const historyList = document.getElementById('history-list');

const playBtn = document.getElementById('play-btn');
const stopBtn = document.getElementById('stop-btn');
const currentTimeLabel = document.getElementById('current-time');
const totalTimeLabel = document.getElementById('total-time');
const playProgress = document.getElementById('play-progress');
const downloadLink = document.getElementById('download-link');
const nowPlayingTitle = document.getElementById('now-playing-title');

const genreSelect = document.getElementById('genre-select');
const temperatureSlider = document.getElementById('temperature-slider');
const tempVal = document.getElementById('temp-val');
const notesSlider = document.getElementById('notes-slider');
const notesVal = document.getElementById('notes-val');
const generateBtn = document.getElementById('generate-btn');

const preprocessBtn = document.getElementById('preprocess-btn');
const epochsInput = document.getElementById('epochs-input');
const batchInput = document.getElementById('batch-input');
const trainBtn = document.getElementById('train-btn');
const trainInputs = document.getElementById('train-inputs');
const trainingActiveView = document.getElementById('training-active-view');
const currentEpochText = document.getElementById('current-epoch');
const currentLossText = document.getElementById('current-loss');
const currentAccuracyText = document.getElementById('current-accuracy');

// Initialize App
window.addEventListener('DOMContentLoaded', () => {
    initVisualizer();
    setupEventListeners();
    checkServerStatus();
    loadHistory();
    
    // Poll server status every 4 seconds
    setInterval(checkServerStatus, 4000);
});

// Setup Audio Context & Synthesizer
function initAudio() {
    if (synth) return; // Already initialized
    
    // Create synth with a rich warm piano-like tone (triangle wave)
    synth = new Tone.PolySynth(Tone.Synth, {
        oscillator: { type: "triangle" },
        envelope: {
            attack: 0.04,
            decay: 0.15,
            sustain: 0.6,
            release: 1.2
        }
    });

    // Add deep premium room reverb
    reverb = new Tone.Reverb({
        roomSize: 0.75,
        wet: 0.4
    });
    
    // Create Web Audio analyzer for visualizer
    analyser = new Tone.Analyser("fft", 256);
    
    // Chain: Synth -> Analyser -> Reverb -> Destination
    synth.chain(analyser, reverb, Tone.Destination);
    
    // Adjust synth volume
    synth.volume.value = -6; // Keep it clean, avoid clipping
}

// Canvas Visualizer
function initVisualizer() {
    canvas = document.getElementById('visualizer-canvas');
    ctx = canvas.getContext('2d');
    
    // Resize canvas
    const resizeCanvas = () => {
        canvas.width = canvas.parentElement.clientWidth;
        canvas.height = canvas.parentElement.clientHeight;
    };
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas);
    
    // Draw initial state (idle floating wave)
    drawVisualizer();
}

function drawVisualizer() {
    animationFrameId = requestAnimationFrame(drawVisualizer);
    
    const width = canvas.width;
    const height = canvas.height;
    ctx.clearRect(0, 0, width, height);
    
    // Draw background grid lines
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.02)';
    ctx.lineWidth = 1;
    for (let i = 0; i < width; i += 40) {
        ctx.beginPath();
        ctx.moveTo(i, 0);
        ctx.lineTo(i, height);
        ctx.stroke();
    }
    
    if (isPlaying && analyser) {
        // Read frequency data
        const values = analyser.getValue();
        const bufferLength = values.length;
        
        // Draw glowing frequency bars
        const barWidth = (width / bufferLength) * 1.5;
        let x = 0;
        
        for (let i = 0; i < bufferLength; i++) {
            // Convert dB value to height ratio
            const dbVal = values[i];
            // dbVal ranges from -140 to 0 (typically -80 to -10 in action)
            const normalized = Math.max(0, (dbVal + 90) / 90); 
            const barHeight = normalized * height * 0.75;
            
            // Neon purple to cyan gradient
            const gradient = ctx.createLinearGradient(0, height - barHeight, 0, height);
            gradient.addColorStop(0, '#00f5ff'); // cyan
            gradient.addColorStop(0.5, '#8338ec'); // purple
            gradient.addColorStop(1, '#ff006e'); // magenta
            
            ctx.fillStyle = gradient;
            ctx.shadowBlur = 15;
            ctx.shadowColor = 'rgba(0, 245, 255, 0.3)';
            
            // Rounded bars
            ctx.beginPath();
            ctx.roundRect(x, height - barHeight, barWidth - 2, barHeight, [4, 4, 0, 0]);
            ctx.fill();
            
            x += barWidth;
        }
        ctx.shadowBlur = 0; // reset shadow
    } else {
        // Draw a slow peaceful sine wave when idle
        ctx.beginPath();
        ctx.lineWidth = 2;
        ctx.strokeStyle = 'rgba(0, 245, 255, 0.25)';
        ctx.shadowBlur = 10;
        ctx.shadowColor = '#00f5ff';
        
        const time = Date.now() * 0.002;
        for (let x = 0; x < width; x++) {
            const y = height / 2 + Math.sin(x * 0.008 + time) * 15 * Math.sin(x * 0.002 + time * 0.5);
            if (x === 0) {
                ctx.moveTo(x, y);
            } else {
                ctx.lineTo(x, y);
            }
        }
        ctx.stroke();
        ctx.shadowBlur = 0; // reset
    }
}

// Setup Event Listeners
function setupEventListeners() {
    // Slider values
    temperatureSlider.addEventListener('input', (e) => {
        tempVal.textContent = parseFloat(e.target.value).toFixed(1);
    });
    
    notesSlider.addEventListener('input', (e) => {
        notesVal.textContent = `${e.target.value} notes`;
    });
    
    // Playback Buttons
    playBtn.addEventListener('click', () => {
        if (isPlaying) {
            pauseMusic();
        } else {
            playMusic();
        }
    });
    
    stopBtn.addEventListener('click', stopMusic);
    
    // Generate Button
    generateBtn.addEventListener('click', generateTrack);
    
    // Preprocess Button
    preprocessBtn.addEventListener('click', triggerPreprocessing);
    
    // Train Button
    trainBtn.addEventListener('click', triggerTraining);
}

// Server Communication & Checking status
async function checkServerStatus() {
    try {
        const response = await fetch(`${API_URL}/status`);
        if (!response.ok) throw new Error("Offline");
        
        const data = await response.json();
        
        // Update connection status
        connectionDot.className = 'status-dot online';
        connectionText.textContent = 'Server Online';
        
        // Update details
        midiCountText.textContent = `${data.midi_count} files`;
        
        if (data.model_exists) {
            modelStatusText.textContent = 'Trained & Active';
            modelStatusText.style.color = '#00ff66';
        } else {
            modelStatusText.textContent = 'Not trained (using Algorithmic Composition)';
            modelStatusText.style.color = '#ffb700';
        }
        
        // Check if pre-requisite dataset exists to enable training
        if (data.midi_count > 0) {
            trainBtn.removeAttribute('disabled');
            preprocessBtn.innerHTML = `<i class="fa-solid fa-check"></i> Dataset Imported`;
            preprocessBtn.classList.remove('btn-secondary');
            preprocessBtn.classList.add('btn-play');
        } else {
            trainBtn.setAttribute('disabled', 'true');
        }
        
        // Handle background training state
        if (data.is_training) {
            trainInputs.style.display = 'none';
            trainingActiveView.style.display = 'flex';
            preprocessBtn.setAttribute('disabled', 'true');
            trainBtn.setAttribute('disabled', 'true');
            
            // Read active logs
            if (data.history && data.history.length > 0) {
                const latest = data.history[data.history.length - 1];
                currentEpochText.textContent = `${latest.epoch} / ${epochsInput.value}`;
                currentLossText.textContent = latest.loss.toFixed(4);
                currentAccuracyText.textContent = `${(latest.accuracy * 100).toFixed(1)}%`;
            } else {
                currentEpochText.textContent = 'Initializing...';
                currentLossText.textContent = '-';
                currentAccuracyText.textContent = '-';
            }
        } else {
            // Not actively training, restore inputs if view was active
            if (trainingActiveView.style.display === 'flex') {
                trainingActiveView.style.display = 'none';
                trainInputs.style.display = 'block';
                preprocessBtn.removeAttribute('disabled');
                
                // Show completion modal or text
                checkServerStatus(); // refresh
            }
        }
        
    } catch (error) {
        connectionDot.className = 'status-dot offline';
        connectionText.textContent = 'Server Offline';
        midiCountText.textContent = '0 files';
        modelStatusText.textContent = 'Not connected';
        modelStatusText.style.color = 'var(--text-secondary)';
        trainBtn.setAttribute('disabled', 'true');
    }
}

// History loaders
async function loadHistory() {
    try {
        const response = await fetch(`${API_URL}/history`);
        if (!response.ok) return;
        const data = await response.json();
        
        if (data.files.length === 0) {
            historyList.innerHTML = `<div class="empty-state">No tracks generated yet</div>`;
            return;
        }
        
        historyList.innerHTML = '';
        data.files.forEach(file => {
            const item = document.createElement('div');
            item.className = 'history-item';
            
            // Format name nicer
            // gen_classical_168894238.mid -> Classical Piano #168894238
            const parts = file.split('_');
            const genre = parts[1] ? parts[1].charAt(0).toUpperCase() + parts[1].slice(1) : 'Track';
            const timestamp = parts[2] ? parts[2].replace('.mid', '') : '';
            
            item.innerHTML = `
                <div class="history-item-info">
                    <span class="history-item-name">${genre} Improv</span>
                    <span class="history-item-date">ID: ${timestamp}</span>
                </div>
                <div class="history-item-action">
                    <button class="btn-history-play" title="Load Song">
                        <i class="fa-solid fa-folder-open"></i>
                    </button>
                </div>
            `;
            
            // Load file when clicked
            item.addEventListener('click', () => {
                // Select element visually
                document.querySelectorAll('.history-item').forEach(el => el.classList.remove('active'));
                item.classList.add('active');
                loadTrack(file);
            });
            
            historyList.appendChild(item);
        });
    } catch (e) {
        console.error("Failed to load history list", e);
    }
}

// Load a specific track into player
async function loadTrack(filename) {
    stopMusic();
    
    // Set titles
    const cleanName = filename.replace('.mid', '').replace('gen_', '').replace('_', ' ');
    nowPlayingTitle.textContent = cleanName.charAt(0).toUpperCase() + cleanName.slice(1);
    
    try {
        const response = await fetch(`${API_URL}/notes/${filename}`);
        if (!response.ok) throw new Error("Could not load notes");
        const data = await response.json();
        
        loadedNotes = data.notes;
        
        // Calculate length
        if (loadedNotes.length > 0) {
            const lastNote = loadedNotes[loadedNotes.length - 1];
            totalDuration = lastNote.time + lastNote.duration;
            totalTimeLabel.textContent = formatTime(totalDuration);
            
            // Update UI status
            playBtn.removeAttribute('disabled');
            stopBtn.removeAttribute('disabled');
            
            // Update download button
            downloadLink.href = `${API_URL}/download/${filename}`;
            downloadLink.style.display = 'inline-flex';
        }
    } catch (error) {
        alert("Failed to load track notes: " + error.message);
    }
}

// Generate New Track
async function generateTrack() {
    generateBtn.setAttribute('disabled', 'true');
    generateBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Composing...`;
    
    const notesCount = parseInt(notesSlider.value);
    const temperature = parseFloat(temperatureSlider.value);
    const genre = genreSelect.value;
    
    try {
        const response = await fetch(`${API_URL}/generate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                notes: notesCount,
                temperature: temperature,
                genre: genre
            })
        });
        
        if (!response.ok) throw new Error("Composition failed");
        const data = await response.json();
        
        if (data.status === 'success') {
            // Load and Play track immediately
            nowPlayingTitle.textContent = `${genre.charAt(0).toUpperCase() + genre.slice(1)} Improv (New)`;
            loadedNotes = data.notes;
            
            if (loadedNotes.length > 0) {
                const lastNote = loadedNotes[loadedNotes.length - 1];
                totalDuration = lastNote.time + lastNote.duration;
                totalTimeLabel.textContent = formatTime(totalDuration);
                
                playBtn.removeAttribute('disabled');
                stopBtn.removeAttribute('disabled');
                downloadLink.href = `${API_URL}/download/${data.filename}`;
                downloadLink.style.display = 'inline-flex';
                
                // Play immediately
                playMusic();
            }
            
            // Refresh history sidebar
            loadHistory();
        } else {
            alert("Error composing: " + data.message);
        }
    } catch (e) {
        alert("Server failed to compose. Make sure backend is running.");
    } finally {
        generateBtn.removeAttribute('disabled');
        generateBtn.innerHTML = `<i class="fa-solid fa-wand-magic-sparkles"></i> Compose New Track`;
    }
}

// Playback Player functions
function playMusic() {
    if (loadedNotes.length === 0) return;
    
    initAudio();
    
    // Resume audio context if suspended (browser security)
    if (Tone.context.state !== 'running') {
        Tone.start();
    }
    
    // Clear existing schedule
    if (currentPart) {
        currentPart.dispose();
    }
    
    // Setup Tone Part with events
    const scheduleEvents = loadedNotes.map(e => ({
        time: e.time,
        notes: e.notes,
        duration: e.duration
    }));
    
    currentPart = new Tone.Part((time, event) => {
        // Translate midi pitches to frequencies
        const noteNames = event.notes.map(p => Tone.Frequency(p, "midi").toNote());
        // Trigger synth sound
        synth.triggerAttackRelease(noteNames, event.duration, time);
    }, scheduleEvents);
    
    // Play setting
    currentPart.start(0);
    Tone.Transport.start();
    
    isPlaying = true;
    playBtn.innerHTML = `<i class="fa-solid fa-pause"></i> Pause`;
    playBtn.classList.remove('btn-play');
    playBtn.style.color = '#ffb700';
    playBtn.style.borderColor = 'rgba(255, 183, 0, 0.3)';
    playBtn.style.backgroundColor = 'rgba(255, 183, 0, 0.1)';
    
    // Track Progress Bar
    clearInterval(progressInterval);
    progressInterval = setInterval(() => {
        const time = Tone.Transport.seconds;
        currentTimeLabel.textContent = formatTime(time);
        
        const pct = (time / totalDuration) * 100;
        playProgress.style.width = `${Math.min(100, pct)}%`;
        
        if (time >= totalDuration) {
            stopMusic();
        }
    }, 100);
}

function pauseMusic() {
    Tone.Transport.pause();
    isPlaying = false;
    playBtn.innerHTML = `<i class="fa-solid fa-play"></i> Play`;
    playBtn.classList.add('btn-play');
    playBtn.removeAttribute('style'); // restore original css
    clearInterval(progressInterval);
}

function stopMusic() {
    Tone.Transport.stop();
    if (currentPart) {
        currentPart.stop();
    }
    
    isPlaying = false;
    playBtn.innerHTML = `<i class="fa-solid fa-play"></i> Play`;
    playBtn.classList.add('btn-play');
    playBtn.removeAttribute('style');
    
    currentTimeLabel.textContent = "00:00";
    playProgress.style.width = "0%";
    clearInterval(progressInterval);
}

// Preprocessing trigger
async function triggerPreprocessing() {
    preprocessBtn.setAttribute('disabled', 'true');
    preprocessBtn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Downloading MIDI Files & Preprocessing...`;
    
    try {
        // Step 1: Download MIDI files if missing
        const downResp = await fetch(`${API_URL}/preprocess`, { method: 'POST' });
        const result = await downResp.json();
        
        if (result.status === 'success') {
            alert("MIDI tracks imported and preprocessed successfully!");
            checkServerStatus();
        } else {
            alert("Preprocessing error: " + result.message);
        }
    } catch (e) {
        alert("Server failed to preprocess data. Make sure backend is running.");
    } finally {
        preprocessBtn.removeAttribute('disabled');
        preprocessBtn.innerHTML = `<i class="fa-solid fa-database"></i> Import & Preprocess Dataset`;
    }
}

// Training trigger
async function triggerTraining() {
    const epochs = parseInt(epochsInput.value);
    const batchSize = parseInt(batchInput.value);
    
    trainBtn.setAttribute('disabled', 'true');
    
    try {
        const response = await fetch(`${API_URL}/train`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ epochs, batch_size: batchSize })
        });
        const result = await response.json();
        
        if (result.status === 'success') {
            // Training started in background
            trainInputs.style.display = 'none';
            trainingActiveView.style.display = 'flex';
            checkServerStatus();
        } else {
            alert("Training trigger failed: " + result.message);
            trainBtn.removeAttribute('disabled');
        }
    } catch (e) {
        alert("Server failed to trigger training.");
        trainBtn.removeAttribute('disabled');
    }
}

// Helper formats
function formatTime(seconds) {
    if (isNaN(seconds)) return "00:00";
    const minutes = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}
