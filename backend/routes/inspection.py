import datetime
import logging
from flask import request, current_app
from flask_restx import Resource
from marshmallow import ValidationError
from functools import wraps
import jwt

from extensions import db, api
from models import User, Equipment, InspectionPlan, InspectionRecord, MaintenanceOrder
from schemas import inspection_plan_schema, inspection_record_schema, maintenance_order_schema

logger = logging.getLogger(__name__)

# Readonly keys the frontend may send by mistake
PLAN_READONLY_KEYS = {'id', 'created_at', 'next_due_at', 'equipment'}
RECORD_READONLY_KEYS = {'id', 'created_at', 'equipment_id', 'inspected_at', 'equipment'}
MAINTENANCE_READONLY_KEYS = {'id', 'order_no', 'created_at', 'completed_at', 'equipment'}

OVERDUE_GRACE_HOURS = 24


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


def sweep_overdue_inspections():
    """到期超 24 小时仍未点检的计划，自动将对应设备置为 abnormal。"""
    now = datetime.datetime.utcnow()
    deadline = now - datetime.timedelta(hours=OVERDUE_GRACE_HOURS)
    overdue_plans = InspectionPlan.query.filter(
        InspectionPlan.next_due_at.isnot(None),
        InspectionPlan.next_due_at < deadline
    ).all()
    changed = False
    for plan in overdue_plans:
        equipment = plan.equipment or Equipment.query.get(plan.equipment_id)
        if equipment and equipment.status != 'abnormal':
            equipment.status = 'abnormal'
            changed = True
            logger.warning(f"Equipment {equipment.code} set to abnormal: inspection overdue over {OVERDUE_GRACE_HOURS}h")
    if changed:
        db.session.commit()
    return len(overdue_plans)


def is_plan_overdue(plan):
    return plan.next_due_at is not None and plan.next_due_at < datetime.datetime.utcnow()


def dump_plan(plan):
    data = inspection_plan_schema.dump(plan)
    data['is_overdue'] = is_plan_overdue(plan)
    return data


