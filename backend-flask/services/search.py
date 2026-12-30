from lib.db import db

MAX_TERM = 100


class Search:
  """People and posts matching a term (Release J). Replaces a bootcamp mock."""

  @staticmethod
  def escape_like(term):
    # In a LIKE pattern % and _ are wildcards. Escape them so that searching
    # for "100%" finds "100%" and not everything that contains "100".
    return term.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')

  @staticmethod
  def run(term, cognito_user_id=None):
    model = {
      'errors': None,
      'data': None
    }

    term = (term or '').strip()
    if len(term) < 1:
      model['errors'] = ['search_term_blank']
      return model
    if len(term) > MAX_TERM:
      model['errors'] = ['search_term_too_long']
      return model

    # "@sam" should find the person whose handle is stored as "sam".
    person = Search.escape_like(term.lstrip('@'))
    people = []
    if person:
      people = db.query_array_json(db.template('users', 'search'), {
        'pattern': f'%{person}%',
        'prefix': f'{person}%'
      })

    activities = db.query_array_json(db.template('activities', 'search'), {
      'pattern': f'%{Search.escape_like(term)}%',
      'cognito_user_id': cognito_user_id
    })

    model['data'] = {'people': people, 'activities': activities}
    return model
