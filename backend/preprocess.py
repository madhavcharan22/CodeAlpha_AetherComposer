import os
import pickle
import numpy as np
from music21 import converter, instrument, note, chord
import glob
from download_midi import download_midi_files

def preprocess_midi_files(midi_dir, output_dir, sequence_length=50):
    os.makedirs(output_dir, exist_ok=True)
    
    # Download sample MIDI files if they don't exist
    download_midi_files(midi_dir)
    
    notes = []
    
    midi_files = glob.glob(os.path.join(midi_dir, "*.mid"))
    if not midi_files:
        print("No MIDI files found to preprocess!")
        return
    
    print(f"Preprocessing {len(midi_files)} MIDI files...")
    
    for idx, file in enumerate(midi_files):
        print(f"[{idx+1}/{len(midi_files)}] Parsing {os.path.basename(file)}...")
        try:
            # Parse the MIDI file
            midi = converter.parse(file)
            
            # Filter parts (instruments) or recurse flat notes
            notes_to_parse = None
            try:
                parts = instrument.partitionByInstrument(midi)
                if parts:
                    notes_to_parse = parts.parts[0].recurse()
                else:
                    notes_to_parse = midi.flat.notes
            except Exception:
                notes_to_parse = midi.flat.notes
                
            for element in notes_to_parse:
                if isinstance(element, note.Note):
                    notes.append(str(element.pitch.midi))
                elif isinstance(element, chord.Chord):
                    # Sort pitches to ensure unique mapping of identical chords
                    pitches = sorted([n.pitch.midi for n in element])
                    notes.append('.'.join(str(p) for p in pitches))
        except Exception as e:
            print(f"Error parsing {file}: {e}")
            
    if not notes:
        print("No notes were extracted from MIDI files!")
        return

    # Create mappings
    pitchnames = sorted(list(set(notes)))
    n_vocab = len(pitchnames)
    note_to_int = {note: i for i, note in enumerate(pitchnames)}
    
    # Save mapping and vocabulary
    mapping_path = os.path.join(output_dir, "mapping.pkl")
    with open(mapping_path, "wb") as filepath:
        pickle.dump((pitchnames, note_to_int), filepath)
        
    print(f"Vocabulary size: {n_vocab}")
    
    # Prepare sequences
    network_input = []
    network_output = []
    
    for i in range(len(notes) - sequence_length):
        sequence_in = notes[i:i + sequence_length]
        sequence_out = notes[i + sequence_length]
        network_input.append([note_to_int[char] for char in sequence_in])
        network_output.append(note_to_int[sequence_out])
        
    n_patterns = len(network_input)
    print(f"Total patterns: {n_patterns}")
    
    if n_patterns == 0:
        print("Not enough notes to create sequences of length", sequence_length)
        return
        
    # Reshape and normalize for training
    X = np.reshape(network_input, (n_patterns, sequence_length, 1))
    X_normalized = X / float(n_vocab)
    y = np.array(network_output)
    
    # Save preprocessed arrays
    np.savez_compressed(
        os.path.join(output_dir, "preprocessed_data.npz"),
        X=X_normalized,
        X_raw=np.array(network_input),
        y=y
    )
    print("Preprocessing completed and files saved!")

if __name__ == "__main__":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    midi_dir = os.path.join(current_dir, "data", "midi")
    output_dir = os.path.join(current_dir, "processed")
    preprocess_midi_files(midi_dir, output_dir)
