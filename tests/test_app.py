import importlib.util
from pathlib import Path


def load_app_module():
    """Dynamically load the top-level `app.py` as a module regardless of import path."""
    base = Path(__file__).resolve().parents[1]
    import sys
    # Ensure package imports from the app directory (so `forms` can be imported)
    sys.path.insert(0, str(base))
    app_path = base / 'app.py'
    spec = importlib.util.spec_from_file_location('app_module', str(app_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # clean up sys.path
    try:
        sys.path.pop(0)
    except Exception:
        pass
    return mod


def create_test_db(tmp_path, mod):
    dbfile = tmp_path / 'test_users.db'
    # Configure the app to use a temporary DB file for isolation
    mod.DATABASE = str(dbfile)
    mod.app.config['DATABASE'] = str(dbfile)
    # Initialize schema inside an application context so `g` is available
    with mod.app.app_context():
        mod.init_db(mod.app)
    # Disable CSRF during tests to simplify POSTing form data
    mod.app.config['WTF_CSRF_ENABLED'] = False
    return mod


def test_register_and_list(tmp_path):
    mod = load_app_module()
    mod = create_test_db(tmp_path, mod)
    client = mod.app.test_client()

    # Register a user
    resp = client.post('/register', data={
        'username': 'tester1',
        'email': 'tester1@example.com',
        'bio': 'Hello',
        'password': 's3cretpw',
        'confirm': 's3cretpw'
    }, follow_redirects=True)

    assert resp.status_code == 200
    assert (b'Registration successful' in resp.data) or (b'tester1' in resp.data)

    # Check user appears on index
    resp = client.get('/')
    assert b'tester1' in resp.data


def test_profile_edit(tmp_path):
    mod = load_app_module()
    mod = create_test_db(tmp_path, mod)
    client = mod.app.test_client()

    # create user
    resp = client.post('/register', data={
        'username': 'editme',
        'email': 'editme@example.com',
        'bio': 'orig',
        'password': 'editpw',
        'confirm': 'editpw'
    }, follow_redirects=True)
    assert resp.status_code == 200

    # find user id by listing
    resp = client.get('/')
    assert b'editme' in resp.data

    # try common profile id locations
    found = False
    for i in range(1, 5):
        r = client.get(f'/profile/{i}')
        if b'editme' in r.data:
            found = True
            user_id = i
            break
    assert found, 'Could not find created user profile'

    # edit profile
    resp = client.post(f'/profile/{user_id}/edit', data={
        'username': 'edited',
        'email': 'edited@example.com',
        'bio': 'updated'
    }, follow_redirects=True)

    assert resp.status_code == 200
    assert (b'Profile updated' in resp.data) or (b'edited' in resp.data)
