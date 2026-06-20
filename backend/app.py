import os
import sys
import subprocess
import threading
import json
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

current_dir = os.path.dirname(os.path.abspath(__file__))
output_dir = os.path.join(current_dir, "output")
processed_dir = os.path.join(current_dir, "processed")
models_dir = os.path.join(current_dir, "models")

os.makedirs(output_dir, exist_ok=True)
os.makedirs(processed_dir, exist_ok=True)
os.makedirs(models_dir, exist_ok=True)

# Global variable to track training process
training_process = None
training_thread = None

def run_training_subprocess(epochs, batch_size):
    global training_process
    try:
        cmd = [sys.executable, "train.py", "--epochs", str(epochs), "--batch_size", str(batch_size)]
        training_process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=current_dir
        )
        stdout, stderr = training_process.communicate()
        print("Training finished.")
        if training_process.returncode != 0:
            print(f"Training failed: {stderr}")
    except Exception as e:
        print(f"Error running training subprocess: {e}")
    finally:
        training_process = None

@app.route("/api/status", methods=["GET"])
def get_status():
    model_exists = os.path.exists(os.path.join(models_dir, "best_model.keras")) or os.path.exists(os.path.join(models_dir, "final_model.keras"))
    mapping_exists = os.path.exists(os.path.join(processed_dir, "mapping.pkl"))
    data_exists = os.path.exists(os.path.join(processed_dir, "preprocessed_data.npz"))
    
    is_training = training_process is not None
    
    # Load training history if exists
    history = []
    history_path = os.path.join(processed_dir, "history.json")
    if os.path.exists(history_path):
        try:
            with open(history_path, "r") as f:
                history = json.load(f)
        except Exception:
            pass
            
    # Check number of MIDI files in data/midi
    midi_count = 0
    midi_dir = os.path.join(current_dir, "data", "midi")
    if os.path.exists(midi_dir):
        midi_count = len([f for f in os.listdir(midi_dir) if f.endswith(".mid")])
        
    return jsonify({
        "model_exists": model_exists,
        "mapping_exists": mapping_exists,
        "data_exists": data_exists,
        "is_training": is_training,
        "midi_count": midi_count,
        "history": history
    })

@app.route("/api/preprocess", methods=["POST"])
def run_preprocess():
    try:
        cmd = [sys.executable, "preprocess.py"]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=current_dir)
        if result.returncode == 0:
            return jsonify({"status": "success", "output": result.stdout})
        else:
            return jsonify({"status": "error", "message": result.stderr})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route("/api/train", methods=["POST"])
def run_train():
    global training_process, training_thread
    if training_process is not None:
        return jsonify({"status": "error", "message": "Training is already in progress!"})
        
    data = request.json or {}
    epochs = data.get("epochs", 50)
    batch_size = data.get("batch_size", 64)
    
    # Reset history log
    history_path = os.path.join(processed_dir, "history.json")
    if os.path.exists(history_path):
        try:
            os.remove(history_path)
        except Exception:
            pass
            
    training_thread = threading.Thread(
        target=run_training_subprocess,
        args=(epochs, batch_size)
    )
    training_thread.start()
    
    return jsonify({"status": "success", "message": "Training started in background."})

@app.route("/api/generate", methods=["POST"])
def generate_music():
    data = request.json or {}
    notes_count = data.get("notes", 100)
    temp = data.get("temperature", 1.0)
    genre = data.get("genre", "classical")
    
    import time
    filename = f"gen_{genre}_{int(time.time())}.mid"
    filepath = os.path.join(output_dir, filename)
    
    try:
        cmd = [sys.executable, "generate.py", "--notes", str(notes_count), "--temp", str(temp), "--genre", genre, "--output", f"output/{filename}"]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=current_dir)
        
        if result.returncode == 0 and os.path.exists(filepath):
            # Load corresponding JSON notes sequence
            json_filepath = filepath.replace(".mid", ".json")
            notes_sequence = []
            if os.path.exists(json_filepath):
                try:
                    with open(json_filepath, "r") as jf:
                        notes_sequence = json.load(jf)
                except Exception:
                    pass
                    
            return jsonify({
                "status": "success",
                "filename": filename,
                "download_url": f"/api/download/{filename}",
                "notes": notes_sequence
            })
        else:
            return jsonify({
                "status": "error",
                "message": f"Generation failed: {result.stderr or 'File was not created'}"
            })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route("/api/download/<filename>", methods=["GET"])
def download_file(filename):
    return send_from_directory(output_dir, filename, as_attachment=True)

@app.route("/api/notes/<filename>", methods=["GET"])
def get_notes(filename):
    json_filename = filename.replace(".mid", ".json")
    json_filepath = os.path.join(output_dir, json_filename)
    if os.path.exists(json_filepath):
        try:
            with open(json_filepath, "r") as f:
                notes_data = json.load(f)
            return jsonify({"status": "success", "notes": notes_data})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)})
    else:
        return jsonify({"status": "error", "message": "Sequence not found"})

@app.route("/api/history", methods=["GET"])
def get_history():
    files = []
    if os.path.exists(output_dir):
        files = sorted(
            [f for f in os.listdir(output_dir) if f.endswith(".mid")],
            key=lambda x: os.path.getmtime(os.path.join(output_dir, x)),
            reverse=True
        )
    return jsonify({"files": files})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
