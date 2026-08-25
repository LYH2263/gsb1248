import logging
import datetime
from flask import request, current_app
from flask_restx import Resource
from marshmallow import ValidationError
from functools import wraps
import jwt

from extensions import db, api
from models import (
    User, Equipment, InspectionPlan, InspectionRecord, MaintenanceOrder
)
from schemas import (
    inspection_plan_schema, inspection_record_schema, maintenance_order_schema
)

logger = logging.getLogger(__name__)

INSPECTION_PLAN_READONLY_KEYS = {'id', 'created_at', 'equipment'}
INSPECTION_RECORD_READONLY_KEYS = {'id', 'created_at', 'equipment', 'plan'}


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


def check_overdue_inspections():
    """检查逾期未点检的设备，超过24小时自动置为abnormal。"""
    now = datetime.datetime.utcnow()
    overdue_threshold = now - datetime.timedelta(hours=24)
    plans = InspectionPlan.query.filter_by(is_active=True).all()
    affected = []
    for plan in plans:
        if plan.next_due_at and plan.next_due_at < overdue_threshold:
            equipment = plan.equipment
            if equipment and equipment.status != 'abnormal':
                equipment.status = 'abnormal'
                affected.append(equipment.code)
    if affected:
        db.session.commit()
        logger.info(f"Equipment marked abnormal due to overdue inspection: {affected}")
    return affected


def calculate_next_due(last_inspection_at, cycle_days):
    if last_inspection_at:
        return last_inspection_at + datetime.timedelta(days=cycle_days)
    return None


def generate_maintenance_order_no():
    now = datetime.datetime.utcnow()
    prefix = 'MO' + now.strftime('%Y%m%d')
    count = MaintenanceOrder.query.filter(
        MaintenanceOrder.order_no.like(f'{prefix}%')
    ).count()
    return f'{prefix}{str(count + 1).zfill(4)}'


