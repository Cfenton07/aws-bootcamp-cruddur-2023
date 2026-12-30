import './NotificationItem.css';
import { Link } from 'react-router-dom';
import ProfileAvatar from './ProfileAvatar';
import { renderEmoji } from '../lib/emoji';
import { timeAgo } from '../lib/DateTimeFormats';

const ACTION = {
  reply: 'replied to you',
  like: 'liked your crud',
};

// One notification (Release K). The whole row opens the thread.
export default function NotificationItem({ notification }) {
  return (
    <Link
      className={notification.unread ? 'notification_item unread' : 'notification_item'}
      to={'/post/' + notification.activity_uuid}
    >
      <ProfileAvatar id={notification.cognito_user_id} name={notification.display_name} />
      <div className='notification_text'>
        <div className='notification_title'>
          <strong>{notification.display_name}</strong> {ACTION[notification.kind]}
          {notification.unread && <span className='notification_new'>New</span>}
        </div>
        <div className='notification_message'>{renderEmoji(notification.message, 'n')}</div>
      </div>
      <div className='notification_time'>{timeAgo(notification.created_at)}</div>
    </Link>
  );
}
