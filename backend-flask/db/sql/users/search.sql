-- People whose handle or display name contains the search term (Release J).
-- Handles that START with the term come first. Email is never returned.
SELECT
  users.uuid,
  users.handle,
  users.display_name,
  users.cognito_user_id
FROM public.users
WHERE users.handle ILIKE %(pattern)s
   OR users.display_name ILIKE %(pattern)s
ORDER BY (users.handle ILIKE %(prefix)s) DESC, users.display_name ASC
LIMIT 10
