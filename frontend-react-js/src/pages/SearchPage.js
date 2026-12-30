import './PeoplePage.css';
import './SearchPage.css';
import React from "react";
import { Link, useSearchParams } from 'react-router-dom';

import DesktopNavigation  from '../components/DesktopNavigation';
import DesktopSidebar     from '../components/DesktopSidebar';
import ActivityFeed from '../components/ActivityFeed';
import ProfileAvatar from '../components/ProfileAvatar';
import ReplyForm from '../components/ReplyForm';
import Search from '../components/Search';

import { checkAuth, getAccessToken } from '../components/lib/CheckAuth';

// /search?q=term (Release J): matching people, then matching posts.
export default function SearchPage() {
  const [user, setUser] = React.useState(null);
  const [people, setPeople] = React.useState([]);
  const [activities, setActivities] = React.useState([]);
  // 'idle' (no term yet) | 'loading' | 'done' | 'error'
  const [status, setStatus] = React.useState('idle');
  const [poppedReply, setPoppedReply] = React.useState(false);
  const [replyActivity, setReplyActivity] = React.useState({});
  const [searchParams] = useSearchParams();
  const term = (searchParams.get('q') || '').trim();

  React.useEffect(() => {
    checkAuth(setUser);
  }, []);

  React.useEffect(() => {
    setPeople([]);
    setActivities([]);
    if (!term) {
      setStatus('idle');
      return;
    }
    // A slow answer to an earlier search must not replace a newer one.
    let ignore = false;
    const load = async () => {
      setStatus('loading');
      try {
        const headers = {};
        const accessToken = await getAccessToken();
        if (accessToken) {
          headers['Authorization'] = `Bearer ${accessToken}`;
        }
        const res = await fetch(
          `${process.env.REACT_APP_BACKEND_URL}/api/search?term=${encodeURIComponent(term)}`,
          { method: "GET", headers: headers }
        );
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        if (ignore) return;
        setPeople(data.people);
        setActivities(data.activities);
        setStatus('done');
      } catch (err) {
        console.log('search failed', err);
        if (!ignore) setStatus('error');
      }
    };
    load();
    return () => { ignore = true; };
  }, [term]);

  let note;
  if (status === 'idle') {
    note = 'Search for a person, a word or a #hashtag.';
  } else if (status === 'loading') {
    note = 'Searching...';
  } else if (status === 'error') {
    note = 'Search did not work. Please try again.';
  } else if (people.length === 0 && activities.length === 0) {
    note = `Nothing found for "${term}". Posts disappear when their time is up.`;
  }

  return (
    <article>
      <DesktopNavigation user={user} active={'search'} />
      <div className='content'>
        <ReplyForm
          activity={replyActivity}
          popped={poppedReply}
          setPopped={setPoppedReply}
          setActivities={setActivities}
          activities={activities}
        />
        <div className='search_page_box'>
          <Search initialValue={term} autoFocus={!term} />
        </div>
        {note && <div className='activity_feed_empty' role='status'>{note}</div>}
        {people.length > 0 && <>
          <h2 className='search_heading'>People</h2>
          <div className='people_list search_people'>
            {people.map(person => (
              <Link className="user" to={'/@' + person.handle} key={person.uuid}>
                <ProfileAvatar id={person.cognito_user_id} name={person.display_name} />
                <div className='identity'>
                  <span className="display_name">{person.display_name}</span>
                  <span className="handle">@{person.handle}</span>
                </div>
              </Link>
            ))}
          </div>
        </>}
        {activities.length > 0 && <div className='search_posts'>
          <ActivityFeed
            title="Posts"
            setReplyActivity={setReplyActivity}
            setPopped={setPoppedReply}
            activities={activities}
          />
        </div>}
      </div>
      <DesktopSidebar user={user} hideSearch />
    </article>
  );
}
