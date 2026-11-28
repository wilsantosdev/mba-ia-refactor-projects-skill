from flask import Flask
from flask_cors import CORS
from config.settings import Config
from config.database import init_db, close_db
from views.routes import api_bp
from middlewares.error_handler import register_error_handlers


def create_app() -> Flask:
    """Composition root for the E-commerce API (MVC architecture)."""
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app)
    app.teardown_appcontext(close_db)

    register_error_handlers(app)
    app.register_blueprint(api_bp)

    return app


app = create_app()

if __name__ == "__main__":
    init_db()
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
