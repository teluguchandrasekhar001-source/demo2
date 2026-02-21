from flask import Flask, render_template, request, redirect, url_for, session, flash
from supabase import create_client, Client
from dotenv import load_dotenv
import os
import bcrypt
from functools import wraps

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY')

# Initialize Supabase client
supabase: Client = create_client(
    os.getenv('SUPABASE_URL'),
    os.getenv('SUPABASE_KEY')
)

# Admin Supabase client (use service_role key when available for server-side DB ops)
admin_supabase: Client = create_client(
    os.getenv('SUPABASE_URL'),
    os.getenv('SUPABASE_SERVICE_ROLE_KEY') or os.getenv('SUPABASE_KEY')
)

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    # Primary entry: use phone-based OTP authentication
    return redirect(url_for('phone'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    # Email/password login is disabled. Use phone-based OTP at /phone.
    flash('Email/password login is disabled. Use phone OTP at /phone', 'info')
    return redirect(url_for('phone'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    # Email/password registration is disabled. Use phone-based signup at /phone.
    flash('Email/password registration is disabled. Use phone OTP at /phone', 'info')
    return redirect(url_for('phone'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Fetch profile from DB to show on dashboard
    user_email = session.get('user_email')
    user_id = session.get('user_id')
    profile = None
    try:
        if user_id:
            resp = admin_supabase.table('profiles').select('*').eq('id', user_id).execute()
            if resp and resp.data and len(resp.data) > 0:
                profile = resp.data[0]
                user_email = user_email or profile.get('email')
    except Exception:
        profile = None

    return render_template('dashboard.html', email=user_email, profile=profile)


@app.route('/phone')
def phone():
    # Page with client-side Supabase JS to send OTP and exchange session
    return render_template('phone.html', supabase_url=os.getenv('SUPABASE_URL'), supabase_anon=os.getenv('SUPABASE_ANON_KEY') or os.getenv('SUPABASE_KEY'))


@app.route('/session', methods=['POST'])
def set_session():
    # Accepts JSON { access_token: "..." } posted from the frontend after OTP/login
    data = request.get_json(force=True)
    token = data.get('access_token') if data else None
    if not token:
        return {'error': 'access_token required'}, 400

    try:
        # Try to get user info from Supabase using the token
        user_resp = supabase.auth.get_user(token)
        if user_resp and user_resp.get('data') and user_resp['data'].get('user'):
            user = user_resp['data']['user']
            session['user_id'] = user.get('id')
            session['user_email'] = user.get('email')
            session['access_token'] = token
            return {'status': 'ok'}

        # Some versions return user directly
        if user_resp and user_resp.get('user'):
            user = user_resp['user']
            session['user_id'] = user.get('id')
            session['user_email'] = user.get('email')
            session['access_token'] = token
            return {'status': 'ok'}

        return {'error': 'unable to validate token'}, 400
    except Exception as e:
        return {'error': str(e)}, 400


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user_id = session.get('user_id')
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        # Use admin_supabase to update profile safely on server
        try:
            update_resp = admin_supabase.table('profiles').update({
                'full_name': full_name,
                'phone': phone,
                'updated_at': 'now()'
            }).eq('id', user_id).execute()
            flash('Profile updated', 'success')
        except Exception as e:
            flash(f'Profile update failed: {e}', 'error')

    # GET: fetch profile
    profile = None
    try:
        resp = admin_supabase.table('profiles').select('*').eq('id', user_id).execute()
        if resp and resp.data and len(resp.data) > 0:
            profile = resp.data[0]
    except Exception:
        profile = None

    return render_template('profile.html', profile=profile)

@app.route('/logout')
def logout():
    # Optionally sign out via Supabase (server-side token invalidation if supported)
    try:
        token = session.get('access_token')
        if token:
            # supabase-py does not always expose a direct sign_out accepting token in v2 API,
            # so we simply clear the session. If your Supabase setup requires revoking tokens,
            # call the appropriate Admin API with your service_role key.
            pass
    except Exception:
        pass

    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)