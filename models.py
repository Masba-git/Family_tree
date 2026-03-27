from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class FamilyMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=True)
    father_id = db.Column(db.Integer, db.ForeignKey('family_member.id'), nullable=True)
    mother_id = db.Column(db.Integer, db.ForeignKey('family_member.id'), nullable=True)
    spouse_id = db.Column(db.Integer, db.ForeignKey('family_member.id'), nullable=True)
    photo = db.Column(db.String(200), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    father = db.relationship('FamilyMember', 
                            remote_side=[id], 
                            foreign_keys=[father_id], 
                            uselist=False,
                            backref='children_as_father')
    
    mother = db.relationship('FamilyMember', 
                            remote_side=[id], 
                            foreign_keys=[mother_id], 
                            uselist=False,
                            backref='children_as_mother')
    
    spouse = db.relationship('FamilyMember', 
                            remote_side=[id], 
                            foreign_keys=[spouse_id], 
                            uselist=False,
                            backref='spouse_backref')

    # Helper property to get all children (from both father and mother)
    @property
    def children(self):
        children_from_father = FamilyMember.query.filter_by(father_id=self.id).all()
        children_from_mother = FamilyMember.query.filter_by(mother_id=self.id).all()
        # Combine and remove duplicates
        all_children = children_from_father + children_from_mother
        seen = set()
        unique_children = []
        for child in all_children:
            if child.id not in seen:
                seen.add(child.id)
                unique_children.append(child)
        return unique_children

    def __repr__(self):
        return f'<FamilyMember {self.name}>'

class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
