# AI Music Generator

This is a deep learning project that trains an LSTM neural network on MIDI music files (classical, jazz, etc.) to learn musical patterns and generate new sequences.

It includes:
1. **Backend**: Python, `music21`, `tensorflow`, `flask`
2. **Frontend**: HTML5, custom CSS, `Tone.js` for synthesizers and Web Audio API for interactive playback and visualization.

## Quick Start
1. Ensure Python 3.10+ is installed.
2. In the `backend` folder, install requirements:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the preprocess script to prepare training data.
4. Run the training script or use the pre-trained model.
5. Launch the Flask API server:
   ```bash
   python app.py
   ```
6. Open `frontend/index.html` in your browser.
