import './NotificationsFeedPage.css';
import React from "react";

import DesktopNavigation  from '../components/DesktopNavigation';
import DesktopSidebar     from '../components/DesktopSidebar';
import ActivityFeed from '../components/ActivityFeed';
import NotificationItem from '../components/NotificationItem';

import { checkAuth, getAccessToken } from '../components/lib/CheckAuth';

// Replies and likes on your posts (Release K). Opening the page marks what it
// shows as read; the "New" labels stay until you leave.
export default function NotificationsFeedPage() {
  const [user, setUser] = React.useState(null);
  const [notifications, setNotifications] = React.useState([]);
  // 'loading' | 'done' | 'signed_out' | 'error'
  const [status, setStatus] = React.useState('loading');
  const dataFetchedRef = React.useRef(false);

  const loadData = async () => {
    const accessToken = await getAccessToken();
    if (!accessToken) {
      setStatus('signed_out');
      return;
    }
    const url = `${process.env.REACT_APP_BACKEND_URL}/api/notifications`;
    const headers = { 'Authorization': `Bearer ${accessToken}` };
    try {
      const res = await fetch(url, { headers: headers });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      setNotifications(data);
      setStatus('done');
      if (data.some(n => n.unread)) {
        // Only up to the newest one shown, so a reply that arrives while this
        // page is open still counts as unread.
        await fetch(url + '/read', {
          method: 'POST',
          headers: { ...headers, 'Content-Type': 'application/json' },
          body: JSON.stringify({ until: data[0].created_at })
        });
      }
    } catch (err) {
      console.log('notifications failed', err);
      setStatus(current => current === 'done' ? current : 'error');
    }
  };

  React.useEffect(()=>{
    //prevents double call
    if (dataFetchedRef.current) return;
    dataFetchedRef.current = true;

    checkAuth(setUser);
    loadData();
  }, [])

  let emptyText = null;
  if (status === 'signed_out') {
    emptyText = 'Sign in to see your notifications.';
  } else if (status === 'error') {
    emptyText = 'Could not load notifications. Please try again.';
  } else if (status === 'done' && notifications.length === 0) {
    emptyText = 'No notifications yet. Replies and likes on your cruds will show up here.';
  }

  return (
    <article>
      <DesktopNavigation user={user} active={'notifications'} />
      <div className='content'>
        <ActivityFeed title="Notifications" banner="notifications" activities={[]} emptyText={emptyText}>
          {notifications.map(n => (
            <NotificationItem key={`${n.kind}-${n.activity_uuid}-${n.handle}`} notification={n} />
          ))}
        </ActivityFeed>
      </div>
      <DesktopSidebar user={user} />
    </article>
  );
}
