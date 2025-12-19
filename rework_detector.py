import numpy as np

# Optional TensorFlow import with graceful fallback
try:
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import LSTM, Dense
    import tensorflow as tf
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    Sequential = None
    LSTM = None
    Dense = None

class ReworkDetector:
    def __init__(self, input_shape=(10, 5)):
        self.input_shape = input_shape
        self.model = None
        if TENSORFLOW_AVAILABLE:
            self.model = Sequential([
                LSTM(64, input_shape=input_shape),
                Dense(1, activation='sigmoid')
            ])
            self.model.compile(loss='binary_crossentropy', optimizer='adam')
    
    def train(self, X, y):
        """Train LSTM model on edit sequences"""
        if self.model:
            self.model.fit(X, y, epochs=10, batch_size=32)
    
    def predict(self, sequence):
        """Predict rework probability"""
        if self.model:
            return self.model.predict(np.array([sequence]))[0][0]
        return 0.0  # Fallback: no rework detected
    
    def save(self, path):
        if self.model:
            self.model.save(path)
    
    def load(self, path):
        if TENSORFLOW_AVAILABLE:
            self.model = tf.keras.models.load_model(path)
