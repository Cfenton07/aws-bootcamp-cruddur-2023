-- The caller's 50 newest notifications (Release K): replies to their posts and
-- likes on their posts or replies, by other people. Derived on each request
-- from activities and likes, so nothing has to be kept in step.
-- Expired posts and replies never notify. A reply always hangs off the
-- thread's root (see create_reply.sql), so the root's author is notified.
WITH me AS (
  SELECT users.uuid
  FROM public.users
  WHERE users.cognito_user_id = %(cognito_user_id)s
),
mine AS (
  SELECT activities.uuid, activities.message
  FROM public.activities
  JOIN me ON me.uuid = activities.user_uuid
  LEFT JOIN public.activities root ON root.uuid = activities.reply_to_activity_uuid
  WHERE (activities.expires_at IS NULL OR activities.expires_at > LOCALTIMESTAMP)
    AND (root.expires_at IS NULL OR root.expires_at > LOCALTIMESTAMP)
),
events AS (
  SELECT
    'reply' AS kind,
    replies.uuid AS activity_uuid,
    replies.user_uuid AS actor_uuid,
    replies.message,
    replies.created_at
  FROM public.activities replies
  JOIN mine ON mine.uuid = replies.reply_to_activity_uuid
  WHERE (replies.expires_at IS NULL OR replies.expires_at > LOCALTIMESTAMP)
  UNION ALL
  SELECT
    'like' AS kind,
    mine.uuid AS activity_uuid,
    likes.user_uuid AS actor_uuid,
    mine.message,
    likes.created_at
  FROM public.likes
  JOIN mine ON mine.uuid = likes.activity_uuid
)
SELECT
  events.kind,
  events.activity_uuid,
  events.message,
  events.created_at,
  actors.handle,
  actors.display_name,
  actors.cognito_user_id,
  events.created_at > COALESCE(
    (SELECT reads.last_read_at
     FROM public.notification_reads reads
     JOIN me ON me.uuid = reads.user_uuid),
    '-infinity'::timestamp
  ) AS unread
FROM events
JOIN public.users actors ON actors.uuid = events.actor_uuid
WHERE events.actor_uuid NOT IN (SELECT me.uuid FROM me)
ORDER BY events.created_at DESC
LIMIT 50
