import datetime
from extensions import db

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='operator')
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    spec = db.Column(db.String(100))
    unit = db.Column(db.String(20), default='个')
    status = db.Column(db.String(20), default='active')
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Equipment(db.Model):
    __tablename__ = 'equipments'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    model = db.Column(db.String(100))
    line = db.Column(db.String(50))
    status = db.Column(db.String(20), default='normal')
    last_maintained_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class Employee(db.Model):
    __tablename__ = 'employees'
    id = db.Column(db.Integer, primary_key=True)
    emp_no = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(80), nullable=False)
    team = db.Column(db.String(50))
    skill_level = db.Column(db.String(20))
    phone = db.Column(db.String(20))
    status = db.Column(db.String(20), default='active')
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

class ProductionOrder(db.Model):
    __tablename__ = 'production_orders'
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(50), unique=True, nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'))
    planned_qty = db.Column(db.Integer, default=0)
    completed_qty = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='pending')
    start_time = db.Column(db.DateTime)
    due_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    product = db.relationship('Product', backref='orders')

class ProcessRecord(db.Model):
    __tablename__ = 'process_records'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('production_orders.id'))
    process_name = db.Column(db.String(100), nullable=False)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipments.id'))
    employee_id = db.Column(db.Integer, db.ForeignKey('employees.id'))
    planned_qty = db.Column(db.Integer, default=0)
    good_qty = db.Column(db.Integer, default=0)
    defect_qty = db.Column(db.Integer, default=0)
    process_time = db.Column(db.DateTime)
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    order = db.relationship('ProductionOrder', backref='process_records')
    equipment = db.relationship('Equipment')
    employee = db.relationship('Employee')

class ExceptionRecord(db.Model):
    __tablename__ = 'exceptions'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('production_orders.id'))
    process_record_id = db.Column(db.Integer, db.ForeignKey('process_records.id'))
    type = db.Column(db.String(50), nullable=False)
    severity = db.Column(db.String(20), default='medium')
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending')
    reported_by = db.Column(db.String(80))
    occurred_at = db.Column(db.DateTime)
    resolved_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    order = db.relationship('ProductionOrder', backref='exceptions')
    process_record = db.relationship('ProcessRecord')

class InspectionPlan(db.Model):
    __tablename__ = 'inspection_plans'
    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipments.id'), unique=True, nullable=False)
    cycle_days = db.Column(db.Integer, default=7, nullable=False)
    last_inspected_at = db.Column(db.DateTime)
    next_due_at = db.Column(db.DateTime)
    remark = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    equipment = db.relationship('Equipment', backref=db.backref('inspection_plan', uselist=False))

class InspectionRecord(db.Model):
    __tablename__ = 'inspection_records'
    id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(db.Integer, db.ForeignKey('inspection_plans.id'))
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipments.id'), nullable=False)
    result = db.Column(db.String(20), nullable=False)
    remark = db.Column(db.Text)
    inspector = db.Column(db.String(80))
    inspected_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    plan = db.relationship('InspectionPlan', backref=db.backref('records', order_by='InspectionRecord.inspected_at.desc()'))
    equipment = db.relationship('Equipment')

class MaintenanceOrder(db.Model):
    __tablename__ = 'maintenance_orders'
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(50), unique=True, nullable=False)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipments.id'), nullable=False)
    inspection_record_id = db.Column(db.Integer, db.ForeignKey('inspection_records.id'))
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')
    assignee = db.Column(db.String(80))
    created_by = db.Column(db.String(80))
    completed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    equipment = db.relationship('Equipment')
    inspection_record = db.relationship('InspectionRecord')
