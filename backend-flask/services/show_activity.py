import uuid as uuid_lib

from lib.db import db
from services.activity_replies import ActivityReplies


class ShowActivity:
  """One post with all its replies (Release J). Replaces a bootcamp mock."""

  @staticmethod
  def run(activity_uuid, cognito_user_id=None):
    model = {
      'errors': None,
      'data': None
    }

    # A mistyped link is "not found" to the visitor, not a server error.
    try:
      uuid_lib.UUID(activity_uuid)
    except ValueError:
      model['errors'] = ['activity_not_found']
      return model

    activity = db.query_object_json(db.template('activities', 'show'), {
      'activity_uuid': activity_uuid,
      'cognito_user_id': cognito_user_id
    })
    # query_object_json returns the string "{}" when there is no row.
    if not isinstance(activity, dict):
      model['errors'] = ['activity_not_found']
      return model

    replies = ActivityReplies.run(activity['uuid'], cognito_user_id=cognito_user_id)
    activity['replies'] = replies['data']
    model['data'] = activity
    return model
