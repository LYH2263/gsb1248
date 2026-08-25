import logging
import datetime
from flask import request, current_app
from flask_restx import Resource
from functools import wraps
import jwt

from extensions import db, api
from models import User, ProductionOrder, ProcessRecord, ExceptionRecord, Product, Equipment, Employee, InspectionPlan

logger = logging.getLogger(__name__)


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


@api.route('/dashboard/overview')
class DashboardOverview(Resource):
    @token_required
    def get(self, current_user):
        now = datetime.datetime.utcnow()
        overdue_threshold = now - datetime.timedelta(hours=24)
        plans = InspectionPlan.query.filter_by(is_active=True).all()
        overdue_count = 0
        for plan in plans:
            if plan.next_due_at and plan.next_due_at < now:
                overdue_count += 1
                if plan.next_due_at < overdue_threshold:
                    equipment = plan.equipment
                    if equipment and equipment.status != 'abnormal':
                        equipment.status = 'abnormal'
        db.session.commit()

        total_orders = ProductionOrder.query.count()
        pending_orders = ProductionOrder.query.filter_by(status='pending').count()
        in_progress_orders = ProductionOrder.query.filter_by(status='in_progress').count()
        completed_orders = ProductionOrder.query.filter_by(status='completed').count()
        total_products = Product.query.count()
        total_equipments = Equipment.query.count()
        total_employees = Employee.query.count()
        pending_exceptions = ExceptionRecord.query.filter_by(status='pending').count()

        return {
            'code': 200,
            'data': {
                'total_orders': total_orders,
                'pending_orders': pending_orders,
                'in_progress_orders': in_progress_orders,
                'completed_orders': completed_orders,
                'total_products': total_products,
                'total_equipments': total_equipments,
                'total_employees': total_employees,
                'pending_exceptions': pending_exceptions,
                'overdue_inspections': overdue_count
            }
        }


@api.route('/dashboard/trend')
class DashboardTrend(Resource):
    @token_required
    def get(self, current_user):
        start = request.args.get('start')
        end = request.args.get('end')

        query = db.session.query(
            db.func.date(ProcessRecord.created_at).label('date'),
            db.func.sum(ProcessRecord.good_qty).label('production'),
            db.func.sum(ProcessRecord.defect_qty).label('defects')
        ).group_by(db.func.date(ProcessRecord.created_at))

        if start:
            query = query.filter(db.func.date(ProcessRecord.created_at) >= start)
        if end:
            query = query.filter(db.func.date(ProcessRecord.created_at) <= end)

        results = query.order_by(db.func.date(ProcessRecord.created_at)).limit(7).all()

        if results:
            dates = [r.date for r in results]
            production = [r.production or 0 for r in results]
            defects = [r.defects or 0 for r in results]
        else:
            dates = ['2024-01-01', '2024-01-02', '2024-01-03', '2024-01-04', '2024-01-05', '2024-01-06', '2024-01-07']
            production = [0, 0, 0, 0, 0, 0, 0]
            defects = [0, 0, 0, 0, 0, 0, 0]

        return {
            'code': 200,
            'data': {
                'dates': dates,
                'production': production,
                'defects': defects
            }
        }


@api.route('/dashboard/exceptions')
class DashboardExceptions(Resource):
    @token_required
    def get(self, current_user):
        exceptions = ExceptionRecord.query.all()
        type_counts = {}
        for e in exceptions:
            type_name = e.type or '其他'
            type_counts[type_name] = type_counts.get(type_name, 0) + 1

        data = [{'name': k, 'value': v} for k, v in type_counts.items()]
        if not data:
            data = [{'name': '无异常', 'value': 0}]

        return {
            'code': 200,
            'data': data
        }


@api.route('/reports/production')
class ProductionReport(Resource):
    @token_required
    def get(self, current_user):
        start = request.args.get('start')
        end = request.args.get('end')

        orders_query = ProductionOrder.query
        if start:
            orders_query = orders_query.filter(ProductionOrder.created_at >= start)
        if end:
            orders_query = orders_query.filter(ProductionOrder.created_at <= end)

        orders = orders_query.all()

        total_orders = len(orders)
        total_planned_qty = sum(o.planned_qty or 0 for o in orders)
        total_completed_qty = sum(o.completed_qty or 0 for o in orders)

        total_defect_qty = 0
        details = []
        for order in orders:
            records = ProcessRecord.query.filter_by(order_id=order.id).all()
            defect_qty = sum(r.defect_qty or 0 for r in records)
            total_defect_qty += defect_qty
            completion_rate = (order.completed_qty / order.planned_qty * 100) if order.planned_qty else 0
            details.append({
                'order_no': order.order_no,
                'product': order.product.name if order.product else '-',
                'planned_qty': order.planned_qty,
                'completed_qty': order.completed_qty,
                'defect_qty': defect_qty,
                'rate': round(completion_rate, 1)
            })

        completion_rate = (total_completed_qty / total_planned_qty * 100) if total_planned_qty else 0

        return {
            'code': 200,
            'data': {
                'summary': {
                    'total_orders': total_orders,
                    'total_planned_qty': total_planned_qty,
                    'total_completed_qty': total_completed_qty,
                    'total_defect_qty': total_defect_qty,
                    'completion_rate': round(completion_rate, 1)
                },
                'details': details
            }
        }


@api.route('/reports/exceptions')
class ExceptionReport(Resource):
    @token_required
    def get(self, current_user):
        start = request.args.get('start')
        end = request.args.get('end')

        query = ExceptionRecord.query
        if start:
            query = query.filter(ExceptionRecord.created_at >= start)
        if end:
            query = query.filter(ExceptionRecord.created_at <= end)

        exceptions = query.all()

        total = len(exceptions)
        pending = sum(1 for e in exceptions if e.status == 'pending')
        resolved = sum(1 for e in exceptions if e.status == 'resolved')

        by_severity = {'high': 0, 'medium': 0, 'low': 0}
        by_type = {}
        for e in exceptions:
            by_severity[e.severity] = by_severity.get(e.severity, 0) + 1
            by_type[e.type] = by_type.get(e.type, 0) + 1

        details = []
        for ex_type in by_type:
            type_exceptions = [e for e in exceptions if e.type == ex_type]
            high_count = sum(1 for e in type_exceptions if e.severity == 'high')
            medium_count = sum(1 for e in type_exceptions if e.severity == 'medium')
            low_count = sum(1 for e in type_exceptions if e.severity == 'low')
            for severity in ['high', 'medium', 'low']:
                count = high_count if severity == 'high' else medium_count if severity == 'medium' else low_count
                if count > 0:
                    details.append({
                        'type': ex_type,
                        'severity': severity,
                        'count': count,
                        'resolved': sum(1 for e in type_exceptions if e.severity == severity and e.status == 'resolved')
                    })

        return {
            'code': 200,
            'data': {
                'total': total,
                'pending': pending,
                'resolved': resolved,
                'by_severity': by_severity,
                'by_type': by_type,
                'details': details
            }
        }
