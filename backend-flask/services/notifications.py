from lib.db import db


class Notifications:
  """Replies and likes on the caller's posts (Release K). Replaces a bootcamp mock."""

  @staticmethod
  def run(cognito_user_id):
    sql = db.template('notifications', 'list')
    return db.query_array_json(sql, {'cognito_user_id': cognito_user_id})

  @staticmethod
  def unread_count(cognito_user_id):
    # Counted from the same query as the page, so the badge and the page can
    # never disagree. Tops out at 50, and the badge shows "9+" well before.
    return sum(1 for n in Notifications.run(cognito_user_id) if n['unread'])

  @staticmethod
  def mark_read(cognito_user_id, until):
    model = {
      'errors': None,
      'data': None
    }
    if not isinstance(until, str) or not until:
      model['errors'] = ['until_blank']
      return model
    # None: a bad timestamp, or the caller has no users row.
    if db.query_commit(db.template('notifications', 'mark_read'), {
      'cognito_user_id': cognito_user_id,
      'until': until
    }) is None:
      model['errors'] = ['not_marked_read']
      return model
    model['data'] = {'success': True}
    return model
