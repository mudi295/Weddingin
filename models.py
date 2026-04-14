from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    full_name = db.Column(db.String(100), nullable=True)
    invitation = db.relationship('Invitation', backref='user', uselist=False, cascade="all, delete-orphan")

class Theme(db.Model):
    id = db.Column(db.String(50), primary_key=True) 
    name = db.Column(db.String(100), nullable=False)
    tag = db.Column(db.String(50))
    img = db.Column(db.String(500)) 
    price = db.Column(db.Integer, default=0)
    is_premium = db.Column(db.Boolean, default=False)

class Invitation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True)
    
    # Data Mempelai
    bride_name = db.Column(db.String(100))
    groom_name = db.Column(db.String(100))
    bride_parents = db.Column(db.String(200)) 
    groom_parents = db.Column(db.String(200)) 
    
    # Waktu & Lokasi
    wedding_date = db.Column(db.String(50))
    wedding_time = db.Column(db.String(20))
    location_name = db.Column(db.String(200))
    maps_url = db.Column(db.Text)
    
    # Tema & Visual
    theme_name = db.Column(db.String(50))
    hero_img = db.Column(db.String(500))    
    couple_img = db.Column(db.String(500))  
    groom_img = db.Column(db.String(500))   
    bride_img = db.Column(db.String(500))   
    
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    is_paid = db.Column(db.Boolean, default=False)
    payment_proof = db.Column(db.String(500))

    # --- FITUR BARU BISNIS ---
    tier = db.Column(db.String(20), default='Basic') # Basic, Premium, Unlimited
    guest_limit = db.Column(db.Integer, default=150) # Limit kuota tamu
    pending_tier = db.Column(db.String(20))
    
    # Relasi ke Guest
    guests = db.relationship('Guest', backref='invitation', cascade="all, delete-orphan")

class Guest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    invitation_id = db.Column(db.Integer, db.ForeignKey('invitation.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    # is_opened untuk statistik client (tahu tamu mana yang sudah buka link)
    is_opened = db.Column(db.Boolean, default=False)