import os
from werkzeug.utils import secure_filename
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
# Pastikan Theme sudah ada di models.py Anda
from models import db, User, Invitation, Theme, Guest 

app = Flask(__name__)
app.config['SECRET_KEY'] = 'kunci-rahasia-wedding'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- KONFIGURASI FOLDER SISTEM ---
UPLOAD_FOLDER = 'static/uploads'
THEMES_FOLDER = os.path.join(app.root_path, 'templates', 'themes')
CATALOG_IMG_FOLDER = os.path.join(app.root_path, 'static/img')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Memastikan semua folder yang dibutuhkan tersedia
for folder in [UPLOAD_FOLDER, THEMES_FOLDER, CATALOG_IMG_FOLDER]:
    if not os.path.exists(folder):
        os.makedirs(folder)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ==========================================
#                USER ROUTES
# ==========================================

@app.route('/')
def index():
    # Mengambil tema dari database untuk katalog di landing page
    all_themes = Theme.query.all()
    return render_template('index.html', themes=all_themes)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        u = request.form.get('username').strip().lower()
        full_name = request.form.get('full_name') # Ambil input nama
        p = request.form.get('password')
        p_confirm = request.form.get('password_confirm')

        if p != p_confirm:
            flash('Konfirmasi password tidak cocok!', 'danger')
            return redirect(url_for('register'))

        existing_user = User.query.filter_by(username=u).first()
        if existing_user:
            flash('Username sudah digunakan!', 'danger')
            return redirect(url_for('register'))

        # Simpan full_name ke database
        new_user = User(username=u, full_name=full_name, password=p)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Berhasil mendaftar! Silakan login.', 'success')
        return redirect(url_for('login'))
            
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # Gunakan .lower() agar sama dengan saat register
        u = request.form.get('username').strip().lower()
        p = request.form.get('password')
        
        user = User.query.filter_by(username=u).first()
        
        # Cek apakah user ada dan password cocok
        if user and user.password == p:
            login_user(user)
            flash(f'Selamat datang kembali, {user.full_name}!', 'success')
            
            # Redirect berdasarkan role
            if user.username == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('index'))
        else:
            # Pastikan kategori 'danger' agar muncul warna merah di HTML
            flash('Username atau password salah!', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    inv = Invitation.query.filter_by(user_id=current_user.id).first()
    current_price = None 
    
    if request.method == 'POST':
        slug_input = request.form.get('slug') or ''
        slug = slug_input.strip().lower()
        
        # Ambil data dari form
        groom = request.form.get('groom')
        bride = request.form.get('bride')
        g_parents = request.form.get('groom_parents')
        b_parents = request.form.get('bride_parents')
        w_date = request.form.get('wedding_date')
        w_time = request.form.get('wedding_time')
        l_name = request.form.get('location_name')
        m_url = request.form.get('maps_url')

        # Logika Gambar (Gunakan data lama jika tidak ada upload baru)
        image_urls = {
            'hero_img': inv.hero_img if inv else '',
            'couple_img': inv.couple_img if inv else '',
            'groom_img': inv.groom_img if inv else '',
            'bride_img': inv.bride_img if inv else ''
        }

        photo_fields = {
            'hero_img_file': 'hero_img', 
            'couple_img_file': 'couple_img',
            'groom_img_file': 'groom_img', 
            'bride_img_file': 'bride_img'
        }

        for form_name, db_column in photo_fields.items():
            file = request.files.get(form_name)
            if file and allowed_file(file.filename):
                filename = secure_filename(f"user_{current_user.id}_{db_column}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_urls[db_column] = f"/static/uploads/{filename}"

        if inv:
            # --- UPDATE DATA ---
            inv.groom_name = groom
            inv.bride_name = bride
            inv.groom_parents = g_parents
            inv.bride_parents = b_parents
            inv.wedding_date = w_date
            inv.wedding_time = w_time
            inv.location_name = l_name
            inv.maps_url = m_url
            inv.slug = slug
            inv.hero_img = image_urls['hero_img']
            inv.couple_img = image_urls['couple_img']
            inv.groom_img = image_urls['groom_img']
            inv.bride_img = image_urls['bride_img']
        else:
            # --- CREATE DATA BARU (LENGKAP!) ---
            new_inv = Invitation(
                user_id=current_user.id,
                groom_name=groom,            # Tadi ini mungkin kurang lengkap
                bride_name=bride,            # Tadi ini mungkin kurang lengkap
                groom_parents=g_parents,      # Tambahkan ini
                bride_parents=b_parents,      # Tambahkan ini
                wedding_date=w_date,          # Tambahkan ini
                wedding_time=w_time,          # Tambahkan ini
                location_name=l_name,        # Tambahkan ini
                maps_url=m_url,              # Tambahkan ini
                slug=slug,
                theme_name=None, 
                is_paid=False,
                hero_img=image_urls['hero_img'],
                couple_img=image_urls['couple_img'],
                groom_img=image_urls['groom_img'],
                bride_img=image_urls['bride_img']
            )
            db.session.add(new_inv)
        
        db.session.commit()
        flash('Data undangan berhasil disimpan!', 'success')
        return redirect(url_for('dashboard'))

    # Bagian GET (Tampilkan Harga)
    if inv and inv.theme_name:
        theme = Theme.query.get(inv.theme_name)
        if theme: current_price = theme.price

    return render_template('dashboard.html', inv=inv, price=current_price)

@app.route('/catalog')
def catalog():
    # Mengambil data dari database secara dinamis
    all_themes = Theme.query.all()
    return render_template('catalog.html', themes=all_themes)

@app.route('/select-theme/<theme_id>')
@login_required
def select_theme(theme_id):
    inv = Invitation.query.filter_by(user_id=current_user.id).first()
    
    # Ambil data tema yang baru dipilih untuk cek validitas
    selected_theme = Theme.query.get_or_404(theme_id)

    if not inv:
        # Jika belum punya data sama sekali, buat baru
        inv = Invitation(
            user_id=current_user.id, 
            slug=f"wedding-{current_user.username}",
            theme_name=theme_id,
            groom_name="", bride_name=""
        )
        db.session.add(inv)
        flash(f'Tema {selected_theme.name} dipilih. Silakan lengkapi data dan lakukan pembayaran.', 'info')
    else:
        # Cek apakah dia pilih tema yang BERBEDA dari yang sekarang
        if inv.theme_name != theme_id:
            # RESET status pembayaran karena pindah ke tema baru yang harganya mungkin beda
            inv.theme_name = theme_id
            inv.is_paid = False
            inv.payment_proof = None # Hapus bukti lama karena sudah tidak berlaku
            flash(f'Anda berpindah ke tema {selected_theme.name}. Status pembayaran direset, silakan lakukan pembayaran ulang untuk tema ini.', 'warning')
        else:
            # Jika klik tema yang sama
            flash(f'Anda masih menggunakan tema {selected_theme.name}.', 'info')
    
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/to/<slug>')
def view_wedding(slug):
    inv = Invitation.query.filter_by(slug=slug).first_or_404()
    # Kamu mengirim variabel bernama 'data'
    return render_template(f'themes/{inv.theme_name}.html', data=inv)

@app.route('/preview/<theme_id>')
@login_required
def preview_theme(theme_id):
    # Ambil data asli dari database milik user yang login
    inv = Invitation.query.filter_by(user_id=current_user.id).first()
    
    if inv:
        # Jika user sudah pernah isi dashboard, gunakan data aslinya
        return render_template(f'themes/{theme_id}.html', data=inv)
    
    # Jika user baru daftar dan belum isi apa-apa, gunakan data dummy agar tidak error
    dummy_data = {
        'groom_name': 'Romeo', 
        'bride_name': 'Juliet',
        'groom_parents': 'Bpk. Montague & Ibu Montague',
        'bride_parents': 'Bpk. Capulet & Ibu Capulet',
        'wedding_date': '2026-12-12', 
        'wedding_time': '10:00',
        'location_name': 'Grand Ballroom', 
        'maps_url': '#',
        'hero_img': 'https://images.unsplash.com/photo-1519225421980-715cb0215aed',
        'couple_img': 'https://plus.unsplash.com/premium_photo-1664530452596-e1c17e342876',
        'groom_img': '',
        'bride_img': ''
    }
    return render_template(f'themes/{theme_id}.html', data=dummy_data)

@app.route('/dashboard/upload_proof', methods=['POST'])
@login_required
def upload_payment_proof():
    inv = Invitation.query.filter_by(user_id=current_user.id).first()
    
    # Tangkap tier yang dipilih user dari form hidden
    selected_tier = request.form.get('selected_tier_input') 
    
    file = request.files.get('proof_file')
    if file and allowed_file(file.filename):
        filename = secure_filename(f"proof_{current_user.id}_{file.filename}")
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        inv.payment_proof = f"/static/uploads/{filename}"
        inv.pending_tier = selected_tier # Simpan tier pilihan user
        db.session.commit()
        
        flash("Bukti pembayaran dikirim. Admin akan memverifikasi paket " + selected_tier)
    return redirect(url_for('dashboard'))

# ==========================================
#                ADMIN AREA
# ==========================================

@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.username != 'admin':
        flash('Akses ditolak.')
        return redirect(url_for('index'))
    themes = Theme.query.all()
    return render_template('admin/dashboard.html', themes=themes)

@app.route('/admin/theme/add', methods=['GET', 'POST'])
@login_required
def admin_add_theme():
    # Proteksi Admin
    if current_user.username != 'admin':
        flash("Akses ditolak.")
        return redirect(url_for('index'))

    if request.method == 'POST':
        t_id = request.form.get('theme_id').strip().lower()
        t_name = request.form.get('theme_name')
        t_tag = request.form.get('theme_tag')
        
        # --- INTEGRASI HARGA & PREMIUM ---
        # Menangkap harga (pastikan diconvert ke integer)
        t_price = request.form.get('theme_price', 0)
        try:
            t_price = int(t_price)
        except ValueError:
            t_price = 0
            
        # Menangkap status premium (Checkbox di HTML mengirim data hanya jika dicentang)
        # Jika dicentang nilainya 'on', jika tidak nilainya None
        is_premium = True if request.form.get('is_premium') else False
        # ---------------------------------
            
        # 1. Proses Upload HTML
        html_file = request.files.get('theme_file')
        if html_file and html_file.filename.endswith('.html'):
            filename = f"{t_id}.html"
            html_file.save(os.path.join(THEMES_FOLDER, filename))
        else:
            flash('Gagal: File harus berformat .html')
            return redirect(request.url)

        # 2. Proses Upload Thumbnail
        thumb_file = request.files.get('thumb_file')
        thumb_path = "/static/img/default-theme.png" # Path default
        if thumb_file:
            thumb_filename = secure_filename(f"thumb_{t_id}_{thumb_file.filename}")
            thumb_file.save(os.path.join(CATALOG_IMG_FOLDER, thumb_filename))
            thumb_path = f"/static/img/{thumb_filename}"

        # 3. Simpan ke Database dengan kolom baru
        new_theme = Theme(
            id=t_id, 
            name=t_name, 
            tag=t_tag, 
            img=thumb_path,
            price=t_price,      # Field Baru
            is_premium=is_premium # Field Baru
        )
        
        try:
            db.session.add(new_theme)
            db.session.commit()
            flash(f"Tema '{t_name}' berhasil ditambahkan ke katalog!")
        except Exception as e:
            db.session.rollback()
            flash(f"Error Database: {str(e)}")
            
        return redirect(url_for('admin_dashboard'))

    # Jika akses GET, lempar ke dashboard (karena kita pakai Modal di dashboard)
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/theme/edit/<string:theme_id>', methods=['POST'])
@login_required
def admin_edit_theme(theme_id):
    if current_user.username != 'admin':
        return redirect(url_for('index'))

    theme = Theme.query.get_or_404(theme_id)
    
    # Update Data Teks
    theme.name = request.form.get('theme_name')
    theme.tag = request.form.get('theme_tag')
    
    # Update Harga & Premium
    try:
        theme.price = int(request.form.get('theme_price', 0))
    except ValueError:
        theme.price = 0
    
    theme.is_premium = True if request.form.get('is_premium') else False

    # Update File HTML (Opsional: Hanya jika ada file baru yang diunggah)
    html_file = request.files.get('theme_file')
    if html_file and html_file.filename.endswith('.html'):
        filename = f"{theme.id}.html"
        html_file.save(os.path.join(THEMES_FOLDER, filename))

    # Update Thumbnail (Opsional)
    thumb_file = request.files.get('thumb_file')
    if thumb_file:
        thumb_filename = secure_filename(f"thumb_{theme.id}_{thumb_file.filename}")
        thumb_file.save(os.path.join(CATALOG_IMG_FOLDER, thumb_filename))
        theme.img = f"/static/img/{thumb_filename}"

    db.session.commit()
    flash(f"Tema '{theme.name}' berhasil diperbarui!")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/theme/delete/<string:theme_id>')
@login_required
def admin_delete_theme(theme_id):
    if current_user.username != 'admin': return redirect(url_for('index'))
    theme = Theme.query.get_or_404(theme_id)
    
    # Hapus file fisik
    file_path = os.path.join(THEMES_FOLDER, f"{theme_id}.html")
    if os.path.exists(file_path):
        os.remove(file_path)
        
    db.session.delete(theme)
    db.session.commit()
    flash('Tema berhasil dihapus.')
    return redirect(url_for('admin_dashboard'))


# --- MANAJEMEN USER (Admin Only) ---
@app.route('/admin/users')
@login_required
def admin_users():
    if current_user.username != 'admin':
        flash("Akses ditolak!")
        return redirect(url_for('index'))
    
    # Mengambil semua user kecuali admin itu sendiri
    users = User.query.filter(User.username != 'admin').all()
    return render_template('admin/users.html', users=users)

# --- HAPUS USER ---
@app.route('/admin/user/delete/<int:user_id>')
@login_required
def admin_delete_user(user_id):
    if current_user.username != 'admin':
        return redirect(url_for('index'))

    user = User.query.get_or_404(user_id)
    
    # Otomatis menghapus undangan yang terkait (karena backref owner)
    if user.invitation:
        db.session.delete(user.invitation)
    
    db.session.delete(user)
    db.session.commit()
    
    flash(f"User {user.username} dan data undangannya berhasil dihapus.")
    return redirect(url_for('admin_users'))

@app.route('/admin/transactions')
@login_required
def admin_transactions():
    if current_user.username != 'admin':
        return redirect(url_for('index'))
    
    # Ambil semua undangan dan join dengan tabel Theme untuk mendapatkan harga
    # Kita gunakan db.session.query agar bisa ambil data dari dua tabel sekaligus
    all_invitations = Invitation.query.all()
    
    # Buat dictionary untuk mapping harga tema agar mudah dipanggil di HTML
    themes = {t.id: t for t in Theme.query.all()}
    
    return render_template('admin/transactions.html', 
                           invitations=all_invitations, 
                           themes=themes)

@app.route('/admin/unlock/<int:inv_id>', methods=['POST']) # Ubah ke POST
@login_required
def admin_unlock_payment(inv_id):
    if current_user.username != 'admin':
        return redirect(url_for('index'))
    
    inv = Invitation.query.get_or_404(inv_id)
    
    # Ambil tier yang dipilih admin dari form modal/dropdown di halaman transaksi
    selected_tier = request.form.get('tier', 'Basic') 
    
    inv.is_paid = True
    inv.tier = selected_tier
    
    # Set limit tamu sesuai tier yang dipilih
    if selected_tier == 'Basic':
        inv.guest_limit = 150
    elif selected_tier == 'Premium':
        inv.guest_limit = 500
    elif selected_tier == 'Unlimited':
        inv.guest_limit = 999999
    
    db.session.commit()
    
    flash(f"Akses {selected_tier} untuk {inv.user.full_name or inv.user.username} aktif!", "success")
    return redirect(url_for('admin_transactions'))

@app.route('/add-guest', methods=['POST'])
@login_required
def add_guest():
    # 1. AMBIL DATA UNDANGAN USER DULU (Agar 'inv' terdefinisi)
    inv = Invitation.query.filter_by(user_id=current_user.id).first()
    
    if not inv:
        flash("Silakan isi data undangan terlebih dahulu.", "warning")
        return redirect(url_for('dashboard'))

    if not inv.is_paid:
        flash("Selesaikan pembayaran untuk akses fitur ini.", "warning")
        return redirect(url_for('dashboard', _anchor='guest-manager'))

    # 2. CEK KUOTA (Sekarang 'inv' sudah ada isinya)
    if len(inv.guests) >= (inv.guest_limit or 150):
        flash(f"Kuota tamu paket {inv.tier} sudah penuh!", "danger")
        return redirect(url_for('dashboard', _anchor='guest-manager'))

    guest_name = request.form.get('guest_name')
    if guest_name:
        # 3. GUNAKAN 'inv.id' UNTUK RELASI
        new_guest = Guest(invitation_id=inv.id, name=guest_name)
        db.session.add(new_guest)
        db.session.commit()
        flash(f"{guest_name} berhasil ditambahkan!", "success")
    
    # Kembali ke dashboard dengan anchor agar tetap di tab Guest Manager
    return redirect(url_for('dashboard', _anchor='guest-manager'))

# --- RUTE HAPUS TAMU (Opsional tapi perlu) ---
@app.route('/delete-guest/<int:guest_id>')
@login_required
def delete_guest(guest_id):
    guest = Guest.query.get_or_404(guest_id)
    if guest.invitation.user_id == current_user.id:
        db.session.delete(guest)
        db.session.commit()
    return redirect(url_for('dashboard'))

# ==========================================
#              INITIALIZATION
# ==========================================

with app.app_context():
    db.create_all()
    # Buat Admin otomatis
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', password='bismillahberkah')
        db.session.add(admin)
        db.session.commit()
        print("Admin user created: admin | 123")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=1234, debug=True)