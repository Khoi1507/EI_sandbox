# Optional sklearn import with graceful fallback
try:
    import joblib
    from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
    from sklearn.pipeline import make_pipeline
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.svm import LinearSVC
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    joblib = None

class ActivityClassifier:
    def __init__(self):
        self.model = None
        self.calibrated_model = None
        self.classes = [
            'BILLABLE_CLIENT', 
            'INTERNAL_COLLABORATION', 
            'INTERNAL_OPERATIONS',
            'INTERNAL_DEVELOPMENT'
        ]
        if SKLEARN_AVAILABLE:
            self.model = make_pipeline(
                TfidfVectorizer(ngram_range=(1, 2), max_features=5000),
                LinearSVC(max_iter=10000),
            )
    
    def train(self, X, y):
        """Train classifier with calibration"""
        if SKLEARN_AVAILABLE and self.model:
            self.model.fit(X, y)
            self.calibrated_model = CalibratedClassifierCV(self.model, cv=5)
            self.calibrated_model.fit(X, y)
    
    def predict(self, activity_description):
        """Predict with calibrated confidence"""
        if not SKLEARN_AVAILABLE:
            return 'BILLABLE_CLIENT', 0.5  # Fallback
        if self.calibrated_model:
            prediction = self.calibrated_model.predict([activity_description])[0]
            probabilities = self.calibrated_model.predict_proba([activity_description])[0]
            confidence = max(probabilities)
            return prediction, confidence
        elif self.model:
            return self.model.predict([activity_description])[0], 0.7
        return 'BILLABLE_CLIENT', 0.5  # Fallback
    
    def save(self, path):
        """Save trained model"""
        if SKLEARN_AVAILABLE and joblib:
            joblib.dump({
                'model': self.model,
                'calibrated_model': self.calibrated_model,
                'classes': self.classes
            }, path)
    
    def load(self, path):
        """Load trained model"""
        if SKLEARN_AVAILABLE and joblib:
            data = joblib.load(path)
            self.model = data['model']
            self.calibrated_model = data['calibrated_model']
            self.classes = data['classes']
