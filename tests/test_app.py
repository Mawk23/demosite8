import os
import tempfile
from app import app, init_db


def create_test_db(tmp_path):
    dbfile = tmp_path / 'test_users.db'
    # configure the app module to use this db file
    app_module_path = os.path.dirname(__file__)  # unused but keep
    # set DATABASE attribute in app module
    import importlib
    mod = importlib.import_module('app')
    mod.DATABASE = str(dbfile)
    mod.init_db()
    return mod


def test_register_and_list(tmp_path):
    mod = create_test_db(tmp_path)
    client = mod.app.test_client()

    # Register a user
    resp = client.post('/register', data={
        'username': 'tester1',
        'email': 'tester1@example.com',
        'bio': 'Hello'
    }, follow_redirects=True)

    assert resp.status_code == 200
    assert b'Registration successful' in resp.data or b'tester1' in resp.data

    # Check user appears on index
    resp = client.get('/')
    assert b'tester1' in resp.data


def test_profile_edit(tmp_path):
    mod = create_test_db(tmp_path)
    client = mod.app.test_client()

    # create user
    resp = client.post('/register', data={
        'username': 'editme',
        'email': 'editme@example.com',
        'bio': 'orig'
    }, follow_redirects=True)
    assert resp.status_code == 200

    # find user id by listing
    resp = client.get('/')
    assert b'editme' in resp.data

    # retrieve profile page by scanning links (simple parse)
    # fallback: try id 1
    resp = client.get('/profile/1')
    if b'editme' not in resp.data:
        # try id 2
        resp = client.get('/profile/2')

    assert b'editme' in resp.data

    # edit profile
    # assume id 1 for tests environment
    resp = client.post('/profile/1/edit', data={
        'username': 'edited',
        'email': 'edited@example.com',
        'bio': 'updated'
    }, follow_redirects=True)

    assert resp.status_code == 200
    assert b'Profile updated' in resp.data or b'edited' in resp.data
