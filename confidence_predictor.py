import numpy as np

# Optional sklearn import with graceful fallback
try:
    from sklearn.ensemble import RandomForestRegressor
    import joblib
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    RandomForestRegressor = None
    joblib = None

class ConfidencePredictor:
    def __init__(self):
        self.model = None
        if SKLEARN_AVAILABLE:
            self.model = RandomForestRegressor()
        
    def train(self, X, y):
        """Train model on historical decisions"""
        if self.model:
            self.model.fit(X, y)
        
    def predict(self, features):
        """Predict confidence score"""
        if self.model:
            return self.model.predict([features])[0]
        return 0.5  # Fallback: medium confidence
        
    def save(self, path):
        if SKLEARN_AVAILABLE and joblib and self.model:
            joblib.dump(self.model, path)
        
    def load(self, path):
        if SKLEARN_AVAILABLE and joblib:
            self.model = joblib.load(path)
