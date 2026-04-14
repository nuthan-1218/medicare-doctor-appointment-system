from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from functools import wraps
from datetime import date
import bcrypt

app = Flask(__name__)
app.secret_key = 'doctor_app_super_secret_key_2024'

# ── MySQL Configuration ────────────────────────────────────────────────────────
app.config['MYSQL_HOST']        = 'localhost'
app.config['MYSQL_USER']        = 'root'
app.config['MYSQL_PASSWORD']    = 'root123'
app.config['MYSQL_DB']          = 'doctor_db'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

mysql = MySQL(app)


# ══════════════════════════════════════════════════════════════════════════════
# DECORATORS — Route Protection
# ══════════════════════════════════════════════════════════════════════════════

def patient_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'patient_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Admin access required.', 'danger')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated


# ══════════════════════════════════════════════════════════════════════════════
# PUBLIC ROUTES
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/emergency')
def emergency():
    return render_template('emergency.html')


@app.route('/hospital')
def hospital():
    return render_template('hospital_location.html')


# ══════════════════════════════════════════════════════════════════════════════
# PATIENT — AUTHENTICATION
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'patient_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name     = request.form['name'].strip()
        email    = request.form['email'].strip().lower()
        phone    = request.form['phone'].strip()
        password = request.form['password']

        # Server-side validation
        errors = []
        if len(name) < 2:
            errors.append('Name must be at least 2 characters.')
        if '@' not in email or '.' not in email:
            errors.append('Please enter a valid email address.')
        if not phone.isdigit() or len(phone) != 10:
            errors.append('Phone number must be exactly 10 digits.')
        if len(password) < 6:
            errors.append('Password must be at least 6 characters.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('register.html', form_data=request.form)

        cur = mysql.connection.cursor()

        # Check for duplicate email
        cur.execute("SELECT id FROM patients WHERE email = %s", (email,))
        if cur.fetchone():
            flash('An account with this email already exists.', 'danger')
            cur.close()
            return render_template('register.html', form_data=request.form)

        # Hash password and insert
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        cur.execute(
            "INSERT INTO patients (name, email, phone, password) VALUES (%s, %s, %s, %s)",
            (name, email, phone, hashed.decode('utf-8'))
        )
        mysql.connection.commit()
        cur.close()

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html', form_data={})


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'patient_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email    = request.form['email'].strip().lower()
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM patients WHERE email = %s", (email,))
        patient = cur.fetchone()
        cur.close()

        if patient and bcrypt.checkpw(password.encode('utf-8'), patient['password'].encode('utf-8')):
            session['patient_id']   = patient['id']
            session['patient_name'] = patient['name']
            flash(f"Welcome back, {patient['name']}! 👋", 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('patient_id', None)
    session.pop('patient_name', None)
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))


