import os
import pickle
import numpy as np
import json
import tensorflow as tf
from model import build_lstm_model
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping

def train_model(epochs=100, batch_size=64):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    processed_dir = os.path.join(current_dir, "processed")
    models_dir = os.path.join(current_dir, "models")
    os.makedirs(models_dir, exist_ok=True)
    
    data_path = os.path.join(processed_dir, "preprocessed_data.npz")
    mapping_path = os.path.join(processed_dir, "mapping.pkl")
    
    if not os.path.exists(data_path) or not os.path.exists(mapping_path):
        print("Preprocessed data not found! Please run preprocess.py first.")
        return
        
    # Load data
    data = np.load(data_path)
    X = data['X']
    y = data['y']
    
    # Load mapping
    with open(mapping_path, 'rb') as f:
        pitchnames, note_to_int = pickle.load(f)
    n_vocab = len(pitchnames)
    
    print(f"Loaded X shape: {X.shape}, y shape: {y.shape}")
    print(f"Vocabulary size: {n_vocab}")
    
    sequence_length = X.shape[1]
    model = build_lstm_model(sequence_length, n_vocab)
    model.summary()
    
    checkpoint_path = os.path.join(models_dir, "best_model.keras")
    
    # Record training logs
    history_log = []
    
    class EpochLogger(tf.keras.callbacks.Callback):
        def on_epoch_end(self, epoch, logs=None):
            logs = logs or {}
            log_entry = {
                "epoch": epoch + 1,
                "loss": float(logs.get("loss", 0)),
                "accuracy": float(logs.get("accuracy", 0))
            }
            history_log.append(log_entry)
            with open(os.path.join(processed_dir, "history.json"), "w") as f:
                json.dump(history_log, f)
            print(f"Saved history log for epoch {epoch + 1}")

    callbacks = [
        ModelCheckpoint(
            checkpoint_path,
            monitor='loss',
            verbose=1,
            save_best_only=True,
            mode='min'
        ),
        EarlyStopping(
            monitor='loss',
            patience=10,
            restore_best_weights=True,
            verbose=1
        ),
        EpochLogger()
    ]
    
    print("Starting training...")
    history = model.fit(
        X, y,
        epochs=epochs,
        batch_size=batch_size,
        callbacks=callbacks
    )
    
    # Save final model weights
    final_model_path = os.path.join(models_dir, "final_model.keras")
    model.save(final_model_path)
    print(f"Model saved to {final_model_path}")
    
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Train LSTM Music Generation Model")
    parser.add_argument("--epochs", type=int, default=100, help="Number of training epochs")
    parser.add_argument("--batch_size", type=int, default=64, help="Batch size for training")
    args = parser.parse_args()
    
    train_model(epochs=args.epochs, batch_size=args.batch_size)
