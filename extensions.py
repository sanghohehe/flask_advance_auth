from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_caching import Cache

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
cache = Cache()

# Limiter with IP address key func
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[]  # <-- để rỗng; ta sẽ giới hạn theo từng route
)
