-- Posts and replies whose text contains the search term (Release J).
-- %(pattern)s is built by services/search.py, which escapes the wildcards.
-- Expired posts never match, nor do replies whose thread has expired.
SELECT
  activities.uuid,
  users.display_name,
  users.handle,
  users.cognito_user_id,
  activities.message,
  (
    SELECT COUNT(*)
    FROM public.activities c
    WHERE c.reply_to_activity_uuid = activities.uuid
      AND (c.expires_at IS NULL OR c.expires_at > LOCALTIMESTAMP)
  ) AS replies_count,
  activities.likes_count,
  EXISTS (
    SELECT 1
    FROM public.likes
    JOIN public.users likers ON likers.uuid = likes.user_uuid
    WHERE likes.activity_uuid = activities.uuid
      AND likers.cognito_user_id = %(cognito_user_id)s
  ) AS liked_by_me,
  activities.reply_to_activity_uuid,
  activities.expires_at,
  activities.created_at
FROM public.activities
JOIN public.users ON users.uuid = activities.user_uuid
LEFT JOIN public.activities root ON root.uuid = activities.reply_to_activity_uuid
WHERE activities.message ILIKE %(pattern)s
  AND (activities.expires_at IS NULL OR activities.expires_at > LOCALTIMESTAMP)
  AND (root.expires_at IS NULL OR root.expires_at > LOCALTIMESTAMP)
ORDER BY activities.created_at DESC
LIMIT 50
