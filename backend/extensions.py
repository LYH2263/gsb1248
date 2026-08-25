import logging
from flask_sqlalchemy import SQLAlchemy
from flask_restx import Api
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

logger = logging.getLogger(__name__)

db = SQLAlchemy()
api = Api(title='Labelease API', description='制造业简易生产展示记录系统 API', prefix='/api')
limiter = Limiter(key_func=get_remote_address, default_limits=["200 per day", "50 per hour"])
