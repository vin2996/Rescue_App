import os
from flask import Flask, render_template, redirect, url_for, request, flash, g
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename




from config import Config
from models import db, User, DisasterReport, Volunteer

app = Flask(__name__)
app.config.from_object(Config)


UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.context_processor
def inject_unread_count():
    unread_count = 0
    if current_user.is_authenticated:
        unread_count = DisasterReport.query.filter_by(is_read=False).count()
    return dict(unread_count=unread_count)



@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        fullname = request.form['fullname']
        email = request.form['email']
        password = request.form['password']

        hashed_pw = generate_password_hash(password)
        user = User(fullname=fullname, email=email, password=hashed_pw)

        db.session.add(user)
        db.session.commit()
        flash('Registered successfully. Please login.')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials.')
            return redirect(url_for('login'))

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    reports = DisasterReport.query.filter_by(user_id=current_user.id).all()

    type_counts = db.session.query(
        DisasterReport.disaster_type, db.func.count(DisasterReport.id)
    ).filter_by(user_id=current_user.id).group_by(DisasterReport.disaster_type).all()
    report_types = [t[0] for t in type_counts]
    report_counts = [t[1] for t in type_counts]

    date_counts = db.session.query(
        db.func.date(DisasterReport.date_reported),
        db.func.count(DisasterReport.id)
    ).filter_by(user_id=current_user.id).group_by(
        db.func.date(DisasterReport.date_reported)
    ).order_by(db.func.date(DisasterReport.date_reported)).all()
    report_dates = [str(d[0]) for d in date_counts]
    report_date_counts = [d[1] for d in date_counts]

    return render_template(
        'dashboard.html',
        user=current_user,
        reports=reports,
        report_types=report_types,
        report_counts=report_counts,
        report_dates=report_dates,
        report_date_counts=report_date_counts
    )

@app.route('/report', methods=['GET', 'POST'])
@login_required
def report():
    if request.method == 'POST':
        disaster_type = request.form['disaster_type']
        location = request.form['location']
        description = request.form['description']
        latitude = request.form.get('latitude') or None
        longitude = request.form.get('longitude') or None

        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except:
            latitude = None
            longitude = None

        image = request.files.get('image')
        image_filename = None

        if image and image.filename:
            image_filename = secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

        report = DisasterReport(
            disaster_type=disaster_type,
            location=location,
            description=description,
            user_id=current_user.id,
            latitude=latitude,
            longitude=longitude,
            image=image_filename,
            is_read=False  
        )
        db.session.add(report)
        db.session.commit()
        flash('Disaster report submitted.')
        return redirect(url_for('dashboard'))

    return render_template('report.html')

@app.route('/report-disaster', methods=['GET', 'POST'])
def public_report_disaster():
    if request.method == 'POST':
        disaster_type = request.form['disaster_type']
        location = request.form['location']
        description = request.form['description']
        latitude = request.form.get('latitude') or None
        longitude = request.form.get('longitude') or None

        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except:
            latitude = None
            longitude = None

        image = request.files.get('image')
        image_filename = None

        if image and image.filename:
            image_filename = secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))

        report = DisasterReport(
            disaster_type=disaster_type,
            location=location,
            description=description,
            user_id=None,
            latitude=latitude,
            longitude=longitude,
            image=image_filename,
            is_read=False
        )
        db.session.add(report)
        db.session.commit()
        flash('Thank you! Your disaster report has been submitted.')
        return redirect(url_for('index'))

    return render_template('public_report.html')

@app.route('/notifications')
@login_required
def notifications():
    reports = DisasterReport.query.order_by(DisasterReport.date_reported.desc()).all()

    
    for report in reports:
        if not report.is_read:
            report.is_read = True
    db.session.commit()

    return render_template('notifications.html', reports=reports)

@app.route('/volunteer', methods=['GET', 'POST'])
@login_required
def volunteer():
    if not current_user.is_volunteer:
        volunteer_entry = Volunteer(user_id=current_user.id)
        current_user.is_volunteer = True
        db.session.add(volunteer_entry)
        db.session.commit()
        flash('You are now a volunteer!')

    volunteers = User.query.filter_by(is_volunteer=True).all()
    return render_template('volunteer.html', volunteers=volunteers)

@app.route('/my-reports')
@login_required
def my_reports():
    reports = DisasterReport.query.filter_by(user_id=current_user.id).all()
    return render_template('my_reports.html', reports=reports)

@app.route('/map')
@login_required
def map_view():
    reports = DisasterReport.query.all()
    return render_template('map.html', reports=reports)

@app.route('/alerts')
@login_required
def alerts():
    alerts = DisasterReport.query.order_by(DisasterReport.date_reported.desc()).limit(10).all()
    return render_template('alerts.html', alerts=alerts)

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/request-rescue', methods=['GET', 'POST'])
def request_rescue():
    if request.method == 'POST':
        name = request.form['name']
        contact = request.form['contact']
        location = request.form['location']
        description = request.form['description']
        flash('Rescue request submitted. Help is on the way!')
        return redirect(url_for('index'))
    return render_template('request_rescue.html')

@app.route('/admin')
@login_required
def admin():
    if current_user.email != 'admin@rescuenow.com':
        flash('Unauthorized access')
        return redirect(url_for('dashboard'))
    users = User.query.all()
    reports = DisasterReport.query.all()
    return render_template('admin.html', users=users, reports=reports)

@app.route('/disaster-map')
@login_required
def disaster_map():
    reports = DisasterReport.query.all()
    return render_template('map.html', reports=reports)

@app.context_processor
def inject_unread_count():
    if current_user.is_authenticated:
        unread_count = DisasterReport.query.filter_by(is_read=False).count()
        return dict(unread_count=unread_count)
    return dict(unread_count=0)



if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
