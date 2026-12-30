"""Release H: a post disappears everywhere once its lifespan is over."""
from tests.base import ApiTest


class PostExpiryTest(ApiTest):
  def messages(self, path):
    return [a['message'] for a in self.get(path).get_json()]

  def test_home_hides_expired_and_keeps_live_and_never_expiring(self):
    self.post('chris', 'gone', expires='-1 minute')
    self.post('chris', 'live', expires='1 minute')
    self.post('chris', 'forever', expires=None)
    self.assertCountEqual(self.messages('/api/activities/home'), ['live', 'forever'])

  def test_post_created_through_the_api_is_visible_then_expires(self):
    res = self.send('/api/activities', 'chris', message='hello', ttl='1-hour')
    self.assertEqual(res.status_code, 200)
    self.assertEqual(self.messages('/api/activities/home'), ['hello'])
    self.sql("UPDATE activities SET expires_at = expires_at - interval '61 minutes'")
    self.assertEqual(self.messages('/api/activities/home'), [])

  def test_one_hour_really_means_one_hour(self):
    # Guards against a time zone slip between Python and Postgres.
    self.send('/api/activities', 'chris', message='hello', ttl='1-hour')
    minutes = self.sql("SELECT extract(epoch FROM expires_at - LOCALTIMESTAMP) / 60 FROM activities")[0][0]
    self.assertAlmostEqual(float(minutes), 60, delta=1)

  def test_reply_count_ignores_expired_replies(self):
    root = self.post('chris', 'root', expires=None)
    self.post('sam', 'old reply', expires='-1 hour', reply_to=root)
    self.post('sam', 'new reply', reply_to=root)
    item = self.get('/api/activities/home').get_json()[0]
    self.assertEqual(item['replies_count'], 1)
    self.assertEqual([r['message'] for r in item['replies']], ['new reply'])
    self.assertEqual(self.messages(f'/api/activities/{root}/replies'), ['new reply'])

  def test_replies_of_an_expired_post_are_hidden(self):
    root = self.post('chris', 'root', expires='-1 hour')
    self.post('sam', 'still live', reply_to=root)
    self.assertEqual(self.messages(f'/api/activities/{root}/replies'), [])

  def test_trending_hides_expired(self):
    for message, expires in (('gone', '-1 hour'), ('live', '1 hour')):
      uuid = self.post('chris', message, expires=expires)
      self.sql("INSERT INTO likes (user_uuid, activity_uuid) SELECT uuid, %s FROM users WHERE handle='sam'", (uuid,))
    self.assertEqual(self.messages('/api/activities/trending'), ['live'])

  def test_profile_hides_expired_and_count_matches(self):
    self.post('chris', 'gone', expires='-1 hour')
    self.post('chris', 'live')
    profile = self.get('/api/activities/@chris').get_json()['profile']
    self.assertEqual([a['message'] for a in profile['activities']], ['live'])
    self.assertEqual(profile['cruds_count'], 1)

  def test_profile_does_not_leak_an_expired_parents_text(self):
    gone = self.post('chris', 'secret', expires='-1 hour')
    live = self.post('chris', 'public')
    self.post('sam', 'to gone', reply_to=gone)
    self.post('sam', 'to live', reply_to=live)
    items = self.get('/api/activities/@sam').get_json()['profile']['activities']
    previews = {a['message']: a['reply_to']['preview'] for a in items}
    self.assertEqual(previews, {'to gone': None, 'to live': 'public'})

  def test_expired_posts_cannot_be_liked_or_replied_to(self):
    gone = self.post('chris', 'gone', expires='-1 hour')
    orphan = self.post('sam', 'reply to gone', reply_to=gone)
    self.assertEqual(self.send(f'/api/activities/{gone}/like', 'sam').status_code, 404)
    self.assertEqual(self.send(f'/api/activities/{gone}/reply', 'sam', message='x').status_code, 404)
    self.assertEqual(self.send(f'/api/activities/{orphan}/reply', 'sam', message='x').status_code, 404)

  def test_live_posts_still_accept_likes_and_replies(self):
    live = self.post('chris', 'live')
    self.assertEqual(self.send(f'/api/activities/{live}/like', 'sam').get_json()['likes_count'], 1)
    self.assertEqual(self.send(f'/api/activities/{live}/reply', 'sam', message='hi').status_code, 200)
    self.assertEqual(self.get('/api/activities/home').get_json()[0]['replies_count'], 1)
