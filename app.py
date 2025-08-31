from flask import Flask, render_template, request, redirect, url_for, flash, send_file, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import datetime
import io
import pandas as pd
from sqlalchemy import func

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key_here'  # Change to a secure key
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///poultry.db'  # Update to PostgreSQL later
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

from flask_babel import Babel, get_locale

from flask_babel import gettext

# Initialize Flask-Babel
babel = Babel(app)
_ = gettext  # Assign _ to gettext for translations


# Supported languages
LANGUAGES = {
    'en': 'English',
    'te': 'Telugu',
    'hi': 'Hindi'
}


# Inject get_locale and LANGUAGES into Jinja templates
@app.context_processor
def inject_globals():
    return dict(get_locale=get_locale, LANGUAGES=LANGUAGES)

# Language switcher route
@app.route('/change_language/<lang>')
def change_language(lang):
    if lang in LANGUAGES:
        session['language'] = lang
    return redirect(request.referrer or url_for('home'))

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), nullable=False)  # 'admin' or 'user'
    extra1 = db.Column(db.String(255))
    extra2 = db.Column(db.String(255))
    extra3 = db.Column(db.String(255))
    extra4 = db.Column(db.String(255))

class Batch(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    no_birds = db.Column(db.Integer, nullable=False)
    company = db.Column(db.String(100))
    delivery_boy = db.Column(db.String(100))
    time = db.Column(db.Time)
    farm_name = db.Column(db.String(100))
    avg_chick_weight = db.Column(db.Float)
    shed_capacity = db.Column(db.Float)
    batch_status = db.Column(db.String(20), default='active')  # 'active' or 'ended'
    extra1 = db.Column(db.String(255))
    extra2 = db.Column(db.String(255))
    extra3 = db.Column(db.String(255))
    extra4 = db.Column(db.String(255))
    medicines = db.relationship('Medicine', backref='batch', lazy=True, cascade="all, delete-orphan")
    feeds = db.relationship('FeedEntry', backref='batch', lazy=True, cascade="all, delete-orphan")
    daily_reports = db.relationship('DailyReport', backref='batch', lazy=True, cascade="all, delete-orphan")
    expenses = db.relationship('Expense', backref='batch', lazy=True, cascade="all, delete-orphan")

class Medicine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.Integer, db.ForeignKey('batch.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    qty = db.Column(db.Float, nullable=False)
    price = db.Column(db.Float, nullable=False)
    dose = db.Column(db.String(255))
    total_amount = db.Column(db.Float, nullable=False)
    extra1 = db.Column(db.String(255))
    extra2 = db.Column(db.String(255))
    extra3 = db.Column(db.String(255))
    extra4 = db.Column(db.String(255))

class FeedEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.Integer, db.ForeignKey('batch.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    no_bags = db.Column(db.Integer, nullable=False)
    qty_kg = db.Column(db.Float, nullable=False)
    feed_name = db.Column(db.String(100))
    bill_no = db.Column(db.String(50))
    each_bag_kg = db.Column(db.Float)
    extra1 = db.Column(db.String(255))
    extra2 = db.Column(db.String(255))
    extra3 = db.Column(db.String(255))
    extra4 = db.Column(db.String(255))

class DailyReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.Integer, db.ForeignKey('batch.id'), nullable=False)
    medicine_id = db.Column(db.Integer, db.ForeignKey('medicine.id'))
    medicine = db.relationship('Medicine', backref='daily_reports', lazy=True)
    date = db.Column(db.Date, nullable=False)
    mortality = db.Column(db.Integer, nullable=False)
    avg_weight = db.Column(db.Float, nullable=False)
    feed_bags_used = db.Column(db.Integer, nullable=False)
    birds_survived = db.Column(db.Integer, nullable=False)
    bags_left = db.Column(db.Integer, nullable=False)
    age_day = db.Column(db.Integer, nullable=False)
    fcr_day = db.Column(db.Float, nullable=False)
    feed_per_bird = db.Column(db.Float, nullable=False)
    extra1 = db.Column(db.String(255))
    extra2 = db.Column(db.String(255))
    extra3 = db.Column(db.String(255))
    extra4 = db.Column(db.String(255))

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    batch_id = db.Column(db.Integer, db.ForeignKey('batch.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    date = db.Column(db.Date, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    notes = db.Column(db.Text)
    extra1 = db.Column(db.String(255))
    extra2 = db.Column(db.String(255))
    extra3 = db.Column(db.String(255))
    extra4 = db.Column(db.String(255))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def get_active_batch():
    """Return the first active batch, or None if none exists."""
    return Batch.query.filter_by(batch_status='active').first()

def has_active_batch():
    """Return True if any active batch exists, else False."""
    return db.session.query(Batch.query.filter_by(batch_status='active').exists()).scalar()

def create_default_users():
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', password_hash=generate_password_hash('adminpass'), role='admin')
        db.session.add(admin)
    if not User.query.filter_by(username='user').first():
        user = User(username='user', password_hash=generate_password_hash('userpass'), role='user')
        db.session.add(user)
    db.session.commit()

# Routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('home'))
        flash('Invalid username or password')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def home():
    current_batch = get_active_batch()
    if not current_batch:
        return render_template('home.html', batch=None)

    latest_report = DailyReport.query.filter_by(batch_id=current_batch.id).order_by(DailyReport.date.desc()).first()
    total_medicines_cost = db.session.query(func.sum(Medicine.total_amount)).filter(Medicine.batch_id == current_batch.id).scalar() or 0
    total_feed_used = db.session.query(func.sum(FeedEntry.qty_kg)).filter(FeedEntry.batch_id == current_batch.id).scalar() or 0
    feed_cost_per_kg = 50  # Placeholder
    total_feed_cost = total_feed_used * feed_cost_per_kg
    avg_fcr = db.session.query(func.avg(DailyReport.fcr_day)).filter(DailyReport.batch_id == current_batch.id).scalar() or 0
    total_expenses = db.session.query(func.sum(Expense.amount)).filter(Expense.batch_id == current_batch.id).scalar() or 0
    survival_rate = (latest_report.birds_survived / current_batch.no_birds * 100) if latest_report else 0
    mortality_rate = 100 - survival_rate

    reports = DailyReport.query.filter_by(batch_id=current_batch.id).order_by(DailyReport.date).all()
    fcr_data = [r.fcr_day for r in reports]
    weight_data = [r.avg_weight for r in reports]
    days = [r.age_day for r in reports]

    return render_template('home.html', batch=current_batch, latest_report=latest_report,
                           total_medicines_cost=total_medicines_cost, total_feed_cost=total_feed_cost,
                           avg_fcr=avg_fcr, total_expenses=total_expenses, survival_rate=survival_rate,
                           mortality_rate=mortality_rate, fcr_data=fcr_data, weight_data=weight_data, days=days)

@app.route('/batch_setup', methods=['GET', 'POST'])
@login_required
def batch_setup():
    if request.method == 'POST':
        start_date = datetime.datetime.strptime(request.form['start_date'], '%Y-%m-%d').date()
        no_birds = int(request.form['no_birds'])
        company = request.form['company']
        delivery_boy = request.form['delivery_boy']
        time = datetime.datetime.strptime(request.form['time'], '%H:%M').time()
        farm_name = request.form['farm_name']
        avg_chick_weight = float(request.form['avg_chick_weight'])
        shed_capacity = float(request.form['shed_capacity'])
        extra1 = request.form.get('extra1')

        batch = Batch(start_date=start_date, no_birds=no_birds, company=company, delivery_boy=delivery_boy,
                      time=time, farm_name=farm_name, avg_chick_weight=avg_chick_weight, shed_capacity=shed_capacity,
                      batch_status='active', extra1=extra1)
        db.session.add(batch)
        db.session.commit()
        flash('Batch created successfully')
        return redirect(url_for('home'))
    return render_template('batch_setup.html')

@app.route('/medicines', methods=['GET', 'POST'])
@login_required
def medicines():
    batch = get_active_batch()
    has_active = has_active_batch()
    if not batch:
        return render_template('medicines.html', batch=None, medicines=[], has_active_batch=has_active)
    if request.method == 'POST':
        name = request.form['name']
        qty = float(request.form['qty'])
        price = float(request.form['price'])
        dose = request.form['dose']
        total_amount =  price
        extra1 = request.form.get('extra1')
        medicine = Medicine(batch_id=batch.id, name=name, qty=qty, price=price, dose=dose, total_amount=total_amount, extra1=extra1)
        db.session.add(medicine)
        db.session.commit()
        flash('Medicine added')
    medicines = Medicine.query.filter_by(batch_id=batch.id).all() if batch else []
    return render_template('medicines.html', batch=batch, medicines=medicines, has_active_batch=has_active)

@app.route('/feed_management', methods=['GET', 'POST'])
@login_required
def feed_management():
    batch = get_active_batch()
    has_active = has_active_batch()
    if not batch:
        return render_template('feed_management.html', batch=None, feeds=[], now=datetime.date.today(), has_active_batch=has_active)
    if request.method == 'POST':
        date = datetime.datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        no_bags = int(request.form['no_bags'])
        qty_kg = float(request.form['qty_kg'])
        feed_name = request.form['feed_name'].strip()
        bill_no = request.form['bill_no'].strip()
        if not feed_name or not bill_no:
            if not feed_name:
                flash('Feed Name is required.', 'feed_name_error')
            if not bill_no:
                flash('Bill No is required.', 'bill_no_error')
            feeds = FeedEntry.query.filter_by(batch_id=batch.id).all()
            now = datetime.date.today()
            return render_template('feed_management.html', batch=batch, feeds=feeds, now=now, has_active_batch=has_active)
        each_bag_kg = float(request.form['each_bag_kg']) if request.form['each_bag_kg'] else None
        extra1 = request.form.get('extra1')
        feed = FeedEntry(batch_id=batch.id, date=date, no_bags=no_bags, qty_kg=qty_kg, feed_name=feed_name,
                         bill_no=bill_no, each_bag_kg=each_bag_kg, extra1=extra1)
        db.session.add(feed)
        db.session.commit()
        flash('Feed entry added')
        return redirect(url_for('feed_management'))
    feeds = FeedEntry.query.filter_by(batch_id=batch.id).all() if batch else []
    now = datetime.date.today()
    return render_template('feed_management.html', batch=batch, feeds=feeds, now=now, has_active_batch=has_active)

@app.route('/daily_report', methods=['GET', 'POST'])
@login_required
def daily_report():
    batch = get_active_batch()
    has_active = has_active_batch()
    if not batch:
        return render_template('daily_report.html', batch=None, medicines=[], now=datetime.datetime.now(), has_active_batch=has_active)
    medicines = Medicine.query.filter_by(batch_id=batch.id).all()
    previous_report = DailyReport.query.filter_by(batch_id=batch.id).order_by(DailyReport.date.desc()).first()
    if previous_report:
        bags_left = previous_report.bags_left
    else:
        total_feed_bags_added = db.session.query(func.sum(FeedEntry.no_bags)).filter(FeedEntry.batch_id == batch.id).scalar() or 0
        total_feed_bags_used = db.session.query(func.sum(DailyReport.feed_bags_used)).filter(DailyReport.batch_id == batch.id).scalar() or 0
        bags_left = total_feed_bags_added - total_feed_bags_used
    if request.method == 'POST':
        if bags_left <= 0:
            flash("Error: No feed bags left. Please add more bags in Feed Management before entering a daily report.", "danger")
            now = datetime.datetime.now()
            return render_template('daily_report.html', batch=batch, medicines=medicines, now=now, has_active_batch=has_active)
        date = datetime.datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        mortality = int(request.form['mortality'])
        avg_weight = float(request.form['avg_weight']) / 1000  # Convert grams to kg
        feed_bags_used = int(request.form['feed_bags_used'])
        if feed_bags_used > bags_left:
            flash(f"Error: Feed bags used ({feed_bags_used}) cannot exceed bags left ({bags_left}) from previous report.", "danger")
            now = datetime.datetime.now()
            return render_template('daily_report.html', batch=batch, medicines=medicines, now=now, has_active_batch=has_active)
        bags_left_new = bags_left - feed_bags_used
        extra1 = request.form.get('extra1')
        if previous_report:
            age_day = previous_report.age_day + 1
            birds_survived = previous_report.birds_survived - mortality
        else:
            age_day = 1
            birds_survived = batch.no_birds - mortality
        if previous_report:
            total_feed_used = db.session.query(func.sum(DailyReport.feed_bags_used)).filter(DailyReport.batch_id == batch.id).scalar() or 0
            total_feed_used += feed_bags_used
        else:
            total_feed_used = db.session.query(func.sum(FeedEntry.no_bags)).filter(FeedEntry.batch_id == batch.id).scalar() or 0
        total_live_weight = birds_survived * avg_weight if birds_survived > 0 else 1
        fcr_day = (total_feed_used * 50) / total_live_weight
        feed_per_bird = (feed_bags_used * 50) / birds_survived if birds_survived > 0 else 0
        medicine_id = request.form.get('medicine_id')
        report = DailyReport(batch_id=batch.id, date=date, mortality=mortality, avg_weight=avg_weight,
                             feed_bags_used=feed_bags_used, birds_survived=birds_survived, bags_left=bags_left_new,
                             age_day=age_day, fcr_day=fcr_day, feed_per_bird=feed_per_bird, medicine_id=medicine_id, extra1=extra1)
        db.session.add(report)
        db.session.commit()
        flash('Daily report added')
    now = datetime.datetime.now()
    return render_template('daily_report.html', batch=batch, medicines=medicines, now=now, has_active_batch=has_active)

@app.route('/reports_list')
@login_required
def reports_list():
    batch = get_active_batch()
    has_active = has_active_batch()
    reports = DailyReport.query.filter_by(batch_id=batch.id).all() if batch else []
    return render_template('reports_list.html', batch=batch, reports=reports, has_active_batch=has_active)

@app.route('/edit_report/<int:report_id>', methods=['GET', 'POST'])
@login_required
def edit_report(report_id):
    if current_user.role != 'admin':
        flash('Admin access required')
        return redirect(url_for('home'))
    report = DailyReport.query.get_or_404(report_id)
    if request.method == 'POST':
        report.date = datetime.datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        report.mortality = int(request.form['mortality'])
        report.avg_weight = float(request.form['avg_weight']) / 1000  # Convert grams to kg
        report.feed_bags_used = int(request.form['feed_bags_used'])
        report.birds_survived = int(request.form['birds_survived'])
        report.bags_left = int(request.form['bags_left'])
        report.age_day = int(request.form['age_day'])
        report.fcr_day = float(request.form['fcr_day'])
        report.feed_per_bird = float(request.form['feed_per_bird'])
        report.extra1 = request.form.get('extra1')
        db.session.commit()
        flash('Report updated')
        return redirect(url_for('reports_list', batch_id=report.batch_id))
    return render_template('edit_report.html', report=report)

@app.route('/delete_report/<int:report_id>')
@login_required
def delete_report(report_id):
    if current_user.role != 'admin':
        flash('Admin access required')
        return redirect(url_for('home'))
    report = DailyReport.query.get_or_404(report_id)
    db.session.delete(report)
    db.session.commit()
    flash('Report deleted')
    return redirect(url_for('reports_list', batch_id=report.batch_id))

@app.route('/batch_management')
@login_required
def batch_management():
    batches = Batch.query.all()
    return render_template('batch_management.html', batches=batches)

@app.route('/batch_detail/<int:batch_id>')
@login_required
def batch_detail(batch_id):
    batch = Batch.query.get_or_404(batch_id)
    total_mortality = db.session.query(func.sum(DailyReport.mortality)).filter(DailyReport.batch_id == batch_id).scalar()
    total_mortality = int(total_mortality) if total_mortality is not None else 0

    reports = DailyReport.query.filter_by(batch_id=batch_id).order_by(DailyReport.date).all()
    # Chart-safe lists
    report_age_days = [r.age_day if r.age_day is not None else 0 for r in reports] if reports else []
    report_fcr_days = [r.fcr_day if r.fcr_day is not None else 0.0 for r in reports] if reports else []
    report_feed_per_bird = [r.feed_per_bird if r.feed_per_bird is not None else 0.0 for r in reports] if reports else []

    # Birds Out logic with debug logging
    if reports:
        birds_out = reports[-1].birds_survived
        print(f"[DEBUG] Birds Out (from last report): {birds_out}")
    else:
        birds_out = batch.no_birds - total_mortality
        print(f"[DEBUG] Birds Out (fallback): batch.no_birds={batch.no_birds}, total_mortality={total_mortality}, birds_out={birds_out}")

    # Calculate metrics from daily reports
    if reports:
        # Average FCR
        fcr_list = [r.fcr_day for r in reports if r.fcr_day is not None]
        avg_fcr = round(sum(fcr_list) / len(fcr_list), 2) if fcr_list else None

        # Average Feed/Bird (kg)
        feed_per_bird_list = [r.feed_per_bird for r in reports if r.feed_per_bird is not None]
        avg_feed_per_bird = round(sum(feed_per_bird_list) / len(feed_per_bird_list), 2) if feed_per_bird_list else None

        # Feed cost: sum of feed_bags_used from DailyReport * avg(each_bag_kg from FeedEntry) * avg(price_per_kg from FeedEntry.extra1)
        total_feed_bags_consumed = sum(r.feed_bags_used for r in reports if r.feed_bags_used is not None)
        feed_entries = FeedEntry.query.filter_by(batch_id=batch_id).all()
        bag_weights = [f.each_bag_kg for f in feed_entries if f.each_bag_kg]
        cost_per_kg_list = [float(f.each_bag_kg) for f in feed_entries if f.each_bag_kg]
        avg_bag_weight = sum(bag_weights) / len(bag_weights) if bag_weights else 50.0
        avg_cost_per_kg = sum(cost_per_kg_list) / len(cost_per_kg_list) if cost_per_kg_list else 50.0
        feed_cost = round(total_feed_bags_consumed * avg_bag_weight * avg_cost_per_kg, 2)
        feed_cost_per_bird = round(feed_cost / batch.no_birds, 2) if batch.no_birds else None

        # Cumulative bird weight (sum of avg_weight * birds_survived for each report)
        cumulative_bird_weight = sum((r.avg_weight or 0) * (r.birds_survived or 0) for r in reports)
        cumulative_bird_weight = round(cumulative_bird_weight, 2)

        # Average bird weight (mean of avg_weight)
        avg_bird_weight_list = [r.avg_weight for r in reports if r.avg_weight is not None]
        avg_bird_weight = round(sum(avg_bird_weight_list) / len(avg_bird_weight_list), 2) if avg_bird_weight_list else None
    else:
        avg_fcr = avg_feed_per_bird = feed_cost = feed_cost_per_bird = cumulative_bird_weight = avg_bird_weight = None

    # Expenses and medicines cost
    total_expenses = db.session.query(func.sum(Expense.amount)).filter(Expense.batch_id == batch_id).scalar()
    total_medicines = db.session.query(func.sum(Medicine.total_amount)).filter(Medicine.batch_id == batch_id).scalar()
    total_expenses = float(total_expenses) if total_expenses is not None else 0.0
    total_medicines = float(total_medicines) if total_medicines is not None else 0.0

    # Load medicines, feeds, and expenses for this batch
    medicines = Medicine.query.filter_by(batch_id=batch_id).all()
    feeds = FeedEntry.query.filter_by(batch_id=batch_id).all()
    expenses = Expense.query.filter_by(batch_id=batch_id).all()

    return render_template(
        'batch_detail.html',
        batch=batch,
        total_mortality=total_mortality,
        reports=reports,
        expenses_val=total_expenses,
        medicines_val=total_medicines,
        report_age_days=report_age_days,
        report_fcr_days=report_fcr_days,
        report_feed_per_bird=report_feed_per_bird,
        avg_fcr=avg_fcr,
        avg_feed_per_bird=avg_feed_per_bird,
        feed_cost=feed_cost,
        feed_cost_per_bird=feed_cost_per_bird,
        cumulative_bird_weight=cumulative_bird_weight,
        avg_bird_weight=avg_bird_weight,
        birds_out=birds_out,
        medicines=medicines,
        feeds=feeds,
        expenses=expenses
    )

@app.route('/user_management', methods=['GET', 'POST'])
@login_required
def user_management():
    if current_user.role != 'admin':
        flash('Admin access required')
        return redirect(url_for('home'))
    if request.method == 'POST':
        username = request.form['username']
        password = generate_password_hash(request.form['password'])
        role = request.form['role']
        extra1 = request.form.get('extra1')
        user = User(username=username, password_hash=password, role=role, extra1=extra1)
        db.session.add(user)
        db.session.commit()
        flash('User added')
    users = User.query.all()
    return render_template('user_management.html', users=users)

@app.route('/edit_user/<int:user_id>', methods=['GET', 'POST'])
@login_required
def edit_user(user_id):
    if current_user.role != 'admin':
        flash('Admin access required')
        return redirect(url_for('home'))
    user = User.query.get_or_404(user_id)
    if request.method == 'POST':
        user.username = request.form['username']
        if request.form['password']:
            user.password_hash = generate_password_hash(request.form['password'])
        user.role = request.form['role']
        user.extra1 = request.form.get('extra1')
        db.session.commit()
        flash('User updated')
        return redirect(url_for('user_management'))
    return render_template('edit_user.html', user=user)

@app.route('/delete_user/<int:user_id>')
@login_required
def delete_user(user_id):
    if current_user.role != 'admin':
        flash('Admin access required')
        return redirect(url_for('home'))
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash('User deleted')
    return redirect(url_for('user_management'))

@app.route('/app_management')
@login_required
def app_management():
    if current_user.role != 'admin':
        flash('Admin access required')
        return redirect(url_for('home'))
    return render_template('app_management.html')

@app.route('/export_data')
@login_required
def export_data():
    if current_user.role != 'admin':
        return 'Access denied'
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        pd.read_sql_query(Batch.query.statement, db.session.bind).to_excel(writer, sheet_name='Batches', index=False)
        pd.read_sql_query(Medicine.query.statement, db.session.bind).to_excel(writer, sheet_name='Medicines', index=False)
        pd.read_sql_query(FeedEntry.query.statement, db.session.bind).to_excel(writer, sheet_name='FeedEntries', index=False)
        pd.read_sql_query(DailyReport.query.statement, db.session.bind).to_excel(writer, sheet_name='DailyReports', index=False)
        pd.read_sql_query(Expense.query.statement, db.session.bind).to_excel(writer, sheet_name='Expenses', index=False)
    output.seek(0)
    return send_file(output, download_name='poultry_data.xlsx', as_attachment=True)

@app.route('/import_data', methods=['POST'])
@login_required
def import_data():
    if current_user.role != 'admin':
        return 'Access denied'
    file = request.files['file']
    if file.filename.endswith('.xlsx'):
        df_batches = pd.read_excel(file, sheet_name='Batches')
        for _, row in df_batches.iterrows():
            batch = Batch(**row.to_dict())
            db.session.add(batch)
        # Add similar for other tables if needed
        db.session.commit()
        flash('Data imported')
    return redirect(url_for('app_management'))


@app.route('/expenses', methods=['GET', 'POST'])
@login_required
def expenses():
    batch = get_active_batch()
    has_active = has_active_batch()
    if not batch:
        return render_template('expenses.html', batch=None, expenses=[], total=0, has_active_batch=has_active)
    if request.method == 'POST':
        expense_id = request.form.get('expense_id')
        name = request.form['name']
        date = datetime.datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        amount = float(request.form['amount'])
        notes = request.form['notes']
        extra1 = request.form.get('extra1')
        if expense_id:
            # Editing existing expense
            expense = Expense.query.get(expense_id)
            if expense:
                expense.name = name
                expense.date = date
                expense.amount = amount
                expense.notes = notes
                expense.extra1 = extra1
                # Always preserve batch_id
                expense.batch_id = batch.id
                db.session.commit()
                flash('Expense updated')
        else:
            # Adding new expense
            expense = Expense(batch_id=batch.id, name=name, date=date, amount=amount, notes=notes, extra1=extra1)
            db.session.add(expense)
            db.session.commit()
            flash('Expense added')
    expenses_list = Expense.query.filter_by(batch_id=batch.id).all() if batch else []
    total = sum(e.amount for e in expenses_list)
    return render_template('expenses.html', batch=batch, expenses=expenses_list, total=total, has_active_batch=has_active)

@app.route('/income_estimation', methods=['GET', 'POST'])
@login_required
def income_estimation():
    batch = get_active_batch()
    has_active = has_active_batch()
    if not batch:
        return render_template('income_estimation.html', batch=None, has_active_batch=has_active)
    latest_report = DailyReport.query.filter_by(batch_id=batch.id).order_by(DailyReport.date.desc()).first()
    total_feed_used = db.session.query(func.sum(FeedEntry.qty_kg)).filter(FeedEntry.batch_id == batch.id).scalar() or 0
    total_expenses = db.session.query(func.sum(Expense.amount)).filter(Expense.batch_id == batch.id).scalar() or 0
    total_medicines = db.session.query(func.sum(Medicine.total_amount)).filter(Medicine.batch_id == batch.id).scalar() or 0
    avg_fcr = db.session.query(func.avg(DailyReport.fcr_day)).filter(DailyReport.batch_id == batch.id).scalar() or 0
    if request.method == 'POST':
        chick_cost = float(request.form['chick_cost'])
        feed_cost_per_kg = float(request.form['feed_cost_per_kg'])
        market_rate_per_kg = float(request.form['market_rate_per_kg'])
        other_expenses = float(request.form['other_expenses'])
        birds_survived = latest_report.birds_survived if latest_report else batch.no_birds
        avg_weight = latest_report.avg_weight if latest_report else batch.avg_chick_weight
        total_feed_cost = total_feed_used * feed_cost_per_kg
        total_chick_cost = batch.no_birds * chick_cost
        total_cost = total_chick_cost + total_feed_cost + total_medicines + total_expenses + other_expenses
        total_income = birds_survived * avg_weight * market_rate_per_kg
        net_income = total_income - total_cost
        return render_template('income_estimation.html', batch=batch, net_income=net_income, total_cost=total_cost, total_income=total_income, has_active_batch=has_active)
    return render_template('income_estimation.html', batch=batch, has_active_batch=has_active)

@app.route('/stats/<int:batch_id>')
@login_required
def stats(batch_id):
    batch = Batch.query.get_or_404(batch_id)
    total_feed_used = db.session.query(func.sum(FeedEntry.qty_kg)).filter(FeedEntry.batch_id == batch_id).scalar() or 0
    total_medicines = db.session.query(func.sum(Medicine.total_amount)).filter(Medicine.batch_id == batch_id).scalar() or 0
    avg_fcr = db.session.query(func.avg(DailyReport.fcr_day)).filter(DailyReport.batch_id == batch_id).scalar() or 0
    mortality_rate = 100 - (batch.daily_reports[-1].birds_survived / batch.no_birds * 100) if batch.daily_reports else 0
    pie_data = {'Mortality': mortality_rate, 'Survival': 100 - mortality_rate}
    reports = DailyReport.query.filter_by(batch_id=batch_id).order_by(DailyReport.date).all()
    feed_data = [f.feed_per_bird for f in reports]  # Example data for feed chart
    days = [r.age_day for r in reports]
    return render_template('stats.html', batch=batch, pie_data=pie_data, total_feed_used=total_feed_used,
                           total_medicines=total_medicines, avg_fcr=avg_fcr, feed_data=feed_data, days=days)

@app.route('/end_batch/<int:batch_id>', methods=['POST'])
@login_required
def end_batch(batch_id):
    batch = Batch.query.get_or_404(batch_id)
    batch.end_date = datetime.date.today()
    batch.batch_status = 'ended'
    db.session.commit()
    flash(_('Batch ended successfully.'), 'success')
    return redirect(url_for('batch_management'))

@app.route('/delete_feed/<int:feed_id>', methods=['POST'])
@login_required
def delete_feed(feed_id):
    feed = FeedEntry.query.get_or_404(feed_id)
    batch_id = feed.batch_id
    if current_user.role != 'admin':
        flash('Admin access required', 'danger')
        return redirect(url_for('feed_management', batch_id=batch_id))
    db.session.delete(feed)
    db.session.commit()
    flash('Feed entry deleted', 'success')
    return redirect(url_for('feed_management', batch_id=batch_id))

@app.route('/edit_feed/<int:feed_id>', methods=['GET', 'POST'])
@login_required
def edit_feed(feed_id):
    feed = FeedEntry.query.get_or_404(feed_id)
    if current_user.role != 'admin':
        flash('Admin access required')
        return redirect(url_for('feed_management', batch_id=feed.batch_id))
    if request.method == 'POST':
        feed.date = datetime.datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        feed.feed_name = request.form['feed_name'].strip()
        feed.bill_no = request.form['bill_no'].strip()
        feed.no_bags = int(request.form['no_bags'])
        feed.each_bag_kg = float(request.form['each_bag_kg']) if request.form['each_bag_kg'] else None
        feed.qty_kg = float(request.form['qty_kg'])
        feed.extra1 = request.form.get('extra1')
        db.session.commit()
        flash('Feed entry updated')
        return redirect(url_for('feed_management', batch_id=feed.batch_id))
    now = datetime.date.today()
    return render_template('edit_feed.html', feed=feed, now=now)

@app.route('/delete_medicine/<int:medicine_id>', methods=['POST'])
@login_required
def delete_medicine(medicine_id):
    medicine = Medicine.query.get_or_404(medicine_id)
    batch_id = medicine.batch_id
    if current_user.role != 'admin':
        flash('Admin access required', 'danger')
        return redirect(url_for('medicines', batch_id=batch_id))
    db.session.delete(medicine)
    db.session.commit()
    flash('Medicine deleted', 'success')
    return redirect(url_for('medicines', batch_id=batch_id))


@app.route('/delete_batch/<int:batch_id>', methods=['POST'])
@login_required
def delete_batch(batch_id):
    if current_user.role != 'admin':
        flash('Admin access required')
        return redirect(url_for('batch_management'))
    batch = Batch.query.get_or_404(batch_id)
    batch.batch_status = 'archived'
    db.session.commit()
    flash('Batch archived successfully.', 'success')
    return redirect(url_for('batch_management'))

# Permanent delete for archived batch
@app.route('/delete_batch_permanent/<int:batch_id>', methods=['POST'])
@login_required
def delete_batch_permanent(batch_id):
    if current_user.role != 'admin':
        flash('Admin access required')
        return redirect(url_for('batch_management'))
    batch = Batch.query.get_or_404(batch_id)
    db.session.delete(batch)
    db.session.commit()
    flash('Batch permanently deleted.', 'success')
    return redirect(url_for('batch_management'))

# Unarchive batch
@app.route('/unarchive_batch/<int:batch_id>', methods=['POST'])
@login_required
def unarchive_batch(batch_id):
    if current_user.role != 'admin':
        flash('Admin access required')
        return redirect(url_for('batch_management'))
    batch = Batch.query.get_or_404(batch_id)
    batch.batch_status = 'active'
    db.session.commit()
    flash('Batch unarchived and set to active.', 'success')
    return redirect(url_for('batch_management'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_default_users()
    app.run(debug=True)