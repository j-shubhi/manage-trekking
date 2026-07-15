import os
from datetime import datetime, date, timedelta
from app import app
from models import db, User, Trek, Booking

def initialize_database():
    with app.app_context():
        # Create database and tables
        print("Creating tables...")
        db.create_all()
        
        # Check if admin already exists
        admin = User.query.filter_by(role='admin').first()
        if not admin:
            print("Seeding admin user...")
            admin_user = User(
                username='admin',
                email='admin@trekking.com',
                role='admin',
                is_approved=True,
                is_blacklisted=False,
                contact_details='Admin Office: +1-555-0199'
            )
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            
            # Seed staff members
            print("Seeding staff users...")
            staff1 = User(
                username='amit_guide',
                email='amit@guide.com',
                role='staff',
                is_approved=True,
                is_blacklisted=False,
                contact_details='Phone: +91-9876543210, Cert: Wilderness First Responder'
            )
            staff1.set_password('staff123')
            db.session.add(staff1)

            staff2 = User(
                username='priya_guide',
                email='priya@guide.com',
                role='staff',
                is_approved=True,
                is_blacklisted=False,
                contact_details='Phone: +91-9876543211, Cert: Mount Guide Level 2'
            )
            staff2.set_password('staff123')
            db.session.add(staff2)

            staff3 = User(
                username='rajesh_guide',
                email='rajesh@guide.com',
                role='staff',
                is_approved=False,  # Needs approval
                is_blacklisted=False,
                contact_details='Phone: +91-9876543212, Cert: Basic Mountaineering'
            )
            staff3.set_password('staff123')
            db.session.add(staff3)
            
            # Seed trekkers
            print("Seeding trekkers...")
            trekker1 = User(
                username='arjun_trek',
                email='arjun@trekker.com',
                role='trekker',
                is_approved=True,
                is_blacklisted=False,
                contact_details='Phone: +91-9998887770'
            )
            trekker1.set_password('trek123')
            db.session.add(trekker1)

            trekker2 = User(
                username='divya_trek',
                email='divya@trekker.com',
                role='trekker',
                is_approved=True,
                is_blacklisted=False,
                contact_details='Phone: +91-9998887771'
            )
            trekker2.set_password('trek123')
            db.session.add(trekker2)

            trekker_blocked = User(
                username='rohit_blocked',
                email='rohit@blocked.com',
                role='trekker',
                is_approved=True,
                is_blacklisted=True,  # Blacklisted
                contact_details='Phone: +91-9998887772'
            )
            trekker_blocked.set_password('trek123')
            db.session.add(trekker_blocked)

            # Flush to get IDs
            db.session.commit()
            
            # Seed treks
            print("Seeding treks...")
            t1 = Trek(
                name='Himalayan Valley Trek',
                location='Himachal Pradesh, India',
                difficulty='Moderate',
                duration=6,
                max_slots=15,
                available_slots=13,  # 2 booked
                assigned_staff_id=staff1.id,
                status='Open',
                start_date=date.today() + timedelta(days=30),
                end_date=date.today() + timedelta(days=36),
                price=350.0,
                description='A beautiful trek through dense pine forests, alpine meadows, and scenic snowcapped peaks.'
            )
            db.session.add(t1)

            t2 = Trek(
                name='Alpine Lakes Explorer',
                location='Swiss Alps',
                difficulty='Hard',
                duration=8,
                max_slots=10,
                available_slots=9,  # 1 booked
                assigned_staff_id=staff2.id,
                status='Open',
                start_date=date.today() + timedelta(days=45),
                end_date=date.today() + timedelta(days=53),
                price=799.0,
                description='Challenging mountain route crossing high passes and visiting pristine crystal clear alpine lakes.'
            )
            db.session.add(t2)

            t3 = Trek(
                name='Easy Green Trails',
                location='Western Ghats, India',
                difficulty='Easy',
                duration=2,
                max_slots=25,
                available_slots=25,
                assigned_staff_id=None,  # No staff assigned yet
                status='Pending',
                start_date=date.today() + timedelta(days=15),
                end_date=date.today() + timedelta(days=17),
                price=99.0,
                description='A short and rejuvenating trek perfect for beginners and families who love nature walks.'
            )
            db.session.add(t3)

            t4 = Trek(
                name='Everest Base Camp Express',
                location='Nepal',
                difficulty='Hard',
                duration=12,
                max_slots=12,
                available_slots=12,
                assigned_staff_id=staff1.id,
                status='Closed',
                start_date=date.today() + timedelta(days=60),
                end_date=date.today() + timedelta(days=72),
                price=1499.0,
                description='Experience the ultimate Himalayan adventure trek up to the base of Mount Everest.'
            )
            db.session.add(t4)
            
            # Commit treks to get IDs
            db.session.commit()
            
            # Seed bookings
            print("Seeding bookings...")
            b1 = Booking(
                user_id=trekker1.id,
                trek_id=t1.id,
                booking_date=datetime.now() - timedelta(days=5),
                status='Booked',
                payment_status='Paid'
            )
            db.session.add(b1)

            b2 = Booking(
                user_id=trekker2.id,
                trek_id=t1.id,
                booking_date=datetime.now() - timedelta(days=4),
                status='Booked',
                payment_status='Paid'
            )
            db.session.add(b2)

            b3 = Booking(
                user_id=trekker1.id,
                trek_id=t2.id,
                booking_date=datetime.now() - timedelta(days=2),
                status='Booked',
                payment_status='Paid'
            )
            db.session.add(b3)

            # Historical completed booking
            history_trek = Trek(
                name='Old Summer Trail',
                location='Rocky Mountains',
                difficulty='Moderate',
                duration=4,
                max_slots=10,
                available_slots=8,
                assigned_staff_id=staff1.id,
                status='Completed',
                start_date=date.today() - timedelta(days=20),
                end_date=date.today() - timedelta(days=16),
                price=199.0,
                description='Completed trek route from earlier this season.'
            )
            db.session.add(history_trek)
            db.session.commit()

            b_history = Booking(
                user_id=trekker2.id,
                trek_id=history_trek.id,
                booking_date=datetime.now() - timedelta(days=22),
                status='Completed',
                payment_status='Paid'
            )
            db.session.add(b_history)
            db.session.commit()

            print("Database successfully seeded!")
        else:
            print("Database already seeded with admin user.")

if __name__ == '__main__':
    initialize_database()
