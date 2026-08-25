import logging
import random
import datetime
from flask import request, current_app
from flask_restx import Resource
from marshmallow import ValidationError
from functools import wraps
import jwt

from extensions import db, api
from models import User, Equipment, InspectionPlan, InspectionRecord, MaintenanceOrder
from schemas import inspection_plan_schema, inspection_record_schema, maintenance_order_schema

logger = logging.getLogger(__name__)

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
        # Resource methods: args[0] is the Resource instance (self)
        return f(*args, current_user, **kwargs)
    return decorated


def as_naive_utc(dt):
    """Normalise possibly timezone-aware datetimes to naive UTC for comparison."""
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    return dt


def sync_overdue_status():
    """Auto-mark equipment as abnormal when its inspection is overdue beyond the 24h grace period.

    Rule: next_due_at + 24h < now  =>  equipment.status = 'abnormal'
    Safe to call repeatedly (startup, scheduler tick, before read endpoints).
    """
    now = datetime.datetime.utcnow()
    grace_limit = now - datetime.timedelta(hours=OVERDUE_GRACE_HOURS)
    changed = False
    plans = InspectionPlan.query.all()
    for plan in plans:
        due = as_naive_utc(plan.next_due_at)
        if due and due < grace_limit and plan.equipment and plan.equipment.status != 'abnormal':
            logger.info(
                f"Equipment {plan.equipment.code} inspection overdue since {due}, marking abnormal"
            )
            plan.equipment.status = 'abnormal'
            changed = True
    if changed:
        db.session.commit()
    return changed


def plan_to_dict(plan, now):
    data = inspection_plan_schema.dump(plan)
    due = as_naive_utc(plan.next_due_at)
    overdue = bool(due and due < now)
    data['plan_status'] = 'overdue' if overdue else 'normal'
    data['equipment_status'] = plan.equipment.status if plan.equipment else None
    latest = InspectionRecord.query.filter_by(plan_id=plan.id).order_by(
        InspectionRecord.inspected_at.desc()
    ).first()
    data['latest_result'] = latest.result if latest else None
    return data


def generate_maintenance_order_no():
    return f"MO{datetime.datetime.utcnow().strftime('%Y%m%d%H%M%S')}{random.randint(100, 999)}"


@api.route('/inspection/plans')
class InspectionPlanList(Resource):
    @token_required
    def get(self, current_user):
        sync_overdue_status()
        equipment_id = request.args.get('equipment_id', type=int)
        keyword = request.args.get('keyword', '').strip()
        query = InspectionPlan.query.join(Equipment)
        if equipment_id:
            query = query.filter(InspectionPlan.equipment_id == equipment_id)
        if keyword:
            query = query.filter(
                db.or_(
                    Equipment.code.ilike(f'%{keyword}%'),
                    Equipment.name.ilike(f'%{keyword}%')
                )
            )
        plans = query.all()
        now = datetime.datetime.utcnow()
        result = [plan_to_dict(p, now) for p in plans]
        result.sort(key=lambda item: item.get('next_due_at') or '9999')
        return {'code': 200, 'data': result}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        try:
            validated_data = inspection_plan_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        equipment = Equipment.query.get(validated_data['equipment_id'])
        if not equipment:
            return {'code': 400, 'message': '关联设备不存在'}, 400
        if InspectionPlan.query.filter_by(equipment_id=equipment.id).first():
            return {'code': 400, 'message': '该设备已存在点检计划'}, 400

        cycle_days = validated_data.get('cycle_days') or 7
        if cycle_days <= 0:
            return {'code': 400, 'message': '点检周期天数必须大于0'}, 400

        try:
            plan = InspectionPlan(
                equipment_id=equipment.id,
                cycle_days=cycle_days,
                remark=validated_data.get('remark')
            )
            plan.last_inspected_at = as_naive_utc(validated_data.get('last_inspected_at'))
            plan.next_due_at = (
                as_naive_utc(validated_data.get('next_due_at'))
                or datetime.datetime.utcnow() + datetime.timedelta(days=cycle_days)
            )
            db.session.add(plan)
            db.session.commit()
            logger.info(f"Inspection plan created for equipment {equipment.code}")
            return {'code': 200, 'message': '创建成功',
                    'data': plan_to_dict(plan, datetime.datetime.utcnow())}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create inspection plan: {e}")
            return {'code': 400, 'message': '创建失败，请检查输入参数'}, 400


@api.route('/inspection/plans/<int:id>')
class InspectionPlanDetail(Resource):
    @token_required
    def get(self, current_user, id):
        plan = InspectionPlan.query.get_or_404(id)
        return {'code': 200, 'data': plan_to_dict(plan, datetime.datetime.utcnow())}

    @token_required
    def put(self, current_user, id):
        plan = InspectionPlan.query.get_or_404(id)
        data = request.get_json()
        try:
            validated_data = inspection_plan_schema.load(data, partial=True)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        try:
            if 'cycle_days' in validated_data and validated_data['cycle_days']:
                cycle_days = validated_data['cycle_days']
                if cycle_days <= 0:
                    return {'code': 400, 'message': '点检周期天数必须大于0'}, 400
                plan.cycle_days = cycle_days
                anchor = as_naive_utc(plan.last_inspected_at) or datetime.datetime.utcnow()
                plan.next_due_at = anchor + datetime.timedelta(days=cycle_days)
            if 'remark' in validated_data:
                plan.remark = validated_data['remark']
            db.session.commit()
            logger.info(f"Inspection plan {plan.id} updated")
            return {'code': 200, 'message': '更新成功',
                    'data': plan_to_dict(plan, datetime.datetime.utcnow())}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update inspection plan: {e}")
            return {'code': 400, 'message': '更新失败，请检查输入参数'}, 400