# ══════════════════════════════════════════════════════════════════════════════
# PATIENT — DASHBOARD & FEATURES
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/dashboard')
@patient_required
def dashboard():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT a.id,
               d.name           AS doctor_name,
               d.specialization,
               a.appointment_date,
               a.time_slot,
               a.status
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.id
        WHERE a.patient_id = %s
        ORDER BY a.appointment_date DESC
    """, (session['patient_id'],))
    appointments = cur.fetchall()
    cur.close()
    return render_template('dashboard.html', appointments=appointments)


@app.route('/doctors')
@patient_required
def doctors():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM doctors ORDER BY name")
    all_doctors = cur.fetchall()
    cur.close()
    return render_template('doctors.html', doctors=all_doctors)


@app.route('/book/<int:doctor_id>', methods=['GET', 'POST'])
@patient_required
def book_appointment(doctor_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM doctors WHERE id = %s", (doctor_id,))
    doctor = cur.fetchone()

    if not doctor:
        flash('Doctor not found.', 'danger')
        cur.close()
        return redirect(url_for('doctors'))

    if doctor['availability'] == 'On Leave':
        flash('This doctor is currently on leave. Please choose another doctor.', 'warning')
        cur.close()
        return redirect(url_for('doctors'))

    if request.method == 'POST':
        appointment_date = request.form['appointment_date']
        time_slot        = request.form['time_slot']

        # Validate future date
        try:
            appt_date = date.fromisoformat(appointment_date)
            if appt_date < date.today():
                flash('Appointment date must be today or in the future.', 'danger')
                cur.close()
                return redirect(url_for('book_appointment', doctor_id=doctor_id))
        except ValueError:
            flash('Invalid date format.', 'danger')
            cur.close()
            return redirect(url_for('book_appointment', doctor_id=doctor_id))

        # Check double-booking
        cur.execute("""
            SELECT id FROM appointments
            WHERE doctor_id = %s AND appointment_date = %s AND time_slot = %s
        """, (doctor_id, appointment_date, time_slot))
        if cur.fetchone():
            flash('That time slot is already booked. Please pick a different slot or date.', 'warning')
            cur.close()
            return redirect(url_for('book_appointment', doctor_id=doctor_id))

        cur.execute("""
            INSERT INTO appointments (patient_id, doctor_id, appointment_date, time_slot, status)
            VALUES (%s, %s, %s, %s, 'Pending')
        """, (session['patient_id'], doctor_id, appointment_date, time_slot))
        mysql.connection.commit()
        cur.close()

        flash('Appointment booked! Waiting for admin approval. ✅', 'success')
        return redirect(url_for('dashboard'))

    cur.close()
    today = date.today().isoformat()
    return render_template('book_appointment.html', doctor=doctor, today=today)


# ══════════════════════════════════════════════════════════════════════════════
# ADMIN — AUTHENTICATION
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if 'admin_id' in session:
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM admins WHERE username = %s", (username,))
        admin = cur.fetchone()
        cur.close()

        if admin and bcrypt.checkpw(password.encode('utf-8'), admin['password'].encode('utf-8')):
            session['admin_id']       = admin['id']
            session['admin_username'] = admin['username']
            flash('Welcome, Admin! 🛡️', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid admin credentials.', 'danger')

    return render_template('admin_login.html')


@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_id', None)
    session.pop('admin_username', None)
    flash('Admin logged out.', 'info')
    return redirect(url_for('admin_login'))


# ══════════════════════════════════════════════════════════════════════════════
# ADMIN — DASHBOARD & FEATURES
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    cur = mysql.connection.cursor()

    cur.execute("SELECT COUNT(*) AS c FROM patients")
    total_patients = cur.fetchone()['c']

    cur.execute("SELECT COUNT(*) AS c FROM doctors")
    total_doctors = cur.fetchone()['c']

    cur.execute("SELECT COUNT(*) AS c FROM appointments WHERE status = 'Pending'")
    pending = cur.fetchone()['c']

    cur.execute("SELECT COUNT(*) AS c FROM appointments WHERE status = 'Approved'")
    approved = cur.fetchone()['c']

    cur.execute("SELECT COUNT(*) AS c FROM appointments WHERE status = 'Rejected'")
    rejected = cur.fetchone()['c']

    # Recent appointments (last 5)
    cur.execute("""
        SELECT a.id, p.name AS patient_name, d.name AS doctor_name,
               a.appointment_date, a.time_slot, a.status
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        JOIN doctors d  ON a.doctor_id  = d.id
        ORDER BY a.id DESC LIMIT 5
    """)
    recent = cur.fetchall()
    cur.close()

    return render_template('admin_dashboard.html',
        total_patients=total_patients,
        total_doctors=total_doctors,
        pending=pending,
        approved=approved,
        rejected=rejected,
        recent=recent
    )


@app.route('/admin/appointments')
@admin_required
def admin_appointments():
    status_filter = request.args.get('status', 'All')
    cur = mysql.connection.cursor()

    if status_filter in ('Pending', 'Approved', 'Rejected'):
        cur.execute("""
            SELECT a.id, p.name AS patient_name, d.name AS doctor_name,
                   d.specialization, a.appointment_date, a.time_slot, a.status
            FROM appointments a
            JOIN patients p ON a.patient_id = p.id
            JOIN doctors d  ON a.doctor_id  = d.id
            WHERE a.status = %s
            ORDER BY a.appointment_date DESC
        """, (status_filter,))
    else:
        cur.execute("""
            SELECT a.id, p.name AS patient_name, d.name AS doctor_name,
                   d.specialization, a.appointment_date, a.time_slot, a.status
            FROM appointments a
            JOIN patients p ON a.patient_id = p.id
            JOIN doctors d  ON a.doctor_id  = d.id
            ORDER BY a.appointment_date DESC
        """)

    appointments = cur.fetchall()
    cur.close()
    return render_template('admin_appointments.html',
        appointments=appointments,
        status_filter=status_filter
    )


@app.route('/admin/approve/<int:appt_id>', methods=['POST'])
@admin_required
def approve_appointment(appt_id):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE appointments SET status = 'Approved' WHERE id = %s", (appt_id,))
    mysql.connection.commit()
    cur.close()
    flash('Appointment approved successfully.', 'success')
    return redirect(url_for('admin_appointments'))


@app.route('/admin/reject/<int:appt_id>', methods=['POST'])
@admin_required
def reject_appointment(appt_id):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE appointments SET status = 'Rejected' WHERE id = %s", (appt_id,))
    mysql.connection.commit()
    cur.close()
    flash('Appointment rejected.', 'danger')
    return redirect(url_for('admin_appointments'))


@app.route('/admin/patients')
@admin_required
def admin_patients():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, name, email, phone FROM patients ORDER BY name")
    patients = cur.fetchall()
    cur.close()
    return render_template('admin_patients.html', patients=patients)


@app.route('/admin/doctors')
@admin_required
def admin_doctors():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM doctors ORDER BY name")
    all_doctors = cur.fetchall()
    cur.close()
    return render_template('admin_doctors.html', doctors=all_doctors)


@app.route('/admin/doctors/add', methods=['GET', 'POST'])
@admin_required
def admin_add_doctor():
    if request.method == 'POST':
        name           = request.form['name'].strip()
        specialization = request.form['specialization'].strip()
        experience     = request.form['experience'].strip()

        errors = []
        if len(name) < 2:
            errors.append('Doctor name must be at least 2 characters.')
        if len(specialization) < 2:
            errors.append('Specialization is required.')
        if not experience.isdigit() or int(experience) < 0:
            errors.append('Experience must be a positive number.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('admin_add_doctor.html', form_data=request.form)

        cur = mysql.connection.cursor()
        cur.execute(
            "INSERT INTO doctors (name, specialization, experience) VALUES (%s, %s, %s)",
            (name, specialization, int(experience))
        )
        mysql.connection.commit()
        cur.close()
        flash(f'Dr. {name} added successfully.', 'success')
        return redirect(url_for('admin_doctors'))

    return render_template('admin_add_doctor.html', form_data={})


@app.route('/admin/doctors/toggle/<int:doctor_id>', methods=['POST'])
@admin_required
def toggle_availability(doctor_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT availability FROM doctors WHERE id = %s", (doctor_id,))
    doctor = cur.fetchone()
    if doctor:
        new_status = 'On Leave' if doctor['availability'] == 'Available' else 'Available'
        cur.execute("UPDATE doctors SET availability = %s WHERE id = %s", (new_status, doctor_id))
        mysql.connection.commit()
        flash(f'Doctor availability updated to "{new_status}".', 'info')
    cur.close()
    return redirect(url_for('admin_doctors'))


@app.route('/admin/doctors/reject-all/<int:doctor_id>', methods=['POST'])
@admin_required
def reject_all_appointments(doctor_id):
    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE appointments SET status = 'Rejected'
        WHERE doctor_id = %s AND status = 'Pending'
    """, (doctor_id,))
    mysql.connection.commit()
    affected = cur.rowcount
    cur.close()
    flash(f'{affected} pending appointment(s) have been rejected (leave mode).', 'warning')
    return redirect(url_for('admin_doctors'))


