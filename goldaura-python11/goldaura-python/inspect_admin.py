import sys
import importlib
print('sys.path[0]=', sys.path[0])
print('importing app...')
import app
print('app module file', app.__file__)
print('admin_bp object', getattr(app, 'admin_bp', None))
print('view funcs containing admin:', sorted([k for k in app.app.view_functions if 'admin' in k]))
print('has admin_dashboard', 'admin_dashboard' in app.app.view_functions)
print('has admin.admin_dashboard', 'admin.admin_dashboard' in app.app.view_functions)
print('register_blueprint admin_bp registered', getattr(app.admin_bp, 'registered', None))
print('sys.modules["blueprints.admin"]', 'blueprints.admin' in sys.modules)
print('sys.modules["blueprints.admin.routes"]', 'blueprints.admin.routes' in sys.modules)
print('admin_bp from blueprints.admin', getattr(importlib.import_module('blueprints.admin'), 'admin_bp', None))
