import os

class Config:
    # Database Configuration
    SQLALCHEMY_DATABASE_URI = 'sqlite:///database.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Flask Settings
    SECRET_KEY = 'your_secret_key_123_change_this'
    DEBUG = True
    
    # JWT Settings
    JWT_SECRET_KEY = 'jwt_secret_key_123'
