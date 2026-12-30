"""Release J: search, and one post at its own address."""
import uuid

from tests.base import ApiTest


class SearchTest(ApiTest):
  def search(self, term, user=None):
    return self.client.get('/api/search', query_string={'term': term}, headers=self.headers(user))

  def posts(self, term):
    return [a['message'] for a in self.search(term).get_json()['activities']]

  def people(self, term):
    return [p['handle'] for p in self.search(term).get_json()['people']]

  def test_finds_posts_ignoring_case_newest_first(self):
    self.post('chris', 'Learning Terraform', age='2 hours')
    self.post('sam', 'terraform is fun', age='1 hour')
    self.post('sam', 'something else')
    self.assertEqual(self.posts('TERRAFORM'), ['terraform is fun', 'Learning Terraform'])

  def test_finds_people_by_handle_or_name_with_or_without_at(self):
    self.sql("UPDATE users SET display_name = 'Samantha Rivera' WHERE handle = 'sam'")
    self.assertEqual(self.people('rivera'), ['sam'])
    self.assertEqual(self.people('@SAM'), ['sam'])

  def test_never_returns_email_addresses(self):
    self.assertNotIn('example.com', self.search('sam').get_data(as_text=True))
    self.assertEqual(self.people('example.com'), [])

  def test_hides_expired_posts_and_replies_in_expired_threads(self):
    gone = self.post('chris', 'needle expired', expires='-1 hour')
    self.post('sam', 'needle in a dead thread', reply_to=gone)
    self.post('chris', 'needle live')
    self.assertEqual(self.posts('needle'), ['needle live'])

  def test_wildcard_characters_are_literal(self):
    self.post('chris', '100% done')
    self.post('chris', '100 things')
    self.post('chris', 'snake_case')
    self.post('chris', 'back\\slash')
    self.assertEqual(self.posts('100%'), ['100% done'])
    self.assertEqual(self.posts('_'), ['snake_case'])
    self.assertEqual(self.posts('\\'), ['back\\slash'])
    self.assertEqual(self.people('%'), [])

  def test_sql_in_the_term_is_just_text(self):
    self.post('chris', 'safe')
    self.assertEqual(self.posts("'; DROP TABLE users; --"), [])
    self.assertEqual(self.posts('safe'), ['safe'])

  def test_blank_and_too_long_terms_are_rejected(self):
    for term in ('', '   ', 'x' * 101):
      self.assertEqual(self.search(term).status_code, 422)
    self.assertEqual(self.client.get('/api/search').status_code, 422)
    self.assertEqual(self.search('@').status_code, 200)

  def test_liked_by_me_follows_the_viewer(self):
    post = self.post('chris', 'needle')
    self.send(f'/api/activities/{post}/like', 'sam')
    for user, liked in (('sam', True), ('alex', False), (None, False)):
      self.assertEqual(self.search('needle', user).get_json()['activities'][0]['liked_by_me'], liked)


class ShowPostTest(ApiTest):
  def test_signed_out_visitor_sees_the_post_and_all_replies(self):
    root = self.post('chris', 'root')
    for i in range(5):
      self.post('sam', f'reply {i}', reply_to=root, age=f'{10 - i} minutes')
    data = self.get(f'/api/activities/{root}').get_json()
    self.assertEqual((data['message'], data['handle'], data['replies_count']), ('root', 'chris', 5))
    self.assertEqual([r['message'] for r in data['replies']], [f'reply {i}' for i in range(5)])

  def test_a_replys_address_opens_its_thread(self):
    root = self.post('chris', 'root')
    reply = self.post('sam', 'reply', reply_to=root)
    self.assertEqual(self.get(f'/api/activities/{reply}').get_json()['uuid'], root)

  def test_expired_unknown_and_malformed_are_all_404(self):
    gone = self.post('chris', 'gone', expires='-1 hour')
    for address in (gone, str(uuid.uuid4()), 'not-a-uuid'):
      self.assertEqual(self.get(f'/api/activities/{address}').status_code, 404)
