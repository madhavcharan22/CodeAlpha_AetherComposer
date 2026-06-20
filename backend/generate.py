import os
import pickle
import numpy as np
import random
import json
from music21 import stream, note, chord, instrument

def generate_notes_lstm(model_path, mapping_path, data_path, num_notes=100, temperature=1.0):
    # Load mapping
    with open(mapping_path, 'rb') as f:
        pitchnames, note_to_int = pickle.load(f)
    int_to_note = {i: note for i, note in enumerate(pitchnames)}
    n_vocab = len(pitchnames)
    
    # Load model
    from tensorflow.keras.models import load_model
    model = load_model(model_path)
    
    # Load raw data for seed
    data = np.load(data_path)
    X_raw = data['X_raw']
    
    # Pick a random sequence as seed
    seed_idx = random.randint(0, len(X_raw) - 1)
    pattern = list(X_raw[seed_idx])
    
    prediction_output = []
    
    # Generate notes
    for note_index in range(num_notes):
        # Format input and normalize
        prediction_input = np.reshape(pattern, (1, len(pattern), 1))
        prediction_input = prediction_input / float(n_vocab)
        
        prediction = model.predict(prediction_input, verbose=0)[0]
        
        # Apply temperature
        if temperature <= 0.0:
            index = np.argmax(prediction)
        else:
            prediction = np.log(prediction + 1e-8) / temperature
            exp_preds = np.exp(prediction)
            prediction = exp_preds / np.sum(exp_preds)
            index = np.random.choice(n_vocab, p=prediction)
            
        result = int_to_note[index]
        prediction_output.append(result)
        
        pattern.append(index)
        pattern = pattern[1:]
        
    return prediction_output

def generate_notes_algorithmic(num_notes=100, genre='classical'):
    prediction_output = []
    
    # Define keys and chords
    if genre == 'jazz':
        # Jazz progressions: ii-V-I-VI progression in F major
        progressions = [
            [50, 53, 57, 60], # Gm7 (ii)
            [55, 59, 62, 65], # C7 (V)
            [48, 52, 55, 59], # Fmaj7 (I)
            [57, 61, 64, 67]  # D7 (VI)
        ]
        melody_scale = [53, 55, 57, 59, 60, 62, 64, 65, 67, 69, 70, 72, 74, 76]
    else:
        # Classical progression: I - vi - IV - V in C major
        progressions = [
            [48, 52, 55], # C major (I)
            [45, 48, 52], # A minor (vi)
            [41, 45, 48], # F major (IV)
            [43, 47, 50]  # G major (V)
        ]
        melody_scale = [48, 50, 52, 53, 55, 57, 59, 60, 62, 64, 65, 67, 69, 71, 72]
        
    chord_idx = 0
    for i in range(num_notes):
        # Every 4 notes, change the chord (left hand)
        if i % 4 == 0:
            current_chord = progressions[chord_idx % len(progressions)]
            prediction_output.append('.'.join(str(p) for p in current_chord))
            chord_idx += 1
        else:
            # Play a melody note (right hand)
            choice = random.random()
            if choice < 0.15:
                # Repeat last note or add rest
                if prediction_output:
                    prediction_output.append(prediction_output[-1])
                else:
                    prediction_output.append(str(random.choice(melody_scale) + 12))
            else:
                # Play scale note (octave higher)
                melody_note = random.choice(melody_scale) + 12
                current_chord = progressions[(chord_idx - 1) % len(progressions)]
                if random.random() < 0.6:
                    chord_tone = random.choice(current_chord) + 12
                    melody_note = chord_tone + random.choice([-2, 0, 2, 3, 4, 7])
                    melody_note = max(48, min(88, melody_note))
                prediction_output.append(str(int(melody_note)))
                
    return prediction_output

def save_midi_and_json(prediction_output, midi_filename):
    offset = 0.0
    output_notes = []
    json_notes = []
    
    for pattern in prediction_output:
        # Chord
        if ('.' in pattern) or pattern.isdigit() is False:
            try:
                notes_in_chord = pattern.split('.')
                chord_notes = []
                pitches = []
                for current_note in notes_in_chord:
                    val = int(current_note)
                    pitches.append(val)
                    new_note = note.Note(val)
                    new_note.storedInstrument = instrument.Piano()
                    chord_notes.append(new_note)
                new_chord = chord.Chord(chord_notes)
                new_chord.offset = offset
                output_notes.append(new_chord)
                
                # Add to json structure
                json_notes.append({
                    "time": offset,
                    "notes": pitches,
                    "duration": 1.0 # Chords last longer
                })
            except Exception:
                continue
        # Note
        else:
            try:
                val = int(pattern)
                new_note = note.Note(val)
                new_note.offset = offset
                new_note.storedInstrument = instrument.Piano()
                output_notes.append(new_note)
                
                # Add to json structure
                json_notes.append({
                    "time": offset,
                    "notes": [val],
                    "duration": 0.5
                })
            except Exception:
                continue
                
        offset += 0.5
        
    # Write MIDI
    midi_stream = stream.Stream(output_notes)
    os.makedirs(os.path.dirname(os.path.abspath(midi_filename)), exist_ok=True)
    midi_stream.write('midi', fp=midi_filename)
    print(f"MIDI file written to {midi_filename}")
    
    # Write JSON
    json_filename = midi_filename.replace(".mid", ".json")
    with open(json_filename, "w") as f:
        json.dump(json_notes, f)
    print(f"JSON sequence written to {json_filename}")
    
    return midi_filename

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate MIDI Music")
    parser.add_argument("--notes", type=int, default=100, help="Number of notes to generate")
    parser.add_argument("--temp", type=float, default=1.0, help="Temperature for generation")
    parser.add_argument("--genre", type=str, default="classical", choices=["classical", "jazz"], help="Genre for generation")
    parser.add_argument("--output", type=str, default="output/generated.mid", help="Output file path")
    args = parser.parse_args()
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(current_dir, "models", "best_model.keras")
    mapping_path = os.path.join(current_dir, "processed", "mapping.pkl")
    data_path = os.path.join(current_dir, "processed", "preprocessed_data.npz")
    output_path = os.path.join(current_dir, args.output)
    
    if os.path.exists(model_path) and os.path.exists(mapping_path) and os.path.exists(data_path):
        print("Model found. Using LSTM generation...")
        try:
            notes = generate_notes_lstm(model_path, mapping_path, data_path, args.notes, args.temp)
        except Exception as e:
            print(f"LSTM generation failed: {e}. Falling back to Algorithmic Composition...")
            notes = generate_notes_algorithmic(args.notes, args.genre)
    else:
        print("No trained model found. Falling back to Algorithmic Composition...")
        notes = generate_notes_algorithmic(args.notes, args.genre)
        
    save_midi_and_json(notes, output_path)
