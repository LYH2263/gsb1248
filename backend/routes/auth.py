import datetime
import logging
from functools import wraps
from flask import request, current_app
from flask_restx import Resource
from marshmallow import ValidationError
from werkzeug.security import check_password_hash
import jwt

from extensions import db, api, limiter
from models import User
from schemas import user_login_schema, user_schema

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


@api.route('/auth/login')
class AuthLogin(Resource):
    @limiter.limit("5 per minute")
    def post(self):
        data = request.get_json()
        try:
            user_login_schema.load(data)
        except ValidationError as err:
            return {'code': 400, 'message': '参数错误', 'errors': err.messages}, 400

        user = User.query.filter_by(username=data['username']).first()
        if not user or not check_password_hash(user.password_hash, data['password']):
            return {'code': 401, 'message': '用户名或密码错误'}, 401

        token = jwt.encode({
            'user_id': user.id,
            'username': user.username,
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=current_app.config['JWT_EXPIRATION_HOURS'])
        }, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')

        logger.info(f"User {user.username} logged in successfully")
        return {
            'code': 200,
            'message': '登录成功',
            'data': {
                'token': token,
                'user': user_schema.dump(user)
            }
        }


@api.route('/auth/me')
class AuthMe(Resource):
    @token_required
    def get(self, current_user):
        return {
            'code': 200,
            'data': user_schema.dump(current_user)
        }


@api.route('/auth/logout')
class AuthLogout(Resource):
    @token_required
    def post(self, current_user):
        logger.info(f"User {current_user.username} logged out")
        return {'code': 200, 'message': '退出成功'}, 200
