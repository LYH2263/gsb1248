import logging
from flask import request, current_app
from flask_restx import Resource
from marshmallow import ValidationError
from functools import wraps
import jwt

from extensions import db, api
from models import User, ProductionOrder, ProcessRecord, ExceptionRecord, Equipment
from schemas import order_schema, process_record_schema, exception_schema

logger = logging.getLogger(__name__)


def assert_equipment_usable(equipment_id):
    """Abnormal equipment (e.g. overdue inspection) must not be used in new process records."""
    if not equipment_id:
        return None
    equipment = Equipment.query.get(equipment_id)
    if not equipment:
        return {'code': 400, 'message': '所选设备不存在'}, 400
    if equipment.status == 'abnormal':
        return {'code': 400, 'message': f'设备 {equipment.name} 状态异常（逾期未点检），不能用于新的工序记录'}, 400
    return None

# Readonly / dump-only keys that must never reach order_schema.load()
ORDER_READONLY_KEYS = {'id', 'created_at', 'product'}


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


@api.route('/orders')
class OrderList(Resource):
    @token_required
    def get(self, current_user):
        orders = ProductionOrder.query.all()
        return {'code': 200, 'data': [order_schema.dump(o) for o in orders]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        # Strip readonly keys the frontend may send by mistake
        data = {k: v for k, v in data.items() if k not in ORDER_READONLY_KEYS}
        try:
            validated_data = order_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400
        
        if ProductionOrder.query.filter_by(order_no=validated_data.get('order_no')).first():
            return {'code': 400, 'message': '订单编号已存在'}, 400
        
        try:
            order = ProductionOrder(**validated_data)
            db.session.add(order)
            db.session.commit()
            logger.info(f"Order {order.order_no} created")
            return {'code': 200, 'message': '创建成功', 'data': order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create order: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/orders/<int:id>')
class OrderDetail(Resource):
    @token_required
    def get(self, current_user, id):
        order = ProductionOrder.query.get_or_404(id)
        return {'code': 200, 'data': order_schema.dump(order)}

    @token_required
    def put(self, current_user, id):
        order = ProductionOrder.query.get_or_404(id)
        data = request.get_json()
        # Strip readonly keys the frontend may send by mistake
        data = {k: v for k, v in data.items() if k not in ORDER_READONLY_KEYS}
        try:
            validated_data = order_schema.load(data, partial=True)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400
        
        writable_fields = ['order_no', 'product_id', 'planned_qty', 'completed_qty', 'status', 'start_time', 'due_time']
        for key, value in validated_data.items():
            if key in writable_fields:
                setattr(order, key, value)
        
        try:
            db.session.commit()
            logger.info(f"Order {order.order_no} updated")
            return {'code': 200, 'message': '更新成功', 'data': order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update order: {e}")
            return {'code': 400, 'message': '更新失败，请检查输入参数'}, 400


@api.route('/process-records')
class ProcessRecordList(Resource):
    @token_required
    def get(self, current_user):
        records = ProcessRecord.query.all()
        return {'code': 200, 'data': [process_record_schema.dump(r) for r in records]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        try:
            validated_data = process_record_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        equipment_error = assert_equipment_usable(validated_data.get('equipment_id'))
        if equipment_error:
            return equipment_error

        try:
            record = ProcessRecord(**validated_data)
            db.session.add(record)
            db.session.commit()
            logger.info(f"Process record created")
            return {'code': 200, 'message': '创建成功', 'data': process_record_schema.dump(record)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create process record: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/process-records/<int:id>')
class ProcessRecordDetail(Resource):
    @token_required
    def get(self, current_user, id):
        record = ProcessRecord.query.get_or_404(id)
        return {'code': 200, 'data': process_record_schema.dump(record)}

    @token_required
    def put(self, current_user, id):
        record = ProcessRecord.query.get_or_404(id)
        data = request.get_json()
        
        try:
            validated_data = process_record_schema.load(data, partial=True)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        if 'equipment_id' in validated_data:
            equipment_error = assert_equipment_usable(validated_data.get('equipment_id'))
            if equipment_error:
                return equipment_error

        writable_fields = ['order_id', 'process_name', 'equipment_id', 'employee_id', 'planned_qty', 'good_qty', 'defect_qty', 'process_time', 'remark']
        for key, value in validated_data.items():
            if key in writable_fields:
                setattr(record, key, value)
        
        try:
            db.session.commit()
            return {'code': 200, 'message': '更新成功', 'data': process_record_schema.dump(record)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update process record: {e}")
            return {'code': 400, 'message': '更新失败，请检查输入参数'}, 400


@api.route('/exceptions')
class ExceptionList(Resource):
    @token_required
    def get(self, current_user):
        exceptions = ExceptionRecord.query.all()
        return {'code': 200, 'data': [exception_schema.dump(e) for e in exceptions]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        try:
            validated_data = exception_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400
        
        try:
            exception = ExceptionRecord(**validated_data)
            db.session.add(exception)
            db.session.commit()
            logger.info(f"Exception reported for order {exception.order_id}")
            return {'code': 200, 'message': '创建成功', 'data': exception_schema.dump(exception)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create exception: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/exceptions/<int:id>')
class ExceptionDetail(Resource):
    @token_required
    def get(self, current_user, id):
        exception = ExceptionRecord.query.get_or_404(id)
        return {'code': 200, 'data': exception_schema.dump(exception)}

    @token_required
    def put(self, current_user, id):
        exception = ExceptionRecord.query.get_or_404(id)
        data = request.get_json()
        
        try:
            validated_data = exception_schema.load(data, partial=True)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400
        
        writable_fields = ['order_id', 'process_record_id', 'type', 'severity', 'description', 'status', 'reported_by', 'occurred_at', 'resolved_at']
        for key, value in validated_data.items():
            if key in writable_fields:
                setattr(exception, key, value)
        
        try:
            db.session.commit()
            logger.info(f"Exception {exception.id} updated")
            return {'code': 200, 'message': '更新成功', 'data': exception_schema.dump(exception)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update exception: {e}")
            return {'code': 400, 'message': '更新失败，请检查输入参数'}, 400
