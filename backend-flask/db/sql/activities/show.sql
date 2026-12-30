-- One thread, for the /post/<uuid> page (Release J). Given a reply's uuid it
-- returns the post the reply belongs to, so every link opens the whole thread.
-- No row when the post is unknown or has expired.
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
  activities.expires_at,
  activities.created_at
FROM public.activities requested
JOIN public.activities
  ON activities.uuid = COALESCE(requested.reply_to_activity_uuid, requested.uuid)
LEFT JOIN public.users ON users.uuid = activities.user_uuid
WHERE requested.uuid = %(activity_uuid)s::uuid
  AND (requested.expires_at IS NULL OR requested.expires_at > LOCALTIMESTAMP)
  AND (activities.expires_at IS NULL OR activities.expires_at > LOCALTIMESTAMP)
