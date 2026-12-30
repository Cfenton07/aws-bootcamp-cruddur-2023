import React from "react";
import { useParams } from 'react-router-dom';

import DesktopNavigation  from '../components/DesktopNavigation';
import DesktopSidebar     from '../components/DesktopSidebar';
import ActivityFeed from '../components/ActivityFeed';
import ReplyForm from '../components/ReplyForm';

import { checkAuth, getAccessToken } from '../components/lib/CheckAuth';

// /post/<uuid> (Release J): one post and its replies. This is the address the
// Share button hands out, so it works for signed-out visitors as well.
export default function PostPage() {
  const [user, setUser] = React.useState(null);
  const [activities, setActivities] = React.useState([]);
  // 'loading' | 'done' | 'missing' | 'error'
  const [status, setStatus] = React.useState('loading');
  const [poppedReply, setPoppedReply] = React.useState(false);
  const [replyActivity, setReplyActivity] = React.useState({});
  const { uuid } = useParams();

  React.useEffect(() => {
    checkAuth(setUser);
  }, []);

  React.useEffect(() => {
    let ignore = false;
    const load = async () => {
      setStatus('loading');
      setActivities([]);
      try {
        const headers = {};
        const accessToken = await getAccessToken();
        if (accessToken) {
          headers['Authorization'] = `Bearer ${accessToken}`;
        }
        const res = await fetch(
          `${process.env.REACT_APP_BACKEND_URL}/api/activities/${encodeURIComponent(uuid)}`,
          { method: "GET", headers: headers }
        );
        if (ignore) return;
        if (res.status === 404) {
          setStatus('missing');
          return;
        }
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (ignore) return;
        setActivities([data]);
        setStatus('done');
      } catch (err) {
        console.log('post failed to load', err);
        if (!ignore) setStatus('error');
      }
    };
    load();
    return () => { ignore = true; };
  }, [uuid]);

  let emptyText = null;
  if (status === 'missing') {
    emptyText = 'This crud is gone. Posts disappear when their time is up.';
  } else if (status === 'error') {
    emptyText = 'Could not load this crud. Please try again.';
  }

  return (
    <article>
      <DesktopNavigation user={user} />
      <div className='content'>
        <ReplyForm
          activity={replyActivity}
          popped={poppedReply}
          setPopped={setPoppedReply}
          setActivities={setActivities}
          activities={activities}
        />
        <ActivityFeed
          title="Crud"
          setReplyActivity={setReplyActivity}
          setPopped={setPoppedReply}
          activities={activities}
          emptyText={emptyText}
        />
      </div>
      <DesktopSidebar user={user} />
    </article>
  );
}
