import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort
from werkzeug.utils import secure_filename
from flask_uploads import UploadSet, IMAGES, configure_uploads
from flask_login import login_required, login_user, logout_user, current_user
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from models import db, FamilyMember, Admin
from admin_auth import login_manager, init_admin

# Initialize extensions
app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions in correct order
db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = 'admin_login'

# Configure image uploads
photos = UploadSet('photos', IMAGES)
configure_uploads(app, photos)

# Create upload directory if it doesn't exist
os.makedirs(app.config['UPLOADED_PHOTOS_DEST'], exist_ok=True)

# Create tables and admin user
with app.app_context():
    db.create_all()
    init_admin()

# Rest of your routes go here...





# ---------- Helper Functions ----------
def get_child_relationships(member):
    """Return children (as FamilyMember objects) for a member using both father and mother links."""
    children = FamilyMember.query.filter((FamilyMember.father_id == member.id) | (FamilyMember.mother_id == member.id)).all()
    return children

def get_parents(member):
    """Return parents as a dictionary."""
    return {'father': member.father, 'mother': member.mother}

def get_spouse(member):
    return member.spouse

# ---------- Public Routes ----------
@app.route('/')
def index():
    """Home page - show recent members or intro"""
    recent_members = FamilyMember.query.order_by(FamilyMember.created_at.desc()).limit(6).all()
    return render_template('index.html', recent_members=recent_members)

@app.route('/tree')
def tree():
    """Family tree page - will load JSON via API"""
    return render_template('tree.html')

@app.route('/api/tree')
def api_tree():
    """Return nodes and edges for vis.js network graph."""
    members = FamilyMember.query.all()
    
    if not members:
        return jsonify({'nodes': [], 'edges': []})
    
    nodes = []
    edges = []
    
    for m in members:
        # Create node
        node = {
            'id': m.id,
            'label': m.name,
            'title': f"<strong>{m.name}</strong><br>Born: {m.date_of_birth if m.date_of_birth else 'Unknown'}<br>Gender: {m.gender}"
        }
        
        # Add photo if exists
        if m.photo and os.path.exists(os.path.join(app.config['UPLOADED_PHOTOS_DEST'], m.photo)):
            node['image'] = url_for('static', filename=f'uploads/{m.photo}', _external=True)
            node['shape'] = 'image'
        else:
            # Set color based on gender
            node['color'] = '#4a90e2' if m.gender == 'Male' else '#e24a6e'
        
        nodes.append(node)
        
        # Add father relationship
        if m.father_id:
            edges.append({
                'from': m.father_id,
                'to': m.id,
                'label': 'Father'
            })
        
        # Add mother relationship
        if m.mother_id:
            edges.append({
                'from': m.mother_id,
                'to': m.id,
                'label': 'Mother'
            })
        
        # Add spouse relationship
        if m.spouse_id and m.id < m.spouse_id:  # Add only once to avoid duplicates
            edges.append({
                'from': m.id,
                'to': m.spouse_id,
                'label': 'Married',
                'dashes': True
            })
    
    return jsonify({'nodes': nodes, 'edges': edges})

@app.route('/member/<int:member_id>')
def profile(member_id):
    member = FamilyMember.query.get_or_404(member_id)
    parents = get_parents(member)
    children = get_child_relationships(member)
    spouse = get_spouse(member)
    return render_template('profile.html', member=member, parents=parents, children=children, spouse=spouse)

@app.route('/search')
def search():
    query = request.args.get('q', '')
    if query:
        members = FamilyMember.query.filter(FamilyMember.name.ilike(f'%{query}%')).all()
    else:
        members = []
    return render_template('search.html', query=query, members=members)

# ---------- Admin Routes (Protected) ----------
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password, password):
            login_user(admin)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials', 'danger')
    return render_template('admin_login.html')

@app.route('/admin/logout')
@login_required
def admin_logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
@login_required
def dashboard():
    members = FamilyMember.query.order_by(FamilyMember.name).all()
    return render_template('dashboard.html', members=members)

@app.route('/admin/add', methods=['GET', 'POST'])
@login_required
def add_member():
    if request.method == 'POST':
        name = request.form['name']
        gender = request.form['gender']
        date_of_birth_str = request.form.get('date_of_birth')
        date_of_birth = datetime.strptime(date_of_birth_str, '%Y-%m-%d').date() if date_of_birth_str else None
        father_id = request.form.get('father_id') or None
        mother_id = request.form.get('mother_id') or None
        spouse_id = request.form.get('spouse_id') or None
        bio = request.form.get('bio')
        
        # Handle photo upload
        photo_filename = None
        if 'photo' in request.files:
            file = request.files['photo']
            if file.filename:
                filename = secure_filename(file.filename)
                # Add timestamp to avoid duplicates
                unique_name = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
                photos.save(file, name=unique_name)
                photo_filename = unique_name

        new_member = FamilyMember(
            name=name,
            gender=gender,
            date_of_birth=date_of_birth,
            father_id=int(father_id) if father_id else None,
            mother_id=int(mother_id) if mother_id else None,
            spouse_id=int(spouse_id) if spouse_id else None,
            photo=photo_filename,
            bio=bio
        )
        db.session.add(new_member)
        db.session.commit()
        flash('Member added successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    # For GET: list all existing members for dropdowns (parents/spouse)
    members = FamilyMember.query.all()
    return render_template('add_member.html', members=members)

@app.route('/admin/edit/<int:member_id>', methods=['GET', 'POST'])
@login_required
def edit_member(member_id):
    member = FamilyMember.query.get_or_404(member_id)
    if request.method == 'POST':
        member.name = request.form['name']
        member.gender = request.form['gender']
        date_of_birth_str = request.form.get('date_of_birth')
        member.date_of_birth = datetime.strptime(date_of_birth_str, '%Y-%m-%d').date() if date_of_birth_str else None
        member.father_id = request.form.get('father_id') or None
        member.mother_id = request.form.get('mother_id') or None
        member.spouse_id = request.form.get('spouse_id') or None
        member.bio = request.form.get('bio')
        
        # Handle photo upload
        if 'photo' in request.files:
            file = request.files['photo']
            if file.filename:
                filename = secure_filename(file.filename)
                unique_name = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
                photos.save(file, name=unique_name)
                # Delete old photo if exists
                if member.photo:
                    old_path = os.path.join(app.config['UPLOADED_PHOTOS_DEST'], member.photo)
                    if os.path.exists(old_path):
                        os.remove(old_path)
                member.photo = unique_name
        
        db.session.commit()
        flash('Member updated successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    members = FamilyMember.query.all()
    return render_template('edit_member.html', member=member, members=members)

@app.route('/admin/delete/<int:member_id>', methods=['POST'])
@login_required
def delete_member(member_id):
    member = FamilyMember.query.get_or_404(member_id)
    # Optionally delete photo file
    if member.photo:
        photo_path = os.path.join(app.config['UPLOADED_PHOTOS_DEST'], member.photo)
        if os.path.exists(photo_path):
            os.remove(photo_path)
    db.session.delete(member)
    db.session.commit()
    flash('Member deleted successfully!', 'success')
    return redirect(url_for('dashboard'))

# ---------- Run ----------
if __name__ == '__main__':
    app.run(debug=True)
