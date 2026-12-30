-- Can this post be replied to? (Release H) A reply always attaches to the
-- thread's root (see create_reply.sql), so BOTH the post and its root must
-- still be live. Otherwise the reply would be saved where nobody can see it.
SELECT EXISTS (
  SELECT 1
  FROM public.activities target
  LEFT JOIN public.activities root ON root.uuid = target.reply_to_activity_uuid
  WHERE target.uuid = %(activity_uuid)s::uuid
    AND (target.expires_at IS NULL OR target.expires_at > LOCALTIMESTAMP)
    AND (root.expires_at IS NULL OR root.expires_at > LOCALTIMESTAMP)
)
