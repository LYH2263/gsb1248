import logging
from flask import request, current_app
from flask_restx import Resource
from marshmallow import ValidationError
from functools import wraps
import jwt

from extensions import db, api
from models import User, Product, Equipment, Employee
from schemas import product_schema, equipment_schema, employee_schema

logger = logging.getLogger(__name__)

# Readonly keys that dump_only schemas reject — strip before schema.load()
CATALOG_READONLY_KEYS = {'id', 'created_at', 'updated_at'}

def strip_readonly(data: dict) -> dict:
    """Remove readonly/dump_only fields from incoming request data."""
    return {k: v for k, v in data.items() if k not in CATALOG_READONLY_KEYS}


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header[7:]
        if not token:
            return {'code': 401, 'message': '缺少认证令牌'}, 401
        try:
            data = jwt.decode(token, current_app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
            current_user = User.query.filter_by(id=data['user_id']).first()
            if not current_user:
                return {'code': 401, 'message': '用户不存在'}, 401
        except jwt.ExpiredSignatureError:
            return {'code': 401, 'message': '令牌已过期'}, 401
        except Exception as e:
            logger.warning(f"JWT validation failed: {e}")
            return {'code': 401, 'message': '令牌无效'}, 401
        return f(current_user, *args, **kwargs)
    return decorated


@api.route('/products')
class ProductList(Resource):
    @token_required
    def get(self, current_user):
        keyword = request.args.get('keyword', '').strip()
        query = Product.query
        if keyword:
            query = query.filter(
                db.or_(
                    Product.code.ilike(f'%{keyword}%'),
                    Product.name.ilike(f'%{keyword}%')
                )
            )
        products = query.all()
        return {'code': 200, 'data': [product_schema.dump(p) for p in products]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        try:
            validated_data = product_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400
        
        if Product.query.filter_by(code=validated_data.get('code')).first():
            return {'code': 400, 'message': '产品编码已存在'}, 400
        
        try:
            product = Product(**validated_data)
            db.session.add(product)
            db.session.commit()
            logger.info(f"Product {product.code} created")
            return {'code': 200, 'message': '创建成功', 'data': product_schema.dump(product)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create product: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/products/<int:id>')
class ProductDetail(Resource):
    @token_required
    def get(self, current_user, id):
        product = Product.query.get_or_404(id)
        return {'code': 200, 'data': product_schema.dump(product)}

    @token_required
    def put(self, current_user, id):
        product = Product.query.get_or_404(id)
        data = request.get_json()
        data = strip_readonly(data)
        
        try:
            validated_data = product_schema.load(data, partial=True)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400
        
        writable_fields = ['code', 'name', 'spec', 'unit', 'status']
        for key, value in validated_data.items():
            if key in writable_fields:
                setattr(product, key, value)
        
        try:
            db.session.commit()
            logger.info(f"Product {product.code} updated")
            return {'code': 200, 'message': '更新成功', 'data': product_schema.dump(product)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update product: {e}")
            return {'code': 400, 'message': '更新失败，请检查输入参数'}, 400

    @token_required
    def delete(self, current_user, id):
        product = Product.query.get_or_404(id)
        code = product.code
        db.session.delete(product)
        db.session.commit()
        logger.info(f"Product {code} deleted")
        return {'code': 200, 'message': '删除成功'}


@api.route('/equipments')
class EquipmentList(Resource):
    @token_required
    def get(self, current_user):
        keyword = request.args.get('keyword', '').strip()
        query = Equipment.query
        if keyword:
            query = query.filter(
                db.or_(
                    Equipment.code.ilike(f'%{keyword}%'),
                    Equipment.name.ilike(f'%{keyword}%')
                )
            )
        equipments = query.all()
        return {'code': 200, 'data': [equipment_schema.dump(e) for e in equipments]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        try:
            validated_data = equipment_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400
        
        if Equipment.query.filter_by(code=validated_data.get('code')).first():
            return {'code': 400, 'message': '设备编码已存在'}, 400
        
        try:
            equipment = Equipment(**validated_data)
            db.session.add(equipment)
            db.session.commit()
            logger.info(f"Equipment {equipment.code} created")
            return {'code': 200, 'message': '创建成功', 'data': equipment_schema.dump(equipment)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create equipment: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/equipments/<int:id>')
class EquipmentDetail(Resource):
    @token_required
    def get(self, current_user, id):
        equipment = Equipment.query.get_or_404(id)
        return {'code': 200, 'data': equipment_schema.dump(equipment)}

    @token_required
    def put(self, current_user, id):
        equipment = Equipment.query.get_or_404(id)
        data = request.get_json()
        data = strip_readonly(data)
        
        try:
            validated_data = equipment_schema.load(data, partial=True)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400
        
        writable_fields = ['code', 'name', 'model', 'line', 'status', 'last_maintained_at']
        for key, value in validated_data.items():
            if key in writable_fields:
                setattr(equipment, key, value)
        
        try:
            db.session.commit()
            logger.info(f"Equipment {equipment.code} updated")
            return {'code': 200, 'message': '更新成功', 'data': equipment_schema.dump(equipment)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update equipment: {e}")
            return {'code': 400, 'message': '更新失败，请检查输入参数'}, 400

    @token_required
    def delete(self, current_user, id):
        equipment = Equipment.query.get_or_404(id)
        code = equipment.code
        db.session.delete(equipment)
        db.session.commit()
        logger.info(f"Equipment {code} deleted")
        return {'code': 200, 'message': '删除成功'}


@api.route('/employees')
class EmployeeList(Resource):
    @token_required
    def get(self, current_user):
        keyword = request.args.get('keyword', '').strip()
        query = Employee.query
        if keyword:
            query = query.filter(
                db.or_(
                    Employee.emp_no.ilike(f'%{keyword}%'),
                    Employee.name.ilike(f'%{keyword}%')
                )
            )
        employees = query.all()
        return {'code': 200, 'data': [employee_schema.dump(e) for e in employees]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        try:
            validated_data = employee_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400
        
        if Employee.query.filter_by(emp_no=validated_data.get('emp_no')).first():
            return {'code': 400, 'message': '员工编号已存在'}, 400
        
        try:
            employee = Employee(**validated_data)
            db.session.add(employee)
            db.session.commit()
            logger.info(f"Employee {employee.emp_no} created")
            return {'code': 200, 'message': '创建成功', 'data': employee_schema.dump(employee)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create employee: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/employees/<int:id>')
class EmployeeDetail(Resource):
    @token_required
    def get(self, current_user, id):
        employee = Employee.query.get_or_404(id)
        return {'code': 200, 'data': employee_schema.dump(employee)}

    @token_required
    def put(self, current_user, id):
        employee = Employee.query.get_or_404(id)
        data = request.get_json()
        data = strip_readonly(data)
        
        try:
            validated_data = employee_schema.load(data, partial=True)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400
        
        writable_fields = ['emp_no', 'name', 'team', 'skill_level', 'phone', 'status']
        for key, value in validated_data.items():
            if key in writable_fields:
                setattr(employee, key, value)
        
        try:
            db.session.commit()
            logger.info(f"Employee {employee.emp_no} updated")
            return {'code': 200, 'message': '更新成功', 'data': employee_schema.dump(employee)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update employee: {e}")
            return {'code': 400, 'message': '更新失败，请检查输入参数'}, 400

    @token_required
    def delete(self, current_user, id):
        employee = Employee.query.get_or_404(id)
        emp_no = employee.emp_no
        db.session.delete(employee)
        db.session.commit()
        logger.info(f"Employee {emp_no} deleted")
        return {'code': 200, 'message': '删除成功'}
