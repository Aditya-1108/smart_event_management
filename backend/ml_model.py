import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import numpy as np
from datetime import datetime

class AttendancePredictionModel:
    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.trained = False
        self.training_data = []
    
    def add_training_data(self, user_id, event_id, attended):
        """
        Training data store karo
        attended = True/False
        """
        self.training_data.append({
            'user_id': user_id,
            'event_id': event_id,
            'attended': attended
        })
        
        # Agar 20+ data points ho gaye toh model train kar
        if len(self.training_data) >= 20:
            self.train_model()
    
    def train_model(self):
        """Model ko train karo"""
        try:
            if len(self.training_data) < 10:
                return False
            
            # Features prepare karo
            features = []
            labels = []
            
            for data in self.training_data:
                feature = [
                    data['user_id'] % 100,  # User ID ke base par
                    data['event_id'] % 100  # Event ID ke base par
                ]
                features.append(feature)
                labels.append(1 if data['attended'] else 0)
            
            # Model train karo
            self.model.fit(features, labels)
            self.trained = True
            return True
        except:
            return False
    
    def predict_attendance(self, user_id, event_id):
        """
        Predict karega ke user attend karega ya nahi
        Returns: 0-1 (0 = nahi aayega, 1 = aayega)
        """
        if not self.trained or len(self.training_data) < 10:
            return 0.5  # Default 50% agar trained nahi hai
        
        try:
            feature = [user_id % 100, event_id % 100]
            probability = self.model.predict_proba([feature])[0][1]
            return float(probability)
        except:
            return 0.5
    
    def get_no_show_risk(self, user_id, event_id):
        """
        Kitna chance hai ke user nahi aaye
        Returns: 0-1 (0 = aayega, 1 = nahi aayega)
        """
        attendance_prob = self.predict_attendance(user_id, event_id)
        return 1 - attendance_prob

# Global model instance
prediction_model = AttendancePredictionModel()
