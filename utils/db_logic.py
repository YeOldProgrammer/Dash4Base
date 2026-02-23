from .config import settings
from .extensions import db, migrate
from .db_models import User, AccessLog

def init_db(app):
    app.config['SQLALCHEMY_DATABASE_URI'] = settings.DATABASE_URL
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)
    migrate.init_app(app, db)

    with app.app_context():
        db.create_all()
