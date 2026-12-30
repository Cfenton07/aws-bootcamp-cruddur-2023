from lib.db import db

# Release K. When each user last read their notifications. The notifications
# themselves are not stored: they are derived from activities and likes, so
# there is nothing to back-fill. No existing table is changed.
# Folded into schema.sql with the stamp bumped to this prefix.
class CreateNotificationReadsMigration:
  def migrate_sql():
    data = """
    CREATE TABLE IF NOT EXISTS public.notification_reads (
      user_uuid UUID PRIMARY KEY REFERENCES public.users(uuid) ON DELETE CASCADE,
      last_read_at TIMESTAMP NOT NULL
    );
    """
    return data

  def rollback_sql():
    data = """
    DROP TABLE IF EXISTS public.notification_reads;
    """
    return data

  def migrate():
    db.query_commit(CreateNotificationReadsMigration.migrate_sql(), {})

  def rollback():
    db.query_commit(CreateNotificationReadsMigration.rollback_sql(), {})
