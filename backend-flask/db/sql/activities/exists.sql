-- True only for a post that has not expired (Release H), so an expired post
-- can no longer be liked.
SELECT EXISTS (
  SELECT 1
  FROM public.activities
  WHERE activities.uuid = %(activity_uuid)s::uuid
    AND (activities.expires_at IS NULL OR activities.expires_at > LOCALTIMESTAMP)
)