@api.route('/inspection/plans')
class InspectionPlanList(Resource):
    @token_required
    def get(self, current_user):
        check_overdue_inspections()
        plans = InspectionPlan.query.all()
        return {'code': 200, 'data': [inspection_plan_schema.dump(p) for p in plans]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        try:
            validated_data = inspection_plan_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        equipment = Equipment.query.get(validated_data.get('equipment_id'))
        if not equipment:
            return {'code': 400, 'message': '关联设备不存在'}, 400

        existing = InspectionPlan.query.filter_by(
            equipment_id=validated_data.get('equipment_id'), is_active=True
        ).first()
        if existing:
            return {'code': 400, 'message': '该设备已存在点检计划'}, 400

        try:
            cycle_days = validated_data.get('cycle_days', 7)
            last_inspection_at = validated_data.get('last_inspection_at')
            next_due_at = calculate_next_due(last_inspection_at, cycle_days)

            plan = InspectionPlan(
                equipment_id=validated_data['equipment_id'],
                cycle_days=cycle_days,
                last_inspection_at=last_inspection_at,
                next_due_at=next_due_at,
                is_active=validated_data.get('is_active', True)
            )
            db.session.add(plan)
            db.session.commit()
            logger.info(f"Inspection plan created for equipment {equipment.code}")
            return {'code': 200, 'message': '创建成功', 'data': inspection_plan_schema.dump(plan)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create inspection plan: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/inspection/plans/<int:id>')
class InspectionPlanDetail(Resource):
    @token_required
    def get(self, current_user, id):
        plan = InspectionPlan.query.get_or_404(id)
        return {'code': 200, 'data': inspection_plan_schema.dump(plan)}

    @token_required
    def put(self, current_user, id):
        plan = InspectionPlan.query.get_or_404(id)
        data = request.get_json()
        data = {k: v for k, v in data.items() if k not in INSPECTION_PLAN_READONLY_KEYS}

        try:
            validated_data = inspection_plan_schema.load(data, partial=True)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        writable_fields = ['equipment_id', 'cycle_days', 'last_inspection_at', 'next_due_at', 'is_active']
        for key, value in validated_data.items():
            if key in writable_fields:
                setattr(plan, key, value)

        if 'cycle_days' in validated_data or 'last_inspection_at' in validated_data:
            plan.next_due_at = calculate_next_due(plan.last_inspection_at, plan.cycle_days)

        try:
            db.session.commit()
            logger.info(f"Inspection plan {plan.id} updated")
            return {'code': 200, 'message': '更新成功', 'data': inspection_plan_schema.dump(plan)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update inspection plan: {e}")
            return {'code': 400, 'message': '更新失败，请检查输入参数'}, 400

    @token_required
    def delete(self, current_user, id):
        plan = InspectionPlan.query.get_or_404(id)
        plan.is_active = False
        db.session.commit()
        logger.info(f"Inspection plan {plan.id} deactivated")
        return {'code': 200, 'message': '删除成功'}


@api.route('/inspection/plans/<int:id>/record')
class InspectionRecordCreate(Resource):
    @token_required
    def post(self, current_user, id):
        plan = InspectionPlan.query.get_or_404(id)
        data = request.get_json()

        result = data.get('result')
        if result not in ('normal', 'abnormal'):
            return {'code': 400, 'message': '点检结果必须为 normal 或 abnormal'}, 400

        try:
            now = datetime.datetime.utcnow()
            record = InspectionRecord(
                plan_id=plan.id,
                equipment_id=plan.equipment_id,
                result=result,
                remark=data.get('remark'),
                inspector=data.get('inspector') or current_user.username,
                inspected_at=now
            )
            db.session.add(record)

            plan.last_inspection_at = now
            plan.next_due_at = calculate_next_due(now, plan.cycle_days)

            equipment = plan.equipment
            if result == 'abnormal':
                equipment.status = 'abnormal'
            elif equipment.status == 'abnormal':
                equipment.status = 'normal'

            db.session.commit()
            logger.info(f"Inspection record created for plan {plan.id}, result: {result}")
            return {'code': 200, 'message': '点检登记成功', 'data': inspection_record_schema.dump(record)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create inspection record: {e}")
            return {'code': 400, 'message': '点检登记失败'}, 400


@api.route('/inspection/records')
class InspectionRecordList(Resource):
    @token_required
    def get(self, current_user):
        equipment_id = request.args.get('equipment_id', type=int)
        query = InspectionRecord.query
        if equipment_id:
            query = query.filter_by(equipment_id=equipment_id)
        records = query.order_by(InspectionRecord.inspected_at.desc()).all()
        return {'code': 200, 'data': [inspection_record_schema.dump(r) for r in records]}


@api.route('/inspection/records/<int:id>/generate-maintenance')
class GenerateMaintenanceOrder(Resource):
    @token_required
    def post(self, current_user, id):
        record = InspectionRecord.query.get_or_404(id)

        if record.result != 'abnormal':
            return {'code': 400, 'message': '仅异常点检记录可生成保养工单'}, 400

        existing = MaintenanceOrder.query.filter_by(inspection_record_id=record.id).first()
        if existing:
            return {'code': 400, 'message': '该点检记录已生成保养工单'}, 400

        try:
            order_no = generate_maintenance_order_no()
            description = f"设备 {record.equipment.code if record.equipment else ''} 点检异常，需保养"
            if record.remark:
                description += f"；备注：{record.remark}"

            order = MaintenanceOrder(
                order_no=order_no,
                equipment_id=record.equipment_id,
                inspection_record_id=record.id,
                description=description,
                status='pending'
            )
            db.session.add(order)
            db.session.commit()
            logger.info(f"Maintenance order {order_no} generated from inspection record {id}")
            return {'code': 200, 'message': '保养工单生成成功', 'data': maintenance_order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to generate maintenance order: {e}")
            return {'code': 400, 'message': '生成保养工单失败'}, 400


@api.route('/maintenance/orders')
class MaintenanceOrderList(Resource):
    @token_required
    def get(self, current_user):
        orders = MaintenanceOrder.query.order_by(MaintenanceOrder.created_at.desc()).all()
        return {'code': 200, 'data': [maintenance_order_schema.dump(o) for o in orders]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        try:
            validated_data = maintenance_order_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        equipment = Equipment.query.get(validated_data.get('equipment_id'))
        if not equipment:
            return {'code': 400, 'message': '关联设备不存在'}, 400

        try:
            order_no = validated_data.get('order_no') or generate_maintenance_order_no()
            order = MaintenanceOrder(
                order_no=order_no,
                equipment_id=validated_data['equipment_id'],
                inspection_record_id=validated_data.get('inspection_record_id'),
                description=validated_data.get('description'),
                status=validated_data.get('status', 'pending'),
                assignee=validated_data.get('assignee')
            )
            db.session.add(order)
            db.session.commit()
            logger.info(f"Maintenance order {order.order_no} created")
            return {'code': 200, 'message': '创建成功', 'data': maintenance_order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create maintenance order: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/maintenance/orders/<int:id>')
class MaintenanceOrderDetail(Resource):
    @token_required
    def get(self, current_user, id):
        order = MaintenanceOrder.query.get_or_404(id)
        return {'code': 200, 'data': maintenance_order_schema.dump(order)}

    @token_required
    def put(self, current_user, id):
        order = MaintenanceOrder.query.get_or_404(id)
        data = request.get_json()

        writable_fields = ['description', 'status', 'assignee', 'completed_at']
        for key in writable_fields:
            if key in data:
                setattr(order, key, data[key])

        if data.get('status') == 'completed' and not order.completed_at:
            order.completed_at = datetime.datetime.utcnow()

        try:
            db.session.commit()
            logger.info(f"Maintenance order {order.order_no} updated")
            return {'code': 200, 'message': '更新成功', 'data': maintenance_order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update maintenance order: {e}")
            return {'code': 400, 'message': '更新失败'}, 400


@api.route('/inspection/overdue-count')
class OverdueInspectionCount(Resource):
    @token_required
    def get(self, current_user):
        check_overdue_inspections()
        now = datetime.datetime.utcnow()
        overdue_count = InspectionPlan.query.filter(
            InspectionPlan.is_active == True,
            InspectionPlan.next_due_at < now
        ).count()
        return {'code': 200, 'data': {'overdue_count': overdue_count}}
