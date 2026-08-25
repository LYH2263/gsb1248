from flask import Flask


def register_routes(app: Flask):
    from routes import auth, catalog, orders, reports
    api = app.config.get('API')
