-- Record how far the caller has read (Release K). "until" is the time of the
-- newest notification their page actually showed, so one that arrives while
-- the page is open stays unread. It never moves backwards or into the future.
INSERT INTO public.notification_reads (user_uuid, last_read_at)
SELECT users.uuid, LEAST(%(until)s::timestamp, LOCALTIMESTAMP)
FROM public.users
WHERE users.cognito_user_id = %(cognito_user_id)s
ON CONFLICT (user_uuid) DO UPDATE
SET last_read_at = GREATEST(notification_reads.last_read_at, EXCLUDED.last_read_at)
RETURNING user_uuid
