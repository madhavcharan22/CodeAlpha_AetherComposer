import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout

def build_lstm_model(sequence_length, n_vocab):
    """Builds a stacked LSTM model for predicting the next note/chord index."""
    model = Sequential([
        # Layer 1: First LSTM layer with sequence return
        LSTM(256, input_shape=(sequence_length, 1), return_sequences=True),
        Dropout(0.3),
        
        # Layer 2: Second LSTM layer
        LSTM(256, return_sequences=False),
        Dropout(0.3),
        
        # Layer 3: Fully connected layer
        Dense(128, activation='relu'),
        Dropout(0.3),
        
        # Output Layer: Softmax probability distribution over all vocabulary notes
        Dense(n_vocab, activation='softmax')
    ])
    
    model.compile(
        loss='sparse_categorical_crossentropy',
        optimizer='adam',
        metrics=['accuracy']
    )
    return model
