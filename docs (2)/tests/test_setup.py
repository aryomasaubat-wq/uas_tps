"""
test_setup.py — Tes dasar untuk memastikan setup berjalan.
"""

import importlib


def test_flask_app_importable():
    """Pastikan app.py bisa di-import tanpa error."""
    app_module = importlib.import_module('app')
    assert hasattr(app_module, 'app')


def test_flask_app_is_flask_instance():
    """Pastikan objek 'app' adalah instance Flask."""
    from app import app
    from flask import Flask
    assert isinstance(app, Flask)


def test_dashboard_route_exists():
    """Pastikan route '/' (Dashboard) terdaftar."""
    from app import app
    rules = [rule.rule for rule in app.url_map.iter_rules()]
    assert '/' in rules


def test_data_directory_exists():
    """Pastikan folder data/projects/ tersedia."""
    import os
    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'projects')
    assert os.path.isdir(data_dir)


def test_dashboard_returns_200():
    """Pastikan halaman Dashboard mengembalikan kode 200."""
    from app import app
    client = app.test_client()
    response = client.get('/')
    assert response.status_code == 200


def test_core_package_importable():
    """Pastikan paket core dapat di-import."""
    import core
    assert core is not None


def test_viz_package_importable():
    """Pastikan paket viz dapat di-import."""
    import viz
    assert viz is not None


def test_reports_package_importable():
    """Pastikan paket reports dapat di-import."""
    import reports
    assert reports is not None
