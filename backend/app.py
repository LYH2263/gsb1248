import os
import logging
import datetime
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.security import generate_password_hash

from extensions import db, api, limiter
from models import User, Product, Equipment, Employee, ProductionOrder, InspectionPlan

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_app():
    app = Flask(__name__)
    
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    database_path = os.environ.get('DATABASE_PATH', '/data/labelease.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{database_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET', 'your-super-secret-jwt-key-change-in-production')
    app.config['JWT_EXPIRATION_HOURS'] = 24
    
    db.init_app(app)
    limiter.init_app(app)
    api.init_app(app)
    
    import routes.auth
    import routes.catalog
    import routes.orders
    import routes.reports
    import routes.inspection
    
    @app.errorhandler(401)
    def handle_unauthorized(error):
        return jsonify({'code': 401, 'message': '缺少认证令牌'}), 401
    
    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({'code': 404, 'message': '资源不存在'}), 404
    
    @app.errorhandler(500)
    def handle_internal_error(error):
        return jsonify({'code': 500, 'message': '服务器内部错误'}), 500
    
    with app.app_context():
        db.create_all()
        init_seed_data()
    
    return app


def init_seed_data():
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            password_hash=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(admin)
        
        products = [
            Product(code='P001', name='产品A', spec='规格A', unit='个'),
            Product(code='P002', name='产品B', spec='规格B', unit='个'),
            Product(code='P003', name='产品C', spec='规格C', unit='个'),
        ]
        db.session.add_all(products)
        db.session.flush()
        
        equipments = [
            Equipment(code='E001', name='设备1', model='型号1', line='产线A'),
            Equipment(code='E002', name='设备2', model='型号2', line='产线A'),
            Equipment(code='E003', name='设备3', model='型号3', line='产线B'),
        ]
        db.session.add_all(equipments)
        db.session.flush()
        
        employees = [
            Employee(emp_no='EMP001', name='张三', team='A组', skill_level='高级', phone='13800138001'),
            Employee(emp_no='EMP002', name='李四', team='A组', skill_level='中级', phone='13800138002'),
            Employee(emp_no='EMP003', name='王五', team='B组', skill_level='初级', phone='13800138003'),
        ]
        db.session.add_all(employees)
        db.session.flush()
        
        orders = [
            ProductionOrder(order_no='PO001', product_id=1, planned_qty=500, completed_qty=250, status='in_progress'),
            ProductionOrder(order_no='PO002', product_id=2, planned_qty=300, completed_qty=300, status='completed'),
            ProductionOrder(order_no='PO003', product_id=3, planned_qty=200, completed_qty=0, status='pending'),
        ]
        db.session.add_all(orders)
        db.session.flush()

        now = datetime.datetime.utcnow()
        inspection_plans = [
            # E001: 正常在检周期内
            InspectionPlan(equipment_id=1, cycle_days=7,
                           last_inspected_at=now - datetime.timedelta(days=2),
                           next_due_at=now + datetime.timedelta(days=5), status='active'),
            # E002: 已到期但仍在 24h 宽限期内
            InspectionPlan(equipment_id=2, cycle_days=7,
                           last_inspected_at=now - datetime.timedelta(days=7, hours=6),
                           next_due_at=now - datetime.timedelta(hours=6), status='active'),
            # E003: 到期已超过 24h（首次巡检将触发 abnormal）
            InspectionPlan(equipment_id=3, cycle_days=5,
                           last_inspected_at=now - datetime.timedelta(days=6, hours=2),
                           next_due_at=now - datetime.timedelta(days=1, hours=2), status='active'),
        ]
        db.session.add_all(inspection_plans)

        db.session.commit()
        logger.info('Database initialized with sample data')


app = create_app()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)
