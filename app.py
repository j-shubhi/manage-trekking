import os
from datetime import datetime, date
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Trek, Booking

app = Flask(__name__)
app.config['SECRET_KEY'] = 'trekking-super-secret-key-9988'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///trekking.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Middleware to check blacklisted users
@app.before_request
def check_blacklisted():
    if current_user.is_authenticated:
        # Reload user to get latest DB status
        user = User.query.get(current_user.id)
        if user and user.is_blacklisted:
            logout_user()
            flash('Your account has been deactivated or blacklisted by the administrator.', 'danger')
            return redirect(url_for('login'))

# Custom context processor to format date and price
@app.context_processor
def inject_helpers():
    def format_date(d):
        if isinstance(d, (date, datetime)):
            return d.strftime('%d %b %Y')
        return d
    return dict(format_date=format_date)

# ----------------- HOMEPAGE / SEARCH -----------------
@app.route('/')
def home():
    difficulty = request.args.get('difficulty', '')
    location = request.args.get('location', '')
    search_query = request.args.get('q', '')

    query = Trek.query.filter(Trek.status == 'Open')

    if difficulty:
        query = query.filter(Trek.difficulty == difficulty)
    if location:
        query = query.filter(Trek.location.ilike(f'%{location}%'))
    if search_query:
        query = query.filter((Trek.name.ilike(f'%{search_query}%')) | (Trek.location.ilike(f'%{search_query}%')))

    treks = query.all()
    return render_template('home.html', treks=treks, difficulty=difficulty, location=location, q=search_query)


