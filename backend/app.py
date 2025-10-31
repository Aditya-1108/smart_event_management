from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from config import Config
from models import db, User, Event, Registration, Attendance
from ml_model import prediction_model
import qrcode
import io
import base64
from datetime import datetime
import jwt

# Flask App Initialize
app = Flask(__name__, 
    template_folder='../frontend', 
    static_folder='../frontend')

# Configuration
app.config.from_object(Config)
CORS(app)

# Database Initialize
db.init_app(app)

# Create all tables
with app.app_context():
    db.create_all()
    print("✅ Database tables created!")

# ============ HOME ROUTE ============

@app.route('/')
def home():
    return jsonify({'message': 'Smart Event Management System - Backend Running!'})

# ============ AUTHENTICATION ROUTES ============

@app.route('/api/register', methods=['POST'])
def register():
    """Naya user register kare"""
    try:
        data = request.json
        
        # Check if email already exists
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email already registered'}), 400
        
        # New user create karo
        user = User(
            name=data['name'],
            email=data['email'],
            password=data['password'],
            role=data.get('role', 'attendee')
        )
        
        db.session.add(user)
        db.session.commit()
        
        return jsonify({
            'message': 'Registration successful!',
            'user_id': user.id,
            'name': user.name
        }), 201
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/login', methods=['POST'])
def login():
    """User login kare"""
    try:
        data = request.json
        
        # User dhundo
        user = User.query.filter_by(email=data['email']).first()
        
        if not user or user.password != data['password']:
            return jsonify({'error': 'Invalid email or password'}), 401
        
        # JWT token banao
        token = jwt.encode(
            {'user_id': user.id, 'role': user.role},
            app.config['JWT_SECRET_KEY'],
            algorithm='HS256'
        )
        
        return jsonify({
            'message': 'Login successful!',
            'token': token,
            'user_id': user.id,
            'name': user.name,
            'role': user.role
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ EVENT ROUTES ============

@app.route('/api/events/create', methods=['POST'])
def create_event():
    """Event create karo"""
    try:
        data = request.json
        
        # QR Code banao
        event_data = f"{data['name']}-{datetime.now().timestamp()}"
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(event_data)
        qr.make(fit=True)
        
        # QR ko image mein convert karo
        qr_img = qr.make_image()
        buffered = io.BytesIO()
        qr_img.save(buffered, format="PNG")
        qr_base64 = base64.b64encode(buffered.getvalue()).decode()
        
        # Event banao
        event = Event(
            name=data['name'],
            description=data.get('description', ''),
            date=datetime.fromisoformat(data['date']),
            location=data.get('location', ''),
            capacity=int(data.get('capacity', 100)),
            organizer_id=data['organizer_id'],
            qr_code=qr_base64
        )
        
        db.session.add(event)
        db.session.commit()
        
        return jsonify({
            'message': 'Event created successfully!',
            'event_id': event.id,
            'qr_code': qr_base64
        }), 201
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/events', methods=['GET'])
def get_all_events():
    """Sab events dikhao"""
    try:
        events = Event.query.all()
        
        result = []
        for event in events:
            attendee_count = Registration.query.filter_by(event_id=event.id).count()
            present_count = Attendance.query.filter_by(event_id=event.id).count()
            
            result.append({
                'id': event.id,
                'name': event.name,
                'description': event.description,
                'date': event.date.isoformat(),
                'location': event.location,
                'capacity': event.capacity,
                'registered': attendee_count,
                'present': present_count,
                'qr_code': event.qr_code
            })
        
        return jsonify(result), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/events/<int:event_id>', methods=['GET'])
def get_event(event_id):
    """Ek specific event dhundo"""
    try:
        event = Event.query.get(event_id)
        
        if not event:
            return jsonify({'error': 'Event not found'}), 404
        
        attendee_count = Registration.query.filter_by(event_id=event_id).count()
        present_count = Attendance.query.filter_by(event_id=event_id).count()
        
        return jsonify({
            'id': event.id,
            'name': event.name,
            'description': event.description,
            'date': event.date.isoformat(),
            'location': event.location,
            'capacity': event.capacity,
            'registered': attendee_count,
            'present': present_count,
            'qr_code': event.qr_code
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ REGISTRATION ROUTES ============

@app.route('/api/register-event', methods=['POST'])
def register_event():
    """Event mein registration karo"""
    try:
        data = request.json
        
        # Check if already registered
        existing = Registration.query.filter_by(
            user_id=data['user_id'],
            event_id=data['event_id']
        ).first()
        
        if existing:
            return jsonify({'error': 'Already registered for this event'}), 400
        
        # Check event capacity
        event = Event.query.get(data['event_id'])
        if not event:
            return jsonify({'error': 'Event not found'}), 404
        
        current_registrations = Registration.query.filter_by(event_id=data['event_id']).count()
        
        if current_registrations >= event.capacity:
            return jsonify({'error': 'Event is full! No more registrations'}), 400
        
        # Registration create karo
        registration = Registration(
            user_id=data['user_id'],
            event_id=data['event_id']
        )
        
        db.session.add(registration)
        db.session.commit()
        
        # AI se attendance prediction karo
        attendance_prob = prediction_model.predict_attendance(
            data['user_id'],
            data['event_id']
        )
        
        return jsonify({
            'message': 'Registration successful!',
            'registration_id': registration.id,
            'predicted_attendance': round(attendance_prob * 100, 2)
        }), 201
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ CHECK-IN ROUTES ============

@app.route('/api/checkin', methods=['POST'])
def checkin():
    """Check-in karo event mein"""
    try:
        data = request.json
        
        # User aur event check karo
        user = User.query.get(data['user_id'])
        event = Event.query.get(data['event_id'])
        
        if not user or not event:
            return jsonify({'error': 'User or Event not found'}), 404
        
        # Check if duplicate check-in
        existing_checkin = Attendance.query.filter_by(
            user_id=data['user_id'],
            event_id=data['event_id']
        ).first()
        
        if existing_checkin:
            return jsonify({'error': 'Already checked in!'}), 400
        
        # Attendance record banao
        status = 'present'
        if datetime.utcnow() > event.date:
            status = 'late'
        
        attendance = Attendance(
            user_id=data['user_id'],
            event_id=data['event_id'],
            qr_code_scanned=data.get('qr_code', ''),
            status=status
        )
        
        db.session.add(attendance)
        db.session.commit()
        
        # ML model mein training data add karo
        prediction_model.add_training_data(
            data['user_id'],
            data['event_id'],
            True  # User attended
        )
        
        return jsonify({
            'message': 'Check-in successful!',
            'status': status,
            'attendance_id': attendance.id
        }), 201
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ ANALYTICS ROUTES ============

@app.route('/api/analytics/<int:event_id>', methods=['GET'])
def get_analytics(event_id):
    """Event ki analytics dikhao"""
    try:
        event = Event.query.get(event_id)
        
        if not event:
            return jsonify({'error': 'Event not found'}), 404
        
        total_registered = Registration.query.filter_by(event_id=event_id).count()
        total_present = Attendance.query.filter_by(event_id=event_id, status='present').count()
        total_late = Attendance.query.filter_by(event_id=event_id, status='late').count()
        total_absent = total_registered - (total_present + total_late)
        
        attendance_rate = (total_present / total_registered * 100) if total_registered > 0 else 0
        
        return jsonify({
            'event_id': event_id,
            'event_name': event.name,
            'total_registered': total_registered,
            'total_present': total_present,
            'total_late': total_late,
            'total_absent': total_absent,
            'attendance_rate': round(attendance_rate, 2),
            'capacity': event.capacity
        }), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ ERROR HANDLING ============

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Route not found'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Server error'}), 500

# ============ RUN APP ============

if __name__ == '__main__':
    print("🚀 Starting Smart Event Management System...")
    print("📍 Open browser: http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