@api.route('/inspection/records')
class InspectionRecordList(Resource):
    @token_required
    def get(self, current_user):
        sync_overdue_status()
        query = InspectionRecord.query
        plan_id = request.args.get('plan_id', type=int)
        equipment_id = request.args.get('equipment_id', type=int)
        if plan_id:
            query = query.filter(InspectionRecord.plan_id == plan_id)
        if equipment_id:
            query = query.filter(InspectionRecord.equipment_id == equipment_id)
        records = query.order_by(InspectionRecord.inspected_at.desc()).all()
        return {'code': 200, 'data': [inspection_record_schema.dump(r) for r in records]}

    @token_required
    def post(self, current_user):
        data = request.get_json()
        try:
            validated_data = inspection_record_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        plan = InspectionPlan.query.get(validated_data['plan_id'])
        if not plan:
            return {'code': 400, 'message': '点检计划不存在'}, 400

        try:
            now = datetime.datetime.utcnow()
            record = InspectionRecord(
                plan_id=plan.id,
                equipment_id=plan.equipment_id,
                result=validated_data['result'],
                remark=validated_data.get('remark'),
                inspector=validated_data.get('inspector') or current_user.username,
                inspected_at=as_naive_utc(validated_data.get('inspected_at')) or now
            )
            db.session.add(record)

            plan.last_inspected_at = now
            plan.next_due_at = now + datetime.timedelta(days=plan.cycle_days)

            equipment = plan.equipment
            if validated_data['result'] == 'abnormal':
                equipment.status = 'abnormal'
                logger.warning(f"Inspection of equipment {equipment.code} recorded as ABNORMAL")
            elif equipment.status == 'abnormal':
                equipment.status = 'normal'
                logger.info(f"Equipment {equipment.code} recovered to normal after inspection")

            db.session.commit()
            logger.info(f"Inspection record for equipment {equipment.code}: {record.result}")
            return {'code': 200, 'message': '点检登记成功',
                    'data': inspection_record_schema.dump(record)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create inspection record: {e}")
            return {'code': 400, 'message': '登记失败，请检查输入参数'}, 400


@api.route('/inspection/stats')
class InspectionStats(Resource):
    @token_required
    def get(self, current_user):
        sync_overdue_status()
        now = datetime.datetime.utcnow()
        plans = InspectionPlan.query.all()
        overdue_count = 0
        for p in plans:
            due = as_naive_utc(p.next_due_at)
            if due and due < now:
                overdue_count += 1
        return {
            'code': 200,
            'data': {
                'total_plans': len(plans),
                'overdue_count': overdue_count,
                'abnormal_equipments': Equipment.query.filter_by(status='abnormal').count(),
                'pending_maintenance': MaintenanceOrder.query.filter(
                    MaintenanceOrder.status != 'completed'
                ).count()
            }
        }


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

        source_record = None
        if validated_data.get('inspection_record_id'):
            source_record = InspectionRecord.query.get(validated_data['inspection_record_id'])
            if not source_record:
                return {'code': 400, 'message': '关联点检记录不存在'}, 400

        equipment_id = validated_data.get('equipment_id')
        if not equipment_id and source_record:
            equipment_id = source_record.equipment_id
        equipment = Equipment.query.get(equipment_id) if equipment_id else None
        if not equipment:
            return {'code': 400, 'message': '请指定需要保养的设备'}, 400

        description = validated_data.get('description')
        if not description and source_record:
            description = f"点检异常：{source_record.remark}" if source_record.remark else '点检发现异常，需保养处理'
        if not description:
            description = '设备保养工单'

        try:
            order = MaintenanceOrder(
                order_no=generate_maintenance_order_no(),
                equipment_id=equipment.id,
                inspection_record_id=source_record.id if source_record else None,
                description=description,
                assignee=validated_data.get('assignee'),
                created_by=current_user.username,
                status='pending'
            )
            db.session.add(order)
            db.session.commit()
            logger.info(f"Maintenance order {order.order_no} created for equipment {equipment.code}")
            return {'code': 200, 'message': '保养工单已生成',
                    'data': maintenance_order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to create maintenance order: {e}")
            return {'code': 400, 'message': '生成工单失败，请检查输入参数'}, 400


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
        try:
            validated_data = maintenance_order_schema.load(data, partial=True)
        except ValidationError as err:
            return {'code': 400, 'message': '参数校验失败', 'errors': err.messages}, 400

        try:
            if 'status' in validated_data and validated_data['status']:
                new_status = validated_data['status']
                if new_status == 'completed' and order.status != 'completed':
                    order.completed_at = datetime.datetime.utcnow()
                    equipment = order.equipment
                    equipment.last_maintained_at = datetime.datetime.utcnow()
                    if equipment.status in ('abnormal', 'maintenance'):
                        equipment.status = 'normal'
                order.status = new_status
            if 'assignee' in validated_data:
                order.assignee = validated_data['assignee']
            if 'description' in validated_data:
                order.description = validated_data['description']
            db.session.commit()
            logger.info(f"Maintenance order {order.order_no} updated to {order.status}")
            return {'code': 200, 'message': '更新成功',
                    'data': maintenance_order_schema.dump(order)}
        except Exception as e:
            db.session.rollback()
            logger.error(f"Failed to update maintenance order: {e}")
            return {'code': 400, 'message': '更新失败，请检查输入参数'}, 400
