const API_URL = 'http://localhost:5000/api';
let currentUser = null;
let currentToken = null;
let currentRole = null;

// ============ PAGE NAVIGATION ============

function showPage(pageName) {
    // Sab pages hide kar
    document.querySelectorAll('.page').forEach(page => {
        page.classList.remove('active');
    });
    
    // Selected page show kar
    const targetPage = document.getElementById(pageName);
    if (targetPage) {
        targetPage.classList.add('active');
    }
    
    // Agar events page to hai to events load kar
    if (pageName === 'events') {
        loadEvents();
    }
}

// ============ REGISTRATION ============

async function registerUser(event) {
    event.preventDefault();
    
    const name = document.getElementById('reg-name').value;
    const email = document.getElementById('reg-email').value;
    const password = document.getElementById('reg-password').value;
    
    try {
        const response = await fetch(`${API_URL}/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                name, 
                email, 
                password,
                role: 'attendee'
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            alert('✅ Registration successful! Please login.');
            document.querySelector('#register form').reset();
            showPage('login');
        } else {
            alert('❌ Error: ' + data.error);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('❌ Connection error!');
    }
}

// ============ LOGIN ============

async function loginUser(event) {
    event.preventDefault();
    
    const email = document.getElementById('login-email').value;
    const password = document.getElementById('login-password').value;
    
    try {
        const response = await fetch(`${API_URL}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentUser = data.user_id;
            currentToken = data.token;
            currentRole = data.role;
            
            // Local storage mein save kar
            localStorage.setItem('token', currentToken);
            localStorage.setItem('userId', currentUser);
            localStorage.setItem('role', currentRole);
            
            alert('✅ Login successful!');
            document.querySelector('#login form').reset();
            showPage('home');
        } else {
            alert('❌ ' + data.error);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('❌ Connection error!');
    }
}

// ============ LOGOUT ============

function logout() {
    currentUser = null;
    currentToken = null;
    currentRole = null;
    localStorage.clear();
    
    alert('✅ Logged out!');
    showPage('home');
}

// ============ CREATE EVENT ============

async function createEvent(event) {
    event.preventDefault();
    
    if (!currentUser) {
        alert('❌ Please login first!');
        return;
    }
    
    const name = document.getElementById('event-name').value;
    const description = document.getElementById('event-desc').value;
    const date = document.getElementById('event-date').value;
    const location = document.getElementById('event-location').value;
    const capacity = document.getElementById('event-capacity').value;
    
    try {
        const response = await fetch(`${API_URL}/events/create`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                name,
                description,
                date,
                location,
                capacity: parseInt(capacity),
                organizer_id: currentUser
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            alert('✅ Event created successfully!');
            document.querySelector('#create-event form').reset();
            showPage('events');
            loadEvents();
        } else {
            alert('❌ ' + data.error);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('❌ Connection error!');
    }
}

// ============ LOAD EVENTS ============

async function loadEvents() {
    try {
        const response = await fetch(`${API_URL}/events`);
        const events = await response.json();
        
        const eventsList = document.getElementById('events-list');
        
        if (events.length === 0) {
            eventsList.innerHTML = '<p style="text-align: center; grid-column: 1/-1; padding: 40px;">No events found</p>';
            return;
        }
        
        eventsList.innerHTML = '';
        
        events.forEach(event => {
            const eventDate = new Date(event.date);
            const eventCard = document.createElement('div');
            eventCard.className = 'event-card';
            
            const registered = event.registered || 0;
            const capacity = event.capacity || 100;
            const occupancy = Math.round((registered / capacity) * 100);
            
            eventCard.innerHTML = `
                <h3>${event.name}</h3>
                <p><strong>📅 Date:</strong> ${eventDate.toLocaleString()}</p>
                <p><strong>📍 Location:</strong> ${event.location || 'Not specified'}</p>
                <p><strong>📊 Registered:</strong> ${registered}/${capacity} (${occupancy}%)</p>
                <p style="color: #999; font-size: 13px; margin-top: 10px;">${event.description || ''}</p>
                <button class="btn btn-primary" onclick="registerForEvent(${event.id})">Register</button>
            `;
            
            eventsList.appendChild(eventCard);
        });
    } catch (error) {
        console.error('Error loading events:', error);
        document.getElementById('events-list').innerHTML = '<p style="text-align: center; grid-column: 1/-1; color: white;">Failed to load events</p>';
    }
}

// ============ REGISTER FOR EVENT ============

async function registerForEvent(eventId) {
    if (!currentUser) {
        alert('❌ Please login first!');
        showPage('login');
        return;
    }
    
    try {
        const response = await fetch(`${API_URL}/register-event`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                user_id: currentUser,
                event_id: eventId
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            alert(`✅ Registration successful!\n📊 Predicted attendance: ${data.predicted_attendance}%`);
            loadEvents();
        } else {
            alert('❌ ' + data.error);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('❌ Registration failed!');
    }
}

// ============ CHECK-IN ============

async function checkIn(eventId) {
    if (!currentUser) {
        alert('❌ Please login first!');
        return;
    }
    
    try {
        const response = await fetch(`${API_URL}/checkin`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${currentToken}`
            },
            body: JSON.stringify({
                user_id: currentUser,
                event_id: eventId,
                qr_code: 'scanned'
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            alert(`✅ Check-in successful! Status: ${data.status}`);
        } else {
            alert('❌ ' + data.error);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('❌ Check-in failed!');
    }
}

// ============ LOAD ANALYTICS ============

async function loadAnalytics(eventId) {
    try {
        const response = await fetch(`${API_URL}/analytics/${eventId}`);
        const analytics = await response.json();
        
        document.getElementById('stat-registered').textContent = analytics.total_registered;
        document.getElementById('stat-present').textContent = analytics.total_present;
        document.getElementById('stat-late').textContent = analytics.total_late;
        document.getElementById('stat-absent').textContent = analytics.total_absent;
        
        showPage('analytics');
    } catch (error) {
        console.error('Error loading analytics:', error);
        alert('❌ Failed to load analytics!');
    }
}

// ============ PAGE LOAD ============

window.addEventListener('load', () => {
    // Check if already logged in
    const token = localStorage.getItem('token');
    if (token) {
        currentUser = localStorage.getItem('userId');
        currentToken = token;
        currentRole = localStorage.getItem('role');
    }
});
