"""Shared setup for the backend API tests (Release H).

These run the real Flask routes against a real Postgres, so the SQL is tested
too. Cognito is replaced by a fake: the token 'token-chris' means the user whose
cognito_user_id is 'chris'. No AWS service is called.

Every test RELOADS the schema, which drops all tables. To make that safe, the
tests refuse to run unless the database name ends in '_test'.

Run from backend-flask/:
    createdb cruddur_test
    export TEST_CONNECTION_URL=postgresql://postgres:password@localhost:5432/cruddur_test
    python3 -B -m unittest discover -s tests -t . -v
"""
import atexit
import os
import unittest
from unittest import mock
from urllib.parse import urlparse

TEST_URL = os.environ.get('TEST_CONNECTION_URL', '')
DB_NAME = urlparse(TEST_URL).path.lstrip('/')
if not DB_NAME.endswith('_test'):
  raise RuntimeError(
    "Set TEST_CONNECTION_URL to a database whose name ends in '_test'. "
    "These tests drop every table."
  )

os.environ['CONNECTION_URL'] = TEST_URL
os.environ['FRONTEND_URL'] = 'http://localhost:3000'
os.environ['BACKEND_URL'] = 'http://localhost:4567'
os.environ['AWS_REGION'] = 'us-east-1'
os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'
os.environ['AWS_COGNITO_USER_POOL_ID'] = 'us-east-1_test'
os.environ['AWS_COGNITO_USER_POOL_CLIENT_ID'] = 'test'
os.environ['AWS_EC2_METADATA_DISABLED'] = 'true'
os.environ['OTEL_SDK_DISABLED'] = 'true'

# Importing app.py downloads the Cognito keys and opens CloudWatch Logs.
with mock.patch('requests.get') as fake_get, \
     mock.patch('watchtower.CloudWatchLogHandler', side_effect=RuntimeError('off in tests')):
  fake_get.return_value.json.return_value = {'keys': []}
  import app as app_module

from lib.cognito_jwt_token import TokenVerifyError
from lib.db import db

atexit.register(db.pool.close)  # otherwise Python waits 20 s for pool threads

SCHEMA = os.path.join(os.path.dirname(__file__), '..', 'db', 'schema.sql')


def fake_verify(token, current_time=None):
  if not token or not token.startswith('token-'):
    raise TokenVerifyError('No token provided')
  return {'sub': token[len('token-'):]}


class ApiTest(unittest.TestCase):
  def setUp(self):
    with open(SCHEMA) as f:
      self.sql(f.read())
    patcher = mock.patch.object(app_module.cognito_jwt_token, 'verify', fake_verify)
    patcher.start()
    self.addCleanup(patcher.stop)
    self.client = app_module.app.test_client()
    for name in ('chris', 'sam', 'alex'):
      self.sql("""INSERT INTO users (display_name, email, handle, cognito_user_id)
                  VALUES (%s, %s, %s, %s)""",
               (name.title(), f'{name}@example.com', name, name))

  def sql(self, statement, params=None):
    with db.pool.connection() as conn:
      cur = conn.execute(statement, params)
      return cur.fetchall() if cur.description else None

  def post(self, handle, message, expires="1 day", reply_to=None, age="0 seconds"):
    """Insert a post directly. expires='-1 hour' is already expired; None never expires."""
    return str(self.sql("""
      INSERT INTO activities (user_uuid, message, reply_to_activity_uuid, expires_at, created_at)
      VALUES ((SELECT uuid FROM users WHERE handle = %s), %s, %s,
              LOCALTIMESTAMP + %s::interval, LOCALTIMESTAMP - %s::interval)
      RETURNING uuid""", (handle, message, reply_to, expires, age))[0][0])

  def headers(self, user):
    return {'Authorization': f'Bearer token-{user}'} if user else {}

  def get(self, path, user=None):
    return self.client.get(path, headers=self.headers(user))

  def send(self, path, user=None, **body):
    return self.client.post(path, headers=self.headers(user), json=body)
