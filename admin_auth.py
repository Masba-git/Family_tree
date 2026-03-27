from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import Admin, db  # Import db from models

login_manager = LoginManager()

@login_manager.user_loader
def load_user(user_id):
    return Admin.query.get(int(user_id))

def init_admin():
    """Create default admin if not exists"""
    admin = Admin.query.filter_by(username='admin').first()
    if not admin:
        hashed = generate_password_hash('admin123')
        admin = Admin(username='admin', password=hashed)
        db.session.add(admin)
        db.session.commit()
        print("Default admin created: username='admin', password='admin123'")