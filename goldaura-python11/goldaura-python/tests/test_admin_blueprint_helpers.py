from services import admin_helpers


def test_admin_helper_module_exposes_shared_admin_dependencies():
    assert callable(admin_helpers.get_db)
    assert callable(admin_helpers.get_categories)
    assert callable(admin_helpers.get_about_page)
    assert callable(admin_helpers.get_home_hero)
    assert callable(admin_helpers.current_user)
    assert callable(admin_helpers.build_series)
    assert callable(admin_helpers.normalize_role_value)
    assert callable(admin_helpers.log_audit)