# ----------------- AUTHENTICATION -----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard_redirect'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            if user.is_blacklisted:
                flash('Your account is deactivated.', 'danger')
                return redirect(url_for('login'))
                
            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('dashboard_redirect'))
        else:
            flash('Invalid username or password.', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard_redirect'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        role = request.form.get('role')
        contact_details = request.form.get('contact_details')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')
            
        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash('Username or Email already registered.', 'danger')
            return render_template('register.html')
            
        is_approved = True
        if role == 'staff':
            is_approved = False  # Staff needs admin approval
            
        new_user = User(
            username=username,
            email=email,
            role=role,
            is_approved=is_approved,
            contact_details=contact_details
        )
        new_user.set_password(password)
        
        db.session.add(new_user)
        db.session.commit()
        
        if role == 'staff':
            flash('Registration successful! Please wait for Admin approval before logging in.', 'info')
            return redirect(url_for('login'))
        else:
            login_user(new_user)
            flash('Registration successful! Welcome to Trekking Management.', 'success')
            return redirect(url_for('dashboard_redirect'))
            
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def dashboard_redirect():
    if current_user.role == 'admin':
        return redirect(url_for('admin_dashboard'))
    elif current_user.role == 'staff':
        if not current_user.is_approved:
            return redirect(url_for('pending_approval'))
        return redirect(url_for('staff_dashboard'))
    else:
        return redirect(url_for('user_dashboard'))

@app.route('/pending-approval')
@login_required
def pending_approval():
    if current_user.role == 'staff' and current_user.is_approved:
        return redirect(url_for('staff_dashboard'))
    return render_template('pending_approval.html')


# ----------------- ADMIN DASHBOARD & MANAGEMENT -----------------
@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'admin':
        abort(403)
        
    total_treks = Trek.query.count()
    total_users = User.query.filter_by(role='trekker').count()
    total_staff = User.query.filter_by(role='staff').count()
    total_bookings = Booking.query.count()
    
    # Simple search parameters
    search_staff = request.args.get('q_staff', '')
    search_user = request.args.get('q_user', '')
    search_trek = request.args.get('q_trek', '')
    
    staff_query = User.query.filter_by(role='staff')
    if search_staff:
        staff_query = staff_query.filter(
            (User.username.ilike(f'%{search_staff}%')) | 
            (User.id == search_staff)
        )
    staff_list = staff_query.all()
    
    user_query = User.query.filter_by(role='trekker')
    if search_user:
        user_query = user_query.filter(
            (User.username.ilike(f'%{search_user}%')) | 
            (User.id == search_user)
        )
    user_list = user_query.all()
    
    trek_query = Trek.query
    if search_trek:
        trek_query = trek_query.filter(
            (Trek.name.ilike(f'%{search_trek}%')) | 
            (Trek.id == search_trek)
        )
    trek_list = trek_query.all()
    
    all_bookings = Booking.query.order_by(Booking.booking_date.desc()).all()
    
    return render_template(
        'admin_dashboard.html',
        total_treks=total_treks,
        total_users=total_users,
        total_staff=total_staff,
        total_bookings=total_bookings,
        staff_list=staff_list,
        user_list=user_list,
        trek_list=trek_list,
        bookings=all_bookings,
        q_staff=search_staff,
        q_user=search_user,
        q_trek=search_trek
    )

@app.route('/admin/trek/create', methods=['GET', 'POST'])
@login_required
def create_trek():
    if current_user.role != 'admin':
        abort(403)
        
    staff_members = User.query.filter_by(role='staff', is_approved=True, is_blacklisted=False).all()
    
    if request.method == 'POST':
        name = request.form.get('name')
        location = request.form.get('location')
        difficulty = request.form.get('difficulty')
        duration = int(request.form.get('duration'))
        max_slots = int(request.form.get('max_slots'))
        assigned_staff_id = request.form.get('assigned_staff_id')
        status = request.form.get('status', 'Pending')
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        price = float(request.form.get('price'))
        description = request.form.get('description')
        
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        
        staff_id = int(assigned_staff_id) if assigned_staff_id else None
        
        new_trek = Trek(
            name=name,
            location=location,
            difficulty=difficulty,
            duration=duration,
            max_slots=max_slots,
            available_slots=max_slots,
            assigned_staff_id=staff_id,
            status=status,
            start_date=start_date,
            end_date=end_date,
            price=price,
            description=description
        )
        db.session.add(new_trek)
        db.session.commit()
        
        flash('Trek route created successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
        
    return render_template('trek_form.html', action='Create', staff_members=staff_members)

@app.route('/admin/trek/edit/<int:trek_id>', methods=['GET', 'POST'])
@login_required
def edit_trek(trek_id):
    if current_user.role != 'admin':
        abort(403)
        
    trek = Trek.query.get_or_404(trek_id)
    staff_members = User.query.filter_by(role='staff', is_approved=True, is_blacklisted=False).all()
    
    if request.method == 'POST':
        trek.name = request.form.get('name')
        trek.location = request.form.get('location')
        trek.difficulty = request.form.get('difficulty')
        trek.duration = int(request.form.get('duration'))
        
        old_max = trek.max_slots
        new_max = int(request.form.get('max_slots'))
        booked_slots = old_max - trek.available_slots
        
        if new_max < booked_slots:
            flash(f'Cannot set max slots to {new_max} because {booked_slots} slots are already booked.', 'danger')
            return render_template('trek_form.html', action='Edit', trek=trek, staff_members=staff_members)
            
        trek.max_slots = new_max
        trek.available_slots = new_max - booked_slots
        
        assigned_staff_id = request.form.get('assigned_staff_id')
        trek.assigned_staff_id = int(assigned_staff_id) if assigned_staff_id else None
        
        trek.status = request.form.get('status')
        
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        trek.start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        trek.end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        
        trek.price = float(request.form.get('price'))
        trek.description = request.form.get('description')
        
        db.session.commit()
        flash('Trek details updated successfully.', 'success')
        return redirect(url_for('admin_dashboard'))
        
    return render_template('trek_form.html', action='Edit', trek=trek, staff_members=staff_members)

@app.route('/admin/trek/delete/<int:trek_id>', methods=['POST'])
@login_required
def delete_trek(trek_id):
    if current_user.role != 'admin':
        abort(403)
        
    trek = Trek.query.get_or_404(trek_id)
    db.session.delete(trek)
    db.session.commit()
    flash('Trek deleted successfully.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/staff/approve/<int:user_id>', methods=['POST'])
@login_required
def approve_staff(user_id):
    if current_user.role != 'admin':
        abort(403)
        
    staff = User.query.get_or_404(user_id)
    if staff.role == 'staff':
        staff.is_approved = True
        db.session.commit()
        flash(f'Staff {staff.username} approved successfully.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/staff/blacklist/<int:user_id>', methods=['POST'])
@login_required
def blacklist_staff(user_id):
    if current_user.role != 'admin':
        abort(403)
        
    staff = User.query.get_or_404(user_id)
    if staff.role == 'staff':
        staff.is_blacklisted = not staff.is_blacklisted
        db.session.commit()
        action = "blacklisted/deactivated" if staff.is_blacklisted else "activated"
        flash(f'Staff {staff.username} has been {action}.', 'warning')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/user/blacklist/<int:user_id>', methods=['POST'])
@login_required
def blacklist_user(user_id):
    if current_user.role != 'admin':
        abort(403)
        
    user = User.query.get_or_404(user_id)
    if user.role == 'trekker':
        user.is_blacklisted = not user.is_blacklisted
        db.session.commit()
        action = "blacklisted/deactivated" if user.is_blacklisted else "activated"
        flash(f'User {user.username} has been {action}.', 'warning')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/trek/assign/<int:trek_id>', methods=['POST'])
@login_required
def assign_staff(trek_id):
    if current_user.role != 'admin':
        abort(403)
        
    trek = Trek.query.get_or_404(trek_id)
    staff_id = request.form.get('staff_id')
    trek.assigned_staff_id = int(staff_id) if staff_id else None
    db.session.commit()
    flash(f'Staff assigned to trek {trek.name} successfully.', 'success')
    return redirect(url_for('admin_dashboard'))


# ----------------- TREK STAFF DASHBOARD -----------------
@app.route('/staff/dashboard')
@login_required
def staff_dashboard():
    if current_user.role != 'staff' or not current_user.is_approved:
        abort(403)
        
    assigned_treks = Trek.query.filter_by(assigned_staff_id=current_user.id).all()
    return render_template('staff_dashboard.html', treks=assigned_treks)

@app.route('/staff/trek/update/<int:trek_id>', methods=['POST'])
@login_required
def staff_update_trek(trek_id):
    if current_user.role != 'staff' or not current_user.is_approved:
        abort(403)
        
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != current_user.id:
        abort(403)
        
    new_slots = request.form.get('available_slots')
    new_status = request.form.get('status')
    
    if new_slots is not None:
        slots = int(new_slots)
        booked_slots = trek.max_slots - trek.available_slots
        if slots + booked_slots > trek.max_slots:
            flash(f'Total slots cannot exceed max slots ({trek.max_slots}). Please adjust max slots via Admin.', 'danger')
            return redirect(url_for('staff_dashboard'))
        trek.available_slots = slots
        
    if new_status:
        trek.status = new_status
        
    db.session.commit()
    flash('Trek updated successfully.', 'success')
    return redirect(url_for('staff_dashboard'))

@app.route('/staff/trek/participants/<int:trek_id>')
@login_required
def view_participants(trek_id):
    if current_user.role != 'staff' or not current_user.is_approved:
        abort(403)
        
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != current_user.id:
        abort(403)
        
    bookings = Booking.query.filter_by(trek_id=trek.id).all()
    return render_template('participants.html', trek=trek, bookings=bookings)

@app.route('/staff/trek/status/<int:trek_id>', methods=['POST'])
@login_required
def update_trek_status(trek_id):
    if current_user.role != 'staff' or not current_user.is_approved:
        abort(403)
        
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != current_user.id:
        abort(403)
        
    status = request.form.get('status')
    if status in ['Open', 'Closed', 'Completed', 'Ongoing']:
        trek.status = status
        
        # If status is Completed, also update all active bookings of this trek to Completed
        if status == 'Completed':
            for booking in trek.bookings:
                if booking.status == 'Booked':
                    booking.status = 'Completed'
                    
        db.session.commit()
        flash(f'Trek status updated to {status}.', 'success')
    else:
        flash('Invalid status value.', 'danger')
        
    return redirect(url_for('staff_dashboard'))


# ----------------- USER (TREKKER) DASHBOARD -----------------
@app.route('/trekker/dashboard')
@login_required
def user_dashboard():
    if current_user.role != 'trekker':
        abort(403)
        
    # Get user bookings
    my_bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.booking_date.desc()).all()
    
    # Available/Open treks for browsing
    difficulty = request.args.get('difficulty', '')
    location = request.args.get('location', '')
    search_query = request.args.get('q', '')

    query = Trek.query.filter(Trek.status == 'Open')

    if difficulty:
        query = query.filter(Trek.difficulty == difficulty)
    if location:
        query = query.filter(Trek.location.ilike(f'%{location}%'))
    if search_query:
        query = query.filter((Trek.name.ilike(f'%{search_query}%')) | (Trek.location.ilike(f'%{search_query}%')))

    available_treks = query.all()
    
    return render_template(
        'user_dashboard.html',
        bookings=my_bookings,
        available_treks=available_treks,
        difficulty=difficulty,
        location=location,
        q=search_query
    )

@app.route('/trekker/book/<int:trek_id>', methods=['POST'])
@login_required
def book_trek(trek_id):
    if current_user.role != 'trekker':
        abort(403)
        
    trek = Trek.query.get_or_404(trek_id)
    
    # Checks
    if trek.status != 'Open':
        flash('This trek is not open for booking.', 'danger')
        return redirect(url_for('user_dashboard'))
        
    if trek.available_slots <= 0:
        flash('No slots available for this trek.', 'danger')
        return redirect(url_for('user_dashboard'))
        
    # Prevent duplicate bookings (active booking)
    existing_booking = Booking.query.filter_by(
        user_id=current_user.id,
        trek_id=trek_id,
        status='Booked'
    ).first()
    
    if existing_booking:
        flash('You have already booked this trek.', 'warning')
        return redirect(url_for('user_dashboard'))
        
    # Complete booking
    booking = Booking(
        user_id=current_user.id,
        trek_id=trek.id,
        status='Booked',
        payment_status='Paid'
    )
    trek.available_slots -= 1
    
    db.session.add(booking)
    db.session.commit()
    
    flash(f'Trek "{trek.name}" booked successfully!', 'success')
    return redirect(url_for('user_dashboard'))

@app.route('/trekker/booking/cancel/<int:booking_id>', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    if current_user.role != 'trekker':
        abort(403)
        
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        abort(403)
        
    if booking.status != 'Booked':
        flash('This booking cannot be cancelled.', 'danger')
        return redirect(url_for('user_dashboard'))
        
    # Cancel and release slot
    booking.status = 'Cancelled'
    trek = Trek.query.get(booking.trek_id)
    if trek:
        trek.available_slots += 1
        
    db.session.commit()
    flash(f'Booking for "{trek.name}" cancelled successfully.', 'warning')
    return redirect(url_for('user_dashboard'))


# ----------------- USER PROFILE -----------------
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        email = request.form.get('email')
        contact_details = request.form.get('contact_details')
        new_password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Check if email is already taken
        existing_user = User.query.filter(User.email == email, User.id != current_user.id).first()
        if existing_user:
            flash('Email is already registered.', 'danger')
            return render_template('profile.html')
            
        current_user.email = email
        current_user.contact_details = contact_details
        
        if new_password:
            if new_password != confirm_password:
                flash('Passwords do not match.', 'danger')
                return render_template('profile.html')
            current_user.set_password(new_password)
            
        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('dashboard_redirect'))
        
    return render_template('profile.html')


# ----------------- JSON API ENDPOINTS -----------------
# Treks API
@app.route('/api/treks', methods=['GET', 'POST'])
def api_treks():
    if request.method == 'GET':
        treks = Trek.query.all()
        return jsonify([{
            'id': t.id,
            'name': t.name,
            'location': t.location,
            'difficulty': t.difficulty,
            'duration': t.duration,
            'max_slots': t.max_slots,
            'available_slots': t.available_slots,
            'assigned_staff_id': t.assigned_staff_id,
            'status': t.status,
            'start_date': str(t.start_date),
            'end_date': str(t.end_date),
            'price': t.price,
            'description': t.description
        } for t in treks])
        
    elif request.method == 'POST':
        # Admin check can be bypassed or implemented via token, let's do simple validation
        data = request.json
        if not data:
            return jsonify({'error': 'No input data provided'}), 400
            
        try:
            start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
            end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
            
            trek = Trek(
                name=data['name'],
                location=data['location'],
                difficulty=data['difficulty'],
                duration=int(data['duration']),
                max_slots=int(data['max_slots']),
                available_slots=int(data['max_slots']),
                assigned_staff_id=data.get('assigned_staff_id'),
                status=data.get('status', 'Pending'),
                start_date=start_date,
                end_date=end_date,
                price=float(data['price']),
                description=data.get('description')
            )
            db.session.add(trek)
            db.session.commit()
            return jsonify({'message': 'Trek created', 'id': trek.id}), 201
        except Exception as e:
            return jsonify({'error': str(e)}), 400

@app.route('/api/treks/<int:trek_id>', methods=['GET', 'PUT', 'DELETE'])
def api_trek_detail(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    
    if request.method == 'GET':
        return jsonify({
            'id': trek.id,
            'name': trek.name,
            'location': trek.location,
            'difficulty': trek.difficulty,
            'duration': trek.duration,
            'max_slots': trek.max_slots,
            'available_slots': trek.available_slots,
            'assigned_staff_id': trek.assigned_staff_id,
            'status': trek.status,
            'start_date': str(trek.start_date),
            'end_date': str(trek.end_date),
            'price': trek.price,
            'description': trek.description
        })
        
    elif request.method == 'PUT':
        data = request.json
        if not data:
            return jsonify({'error': 'No input data provided'}), 400
            
        try:
            if 'name' in data: trek.name = data['name']
            if 'location' in data: trek.location = data['location']
            if 'difficulty' in data: trek.difficulty = data['difficulty']
            if 'duration' in data: trek.duration = int(data['duration'])
            if 'max_slots' in data:
                old_max = trek.max_slots
                new_max = int(data['max_slots'])
                booked = old_max - trek.available_slots
                trek.max_slots = new_max
                trek.available_slots = new_max - booked
            if 'assigned_staff_id' in data: trek.assigned_staff_id = data['assigned_staff_id']
            if 'status' in data: trek.status = data['status']
            if 'start_date' in data: trek.start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
            if 'end_date' in data: trek.end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
            if 'price' in data: trek.price = float(data['price'])
            if 'description' in data: trek.description = data['description']
            
            db.session.commit()
            return jsonify({'message': 'Trek updated'})
        except Exception as e:
            return jsonify({'error': str(e)}), 400
            
    elif request.method == 'DELETE':
        db.session.delete(trek)
        db.session.commit()
        return jsonify({'message': 'Trek deleted'})

# Users API
@app.route('/api/users', methods=['GET', 'POST'])
def api_users():
    if request.method == 'GET':
        users = User.query.all()
        return jsonify([{
            'id': u.id,
            'username': u.username,
            'email': u.email,
            'role': u.role,
            'is_approved': u.is_approved,
            'is_blacklisted': u.is_blacklisted,
            'contact_details': u.contact_details
        } for u in users])
        
    elif request.method == 'POST':
        data = request.json
        if not data:
            return jsonify({'error': 'No input data provided'}), 400
        try:
            user = User(
                username=data['username'],
                email=data['email'],
                role=data['role'],
                is_approved=data.get('is_approved', True),
                contact_details=data.get('contact_details')
            )
            user.set_password(data['password'])
            db.session.add(user)
            db.session.commit()
            return jsonify({'message': 'User created', 'id': user.id}), 201
        except Exception as e:
            return jsonify({'error': str(e)}), 400

@app.route('/api/users/<int:user_id>', methods=['GET', 'PUT', 'DELETE'])
def api_user_detail(user_id):
    user = User.query.get_or_404(user_id)
    
    if request.method == 'GET':
        return jsonify({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role,
            'is_approved': user.is_approved,
            'is_blacklisted': user.is_blacklisted,
            'contact_details': user.contact_details
        })
        
    elif request.method == 'PUT':
        data = request.json
        if not data:
            return jsonify({'error': 'No input data provided'}), 400
        try:
            if 'username' in data: user.username = data['username']
            if 'email' in data: user.email = data['email']
            if 'role' in data: user.role = data['role']
            if 'is_approved' in data: user.is_approved = data['is_approved']
            if 'is_blacklisted' in data: user.is_blacklisted = data['is_blacklisted']
            if 'contact_details' in data: user.contact_details = data['contact_details']
            if 'password' in data: user.set_password(data['password'])
            
            db.session.commit()
            return jsonify({'message': 'User updated'})
        except Exception as e:
            return jsonify({'error': str(e)}), 400
            
    elif request.method == 'DELETE':
        if user.role == 'admin':
            return jsonify({'error': 'Cannot delete admin'}), 400
        db.session.delete(user)
        db.session.commit()
        return jsonify({'message': 'User deleted'})

# Bookings API
@app.route('/api/bookings', methods=['GET', 'POST'])
def api_bookings():
    if request.method == 'GET':
        bookings = Booking.query.all()
        return jsonify([{
            'id': b.id,
            'user_id': b.user_id,
            'trek_id': b.trek_id,
            'booking_date': str(b.booking_date),
            'status': b.status,
            'payment_status': b.payment_status
        } for b in bookings])
        
    elif request.method == 'POST':
        data = request.json
        if not data:
            return jsonify({'error': 'No input data provided'}), 400
        try:
            trek = Trek.query.get(data['trek_id'])
            if not trek:
                return jsonify({'error': 'Trek not found'}), 404
            if trek.available_slots <= 0:
                return jsonify({'error': 'No slots available'}), 400
                
            booking = Booking(
                user_id=data['user_id'],
                trek_id=data['trek_id'],
                status=data.get('status', 'Booked'),
                payment_status=data.get('payment_status', 'Paid')
            )
            trek.available_slots -= 1
            db.session.add(booking)
            db.session.commit()
            return jsonify({'message': 'Booking created', 'id': booking.id}), 201
        except Exception as e:
            return jsonify({'error': str(e)}), 400

@app.route('/api/bookings/<int:booking_id>', methods=['GET', 'PUT', 'DELETE'])
def api_booking_detail(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    
    if request.method == 'GET':
        return jsonify({
            'id': booking.id,
            'user_id': booking.user_id,
            'trek_id': booking.trek_id,
            'booking_date': str(booking.booking_date),
            'status': booking.status,
            'payment_status': booking.payment_status
        })
        
    elif request.method == 'PUT':
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        try:
            if 'status' in data:
                old_status = booking.status
                new_status = data['status']
                if old_status == 'Booked' and new_status == 'Cancelled':
                    trek = Trek.query.get(booking.trek_id)
                    if trek:
                        trek.available_slots += 1
                elif old_status == 'Cancelled' and new_status == 'Booked':
                    trek = Trek.query.get(booking.trek_id)
                    if trek and trek.available_slots > 0:
                        trek.available_slots -= 1
                    else:
                        return jsonify({'error': 'No slots available to re-book'}), 400
                booking.status = new_status
            if 'payment_status' in data:
                booking.payment_status = data['payment_status']
                
            db.session.commit()
            return jsonify({'message': 'Booking updated'})
        except Exception as e:
            return jsonify({'error': str(e)}), 400
            
    elif request.method == 'DELETE':
        db.session.delete(booking)
        db.session.commit()
        return jsonify({'message': 'Booking deleted'})

if __name__ == '__main__':
    app.run(port=5000, debug=True)