# ══════════════════════════════════════════════════════════════════════════════
# DOCTOR — DECORATOR
# ══════════════════════════════════════════════════════════════════════════════

def doctor_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'doctor_id' not in session:
            flash('Please log in as a doctor to continue.', 'warning')
            return redirect(url_for('doctor_login'))
        return f(*args, **kwargs)
    return decorated


# ══════════════════════════════════════════════════════════════════════════════
# DOCTOR — AUTHENTICATION
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/doctor/login', methods=['GET', 'POST'])
def doctor_login():
    if 'doctor_id' in session:
        return redirect(url_for('doctor_dashboard'))

    if request.method == 'POST':
        email    = request.form['email'].strip().lower()
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM doctors WHERE email = %s", (email,))
        doctor = cur.fetchone()
        cur.close()

        if doctor and doctor['password'] and \
                bcrypt.checkpw(password.encode('utf-8'), doctor['password'].encode('utf-8')):
            session['doctor_id']   = doctor['id']
            session['doctor_name'] = doctor['name']
            flash(f"Welcome, {doctor['name']}! 🩺", 'success')
            return redirect(url_for('doctor_dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('doctor_login.html')


@app.route('/doctor/logout')
def doctor_logout():
    session.pop('doctor_id', None)
    session.pop('doctor_name', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('doctor_login'))


# ══════════════════════════════════════════════════════════════════════════════
# DOCTOR — DASHBOARD & APPOINTMENT MANAGEMENT
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/doctor/dashboard')
@doctor_required
def doctor_dashboard():
    doctor_id     = session['doctor_id']
    status_filter = request.args.get('status', 'All')

    cur = mysql.connection.cursor()

    # Doctor profile
    cur.execute("SELECT * FROM doctors WHERE id = %s", (doctor_id,))
    doctor = cur.fetchone()

    # Stats
    cur.execute("SELECT COUNT(*) AS c FROM appointments WHERE doctor_id = %s AND status = 'Pending'",   (doctor_id,))
    pending_count  = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM appointments WHERE doctor_id = %s AND status = 'Approved'",  (doctor_id,))
    approved_count = cur.fetchone()['c']
    cur.execute("SELECT COUNT(*) AS c FROM appointments WHERE doctor_id = %s AND status = 'Rejected'",  (doctor_id,))
    rejected_count = cur.fetchone()['c']

    # Appointment list (with patient names)
    if status_filter in ('Pending', 'Approved', 'Rejected'):
        cur.execute("""
            SELECT a.id, p.name AS patient_name, p.phone AS patient_phone,
                   a.appointment_date, a.time_slot, a.status
            FROM appointments a
            JOIN patients p ON a.patient_id = p.id
            WHERE a.doctor_id = %s AND a.status = %s
            ORDER BY a.appointment_date ASC
        """, (doctor_id, status_filter))
    else:
        cur.execute("""
            SELECT a.id, p.name AS patient_name, p.phone AS patient_phone,
                   a.appointment_date, a.time_slot, a.status
            FROM appointments a
            JOIN patients p ON a.patient_id = p.id
            WHERE a.doctor_id = %s
            ORDER BY a.appointment_date ASC
        """, (doctor_id,))

    appointments = cur.fetchall()
    cur.close()

    return render_template('doctor_dashboard.html',
        doctor=doctor,
        appointments=appointments,
        pending_count=pending_count,
        approved_count=approved_count,
        rejected_count=rejected_count,
        status_filter=status_filter
    )


@app.route('/doctor/approve/<int:appt_id>', methods=['POST'])
@doctor_required
def doctor_approve(appt_id):
    cur = mysql.connection.cursor()
    # Ensure appointment belongs to this doctor
    cur.execute("SELECT doctor_id FROM appointments WHERE id = %s", (appt_id,))
    row = cur.fetchone()
    if row and row['doctor_id'] == session['doctor_id']:
        cur.execute("UPDATE appointments SET status = 'Approved' WHERE id = %s", (appt_id,))
        mysql.connection.commit()
        flash('Appointment approved. ✅', 'success')
    else:
        flash('Unauthorised action.', 'danger')
    cur.close()
    return redirect(url_for('doctor_dashboard'))


@app.route('/doctor/reject/<int:appt_id>', methods=['POST'])
@doctor_required
def doctor_reject(appt_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT doctor_id FROM appointments WHERE id = %s", (appt_id,))
    row = cur.fetchone()
    if row and row['doctor_id'] == session['doctor_id']:
        cur.execute("UPDATE appointments SET status = 'Rejected' WHERE id = %s", (appt_id,))
        mysql.connection.commit()
        flash('Appointment rejected. ❌', 'danger')
    else:
        flash('Unauthorised action.', 'danger')
    cur.close()
    return redirect(url_for('doctor_dashboard'))


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    app.run(debug=True)
