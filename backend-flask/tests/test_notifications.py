"""Release K: notifications, derived from replies and likes."""
from tests.base import ApiTest


class NotificationsTest(ApiTest):
  def list(self, user):
    return self.get('/api/notifications', user).get_json()

  def unread(self, user):
    return self.get('/api/notifications/unread_count', user).get_json()['unread_count']

  def reply(self, post, user, message='hi'):
    self.assertEqual(self.send(f'/api/activities/{post}/reply', user, message=message).status_code, 200)

  def like(self, post, user):
    self.assertEqual(self.send(f'/api/activities/{post}/like', user).status_code, 200)

  def read_all(self, user):
    return self.send('/api/notifications/read', user, until=self.list(user)[0]['created_at'])

  def test_reply_and_like_notify_the_author_newest_first(self):
    post = self.post('chris', 'my post')
    self.reply(post, 'sam', 'nice')
    self.like(post, 'alex')
    self.assertEqual(
      [(n['kind'], n['handle'], n['message'], n['unread']) for n in self.list('chris')],
      [('like', 'alex', 'my post', True), ('reply', 'sam', 'nice', True)])
    self.assertEqual(self.unread('chris'), 2)

  def test_only_the_author_is_notified(self):
    post = self.post('chris', 'my post')
    self.reply(post, 'sam')
    self.assertEqual(self.list('sam'), [])
    self.assertEqual(self.list('alex'), [])

  def test_your_own_replies_and_likes_do_not_notify_you(self):
    post = self.post('chris', 'my post')
    self.reply(post, 'chris')
    self.like(post, 'chris')
    self.assertEqual(self.list('chris'), [])

  def test_a_like_on_a_reply_notifies_the_replier(self):
    post = self.post('chris', 'my post')
    reply = self.post('sam', 'my reply', reply_to=post)
    self.like(reply, 'chris')
    self.assertEqual([(n['kind'], n['message']) for n in self.list('sam')], [('like', 'my reply')])

  def test_unliking_removes_the_notification(self):
    post = self.post('chris', 'my post')
    self.like(post, 'sam')
    self.send(f'/api/activities/{post}/unlike', 'sam')
    self.assertEqual(self.list('chris'), [])

  def test_expired_posts_and_replies_do_not_notify(self):
    gone = self.post('chris', 'gone', expires='-1 hour')
    self.post('sam', 'reply to gone', reply_to=gone)
    live = self.post('chris', 'live')
    self.post('sam', 'gone reply', reply_to=live, expires='-1 hour')
    self.assertEqual(self.list('chris'), [])

  def test_reading_clears_the_count_but_keeps_the_list(self):
    post = self.post('chris', 'my post')
    self.reply(post, 'sam')
    self.assertEqual(self.read_all('chris').status_code, 200)
    self.assertEqual(self.unread('chris'), 0)
    self.assertEqual([n['unread'] for n in self.list('chris')], [False])
    self.like(post, 'alex')
    self.assertEqual(self.unread('chris'), 1)

  def test_one_that_arrives_after_the_page_loaded_stays_unread(self):
    post = self.post('chris', 'my post')
    self.reply(post, 'sam')
    seen = self.list('chris')[0]['created_at']
    self.like(post, 'alex')
    self.send('/api/notifications/read', 'chris', until=seen)
    self.assertEqual([(n['kind'], n['unread']) for n in self.list('chris')], [('like', True), ('reply', False)])

  def test_read_time_never_goes_backwards_or_into_the_future(self):
    post = self.post('chris', 'my post')
    self.reply(post, 'sam')
    self.read_all('chris')
    self.send('/api/notifications/read', 'chris', until='2020-01-01T00:00:00')
    self.assertEqual(self.unread('chris'), 0)
    self.send('/api/notifications/read', 'chris', until='2999-01-01T00:00:00')
    self.like(post, 'alex')
    self.assertEqual(self.unread('chris'), 1)

  def test_reading_yours_does_not_touch_anyone_elses(self):
    self.like(self.post('chris', 'a'), 'alex')
    self.like(self.post('sam', 'b'), 'alex')
    self.read_all('chris')
    self.assertEqual((self.unread('chris'), self.unread('sam')), (0, 1))

  def test_signed_out_callers_get_401(self):
    self.assertEqual(self.get('/api/notifications').status_code, 401)
    self.assertEqual(self.get('/api/notifications/unread_count').status_code, 401)
    self.assertEqual(self.send('/api/notifications/read', until='2026-01-01').status_code, 401)

  def test_bad_read_requests_are_422(self):
    for body in ({}, {'until': ''}, {'until': 'yesterday-ish'}, {'until': 5}):
      self.assertEqual(self.send('/api/notifications/read', 'chris', **body).status_code, 422)
    self.assertEqual(self.send('/api/notifications/read', 'nobody', until='2026-01-01').status_code, 422)
