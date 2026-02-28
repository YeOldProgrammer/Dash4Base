from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from itsdangerous import URLSafeTimedSerializer
from flask import current_app
from .extensions import db
import uuid

# Define User Model
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), default='user')
    confirmed = db.Column(db.Boolean, default=False)
    confirmed_on = db.Column(db.DateTime, nullable=True)
    
    # Tracking fields
    created_on = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)
    last_password_reset_request = db.Column(db.DateTime, nullable=True)
    last_password_reset_success = db.Column(db.DateTime, nullable=True)
    last_failed_login = db.Column(db.DateTime, nullable=True)
    create_request_sent = db.Column(db.Boolean, default=False)
    
    # Security token for password reset invalidation
    security_token = db.Column(db.String(36), default=lambda: str(uuid.uuid4()))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        # Invalidate existing tokens when password is changed
        self.security_token = str(uuid.uuid4())

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_confirmation_token(self):
        s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
        # Include security token in the payload
        return s.dumps({'email': self.email, 'security_token': self.security_token}, salt='email-confirm')
    
    def get_reset_password_token(self):
        s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
        # Include security token in the payload
        return s.dumps({'email': self.email, 'security_token': self.security_token}, salt='password-reset')

    @staticmethod
    def verify_confirmation_token(token, expiration=3600):
        s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
        try:
            data = s.loads(token, salt='email-confirm', max_age=expiration)
        except:
            return None
            
        if isinstance(data, str): # Handle legacy tokens if any
             return User.query.filter_by(email=data).first()
             
        email = data.get('email')
        security_token = data.get('security_token')
        
        user = User.query.filter_by(email=email).first()
        if not user:
            return None
            
        # Check if the security token matches
        if user.security_token != security_token:
            return None
            
        return user
    
    @staticmethod
    def verify_reset_password_token(token, expiration=3600):
        s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
        try:
            data = s.loads(token, salt='password-reset', max_age=expiration)
        except:
            return None
            
        if isinstance(data, str): # Handle legacy tokens if any
             return User.query.filter_by(email=data).first()
             
        email = data.get('email')
        security_token = data.get('security_token')
        
        user = User.query.filter_by(email=email).first()
        if not user:
            return None
            
        # Check if the security token matches (it changes on password reset)
        if user.security_token != security_token:
            return None
            
        return user

    def __repr__(self):
        return f'<User {self.username}>'

# Define Access Log Model
class AccessLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    username = db.Column(db.String(64), nullable=True) # Store username in case user is deleted
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    action = db.Column(db.String(64)) # endpoint access or login/logout
    ip_address = db.Column(db.String(64))
    success = db.Column(db.Boolean, default=True)

    def __repr__(self):
        return f'<AccessLog {self.action} by {self.user_id}>'