@api.route('/inspection/plans')
class InspectionPlanList(Resource):
    @token_required
    def get(self, current_user):
        sweep_overdue_inspections()
        equipment_id = request.args.get('equipment_id', type=int)
        query = InspectionPlan.query
        if equipment_id:
            query = query.filter_by(equipment_id=equipment_id)
        plans = query.all()
        return {'code': 200, 'data': [dump_plan(p) for p in plans]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        data = {k: v for k, v in data.items() if k not in PLAN_READONLY_KEYS}
        try:
            validated_data = inspection_plan_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        equipment = Equipment.query.get(validated_data.get('equipment_id'))
        if not equipment:
            return {'code': 400, 'message': '设备不存在'}, 400
        if validated_data.get('cycle_days', 0) <= 0:
            return {'code': 400, 'message': '周期天数必须大于 0'}, 400
        if InspectionPlan.query.filter_by(equipment_id=equipment.id).first():
            return {'code': 400, 'message': '该设备已存在点检计划'}, 400

        try:
            now = datetime.datetime.utcnow()
            last_inspected_at = validated_data.get('last_inspected_at') or now
            plan = InspectionPlan(
                equipment_id=equipment.id,
                cycle_days=validated_data['cycle_days'],
                last_inspected_at=last_inspected_at,
                next_due_at=last_inspected_at + datetime.timedelta(days=validated_data['cycle_days'])
            )
            db.session.add(plan)
            db.session.commit()
            logger.info(f"Inspection plan created for equipment {equipment.code}")
            return {'code': 200, 'message': '创建成功', 'data': dump_plan(plan)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create inspection plan: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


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

    @token_required
    def post(self, current_user):
        data = request.get_json()
        data = {k: v for k, v in data.items() if k not in RECORD_READONLY_KEYS}
        try:
            validated_data = inspection_record_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        result = validated_data.get('result')
        if result not in ('normal', 'abnormal'):
            return {'code': 400, 'message': '点检结果必须为 normal 或 abnormal'}, 400

        plan = InspectionPlan.query.get(validated_data.get('plan_id'))
        if not plan:
            return {'code': 400, 'message': '点检计划不存在'}, 400
        equipment = plan.equipment or Equipment.query.get(plan.equipment_id)
        if not equipment:
            return {'code': 400, 'message': '设备不存在'}, 400

        try:
            now = datetime.datetime.utcnow()
            record = InspectionRecord(
                plan_id=plan.id,
                equipment_id=equipment.id,
                result=result,
                remark=validated_data.get('remark'),
                inspected_by=validated_data.get('inspected_by') or 'admin',
                inspected_at=now
            )
            db.session.add(record)

            # 刷新计划：上次点检时间与下次到期时间
            plan.last_inspected_at = now
            plan.next_due_at = now + datetime.timedelta(days=plan.cycle_days)

            if result == 'abnormal':
                equipment.status = 'abnormal'
            elif equipment.status == 'abnormal':
                # 正常点检可解除逾期停用（存在待处理保养工单时保持停用）
                has_open_order = MaintenanceOrder.query.filter_by(
                    equipment_id=equipment.id, status='pending'
                ).first()
                if not has_open_order:
                    equipment.status = 'normal'

            db.session.commit()
            logger.info(f"Inspection record created for equipment {equipment.code}, result={result}")
            return {'code': 200, 'message': '登记成功', 'data': inspection_record_schema.dump(record)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create inspection record: {e}")
            return {'code': 400, 'message': '登记失败，请检查输入参数'}, 400


@api.route('/inspection/maintenance-orders')
class MaintenanceOrderList(Resource):
    @token_required
    def get(self, current_user):
        equipment_id = request.args.get('equipment_id', type=int)
        query = MaintenanceOrder.query
        if equipment_id:
            query = query.filter_by(equipment_id=equipment_id)
        orders = query.order_by(MaintenanceOrder.created_at.desc()).all()
        return {'code': 200, 'data': [maintenance_order_schema.dump(o) for o in orders]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        data = {k: v for k, v in data.items() if k not in MAINTENANCE_READONLY_KEYS}
        try:
            validated_data = maintenance_order_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        equipment = Equipment.query.get(validated_data.get('equipment_id'))
        if not equipment:
            return {'code': 400, 'message': '设备不存在'}, 400

        try:
            order_no = 'MO' + datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S%f')
            order = MaintenanceOrder(
                order_no=order_no,
                equipment_id=equipment.id,
                inspection_record_id=validated_data.get('inspection_record_id'),
                description=validated_data.get('description'),
                status='pending'
            )
            db.session.add(order)
            db.session.commit()
            logger.info(f"Maintenance order {order_no} created for equipment {equipment.code}")
            return {'code': 200, 'message': '创建成功', 'data': maintenance_order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create maintenance order: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/inspection/maintenance-orders/<int:id>')
class MaintenanceOrderDetail(Resource):
    @token_required
    def put(self, current_user, id):
        order = MaintenanceOrder.query.get_or_404(id)
        data = request.get_json() or {}
        status = data.get('status')
        if status != 'completed':
            return {'code': 400, 'message': '仅支持将工单状态更新为 completed'}, 400
        if order.status == 'completed':
            return {'code': 400, 'message': '工单已完成'}, 400

        try:
            now = datetime.datetime.utcnow()
            order.status = 'completed'
            order.completed_at = now

            # 工单完成：设备恢复 normal 并刷新计划
            equipment = order.equipment or Equipment.query.get(order.equipment_id)
            if equipment:
                equipment.status = 'normal'
                equipment.last_maintained_at = now
                plan = InspectionPlan.query.filter_by(equipment_id=equipment.id).first()
                if plan:
                    plan.last_inspected_at = now
                    plan.next_due_at = now + datetime.timedelta(days=plan.cycle_days)

            db.session.commit()
            logger.info(f"Maintenance order {order.order_no} completed")
            return {'code': 200, 'message': '工单已完成', 'data': maintenance_order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to complete maintenance order: {e}")
            return {'code': 400, 'message': '操作失败，请稍后重试'}, 400
