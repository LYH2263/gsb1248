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

# 逾期超过该小时数仍未完成点检，自动将设备置为 abnormal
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
    """巡检所有点检计划：到期后超过 OVERDUE_GRACE_HOURS 小时仍未完成点检，
    自动把对应设备状态置为 abnormal 并把计划标记为 overdue。
    返回当前逾期未点检的计划数量。"""
    now = datetime.datetime.utcnow()
    overdue_count = 0
    plans = InspectionPlan.query.filter_by(status='active').all()
    changed = False
    for plan in plans:
        if not plan.next_due_at:
            continue
        if now > plan.next_due_at + datetime.timedelta(hours=OVERDUE_GRACE_HOURS):
            plan.status = 'overdue'
            equipment = Equipment.query.get(plan.equipment_id)
            if equipment and equipment.status != 'abnormal':
                equipment.status = 'abnormal'
                logger.info(f"Equipment {equipment.code} set to abnormal due to overdue inspection")
            changed = True
    if changed:
        db.session.commit()
    overdue_count = InspectionPlan.query.filter_by(status='overdue').count()
    return overdue_count


@api.route('/inspection/plans')
class InspectionPlanList(Resource):
    @token_required
    def get(self, current_user):
        # 每次读取前先执行逾期巡检，保证数据实时
        sweep_overdue_inspections()
        equipment_id = request.args.get('equipment_id')
        query = InspectionPlan.query
        if equipment_id:
            query = query.filter_by(equipment_id=int(equipment_id))
        plans = query.all()
        return {'code': 200, 'data': [inspection_plan_schema.dump(p) for p in plans]}

    @token_required
    def post(self, current_user):
        data = request.get_json() or {}
        try:
            validated = inspection_plan_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        equipment = Equipment.query.get(validated.get('equipment_id'))
        if not equipment:
            return {'code': 400, 'message': '设备不存在'}, 400

        cycle_days = validated.get('cycle_days') or 7
        last_inspected_at = validated.get('last_inspected_at') or datetime.datetime.utcnow()
        next_due_at = last_inspected_at + datetime.timedelta(days=cycle_days)

        try:
            plan = InspectionPlan(
                equipment_id=validated['equipment_id'],
                cycle_days=cycle_days,
                last_inspected_at=last_inspected_at,
                next_due_at=next_due_at,
                status='active'
            )
            db.session.add(plan)
            db.session.commit()
            logger.info(f"Inspection plan created for equipment {equipment.code}")
            return {'code': 200, 'message': '创建成功', 'data': inspection_plan_schema.dump(plan)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create inspection plan: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/inspection/records')
class InspectionRecordList(Resource):
    @token_required
    def get(self, current_user):
        equipment_id = request.args.get('equipment_id')
        query = InspectionRecord.query
        if equipment_id:
            query = query.filter_by(equipment_id=int(equipment_id))
        records = query.order_by(InspectionRecord.inspected_at.desc()).all()
        return {'code': 200, 'data': [inspection_record_schema.dump(r) for r in records]}

    @token_required
    def post(self, current_user):
        """登记本次点检结果（正常/异常）。异常时把设备置为 abnormal；
        无论结果如何都刷新计划的上次点检时间与下次到期时间。"""
        data = request.get_json() or {}
        try:
            validated = inspection_record_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        result = validated.get('result')
        if result not in ('normal', 'abnormal'):
            return {'code': 400, 'message': '点检结果只能为 normal 或 abnormal'}, 400

        equipment = Equipment.query.get(validated['equipment_id'])
        if not equipment:
            return {'code': 400, 'message': '设备不存在'}, 400

        now = datetime.datetime.utcnow()
        try:
            record = InspectionRecord(
                plan_id=validated.get('plan_id'),
                equipment_id=validated['equipment_id'],
                result=result,
                remark=validated.get('remark'),
                inspected_by=validated.get('inspected_by') or 'admin',
                inspected_at=now
            )
            db.session.add(record)

            # 刷新计划：完成点检即消除逾期，重算下次到期时间
            plan = None
            if validated.get('plan_id'):
                plan = InspectionPlan.query.get(validated['plan_id'])
            if not plan:
                plan = InspectionPlan.query.filter_by(equipment_id=equipment.id).first()
            if plan:
                plan.last_inspected_at = now
                plan.next_due_at = now + datetime.timedelta(days=plan.cycle_days or 7)
                plan.status = 'active'

            # 结果异常 → 设备置为 abnormal（不得再被新工序记录选用）
            # 结果正常 → 若此前因逾期被置为 abnormal，则恢复 normal
            if result == 'abnormal':
                equipment.status = 'abnormal'
            elif equipment.status == 'abnormal':
                equipment.status = 'normal'

            db.session.commit()
            logger.info(f"Inspection record ({result}) created for equipment {equipment.code}")
            return {'code': 200, 'message': '登记成功', 'data': inspection_record_schema.dump(record)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create inspection record: {e}")
            return {'code': 400, 'message': '登记失败，请检查输入参数'}, 400


@api.route('/inspection/maintenance-orders')
class MaintenanceOrderList(Resource):
    @token_required
    def get(self, current_user):
        orders = MaintenanceOrder.query.order_by(MaintenanceOrder.created_at.desc()).all()
        return {'code': 200, 'data': [maintenance_order_schema.dump(o) for o in orders]}

    @token_required
    def post(self, current_user):
        """据点检结果生成保养工单。生成后设备保持 abnormal（停用），
        待工单完成后恢复 normal。"""
        data = request.get_json() or {}
        try:
            validated = maintenance_order_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        equipment = Equipment.query.get(validated['equipment_id'])
        if not equipment:
            return {'code': 400, 'message': '设备不存在'}, 400

        order_no = validated.get('order_no') or f"MO{datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        try:
            order = MaintenanceOrder(
                order_no=order_no,
                equipment_id=validated['equipment_id'],
                inspection_record_id=validated.get('inspection_record_id'),
                description=validated.get('description'),
                status='pending'
            )
            db.session.add(order)
            # 生成保养工单意味着设备需检修，保持停用状态
            equipment.status = 'abnormal'
            db.session.commit()
            logger.info(f"Maintenance order {order_no} created for equipment {equipment.code}")
            return {'code': 200, 'message': '保养工单已生成', 'data': maintenance_order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create maintenance order: {e}")
            return {'code': 400, 'message': '生成失败，请检查输入参数'}, 400


@api.route('/inspection/maintenance-orders/<int:id>')
class MaintenanceOrderDetail(Resource):
    @token_required
    def put(self, current_user, id):
        """完成保养工单 → 设备恢复 normal，并刷新点检计划。"""
        order = MaintenanceOrder.query.get_or_404(id)
        data = request.get_json() or {}
        new_status = data.get('status')
        if new_status not in ('pending', 'completed'):
            return {'code': 400, 'message': '状态只能为 pending 或 completed'}, 400

        try:
            order.status = new_status
            if new_status == 'completed':
                now = datetime.datetime.utcnow()
                order.completed_at = now
                equipment = Equipment.query.get(order.equipment_id)
                if equipment:
                    equipment.status = 'normal'
                    equipment.last_maintained_at = now
                    # 保养完成，刷新对应点检计划
                    plan = InspectionPlan.query.filter_by(equipment_id=equipment.id).first()
                    if plan:
                        plan.last_inspected_at = now
                        plan.next_due_at = now + datetime.timedelta(days=plan.cycle_days or 7)
                        plan.status = 'active'
            db.session.commit()
            logger.info(f"Maintenance order {order.order_no} updated to {new_status}")
            return {'code': 200, 'message': '更新成功', 'data': maintenance_order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update maintenance order: {e}")
            return {'code': 400, 'message': '更新失败，请检查输入参数'}, 400
