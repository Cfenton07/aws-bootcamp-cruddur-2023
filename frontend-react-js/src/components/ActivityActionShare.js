import { useEffect, useRef, useState } from 'react';
import {ReactComponent as ShareIcon} from './svg/share.svg';

// Share a link to one post (Release J). Phones (and some desktop browsers)
// have a built-in share sheet; everywhere else the link is copied.
export default function ActivityActionShare(props) {
  const [note, setNote] = useState(null);
  const timer = useRef(null);
  useEffect(() => () => clearTimeout(timer.current), []);

  const say = (text) => {
    setNote(text);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setNote(null), 2500);
  };

  const onclick = async () => {
    const url = `${window.location.origin}/post/${props.activity_uuid}`;
    if (navigator.share) {
      try {
        await navigator.share({ title: 'Cruddur', url: url });
        return;
      } catch (err) {
        // AbortError: the person closed the share sheet. Nothing went wrong.
        if (err.name === 'AbortError') return;
      }
    }
    try {
      await navigator.clipboard.writeText(url);
      say('Link copied');
    } catch (err) {
      console.log('copy failed', err);
      say('Could not copy the link');
    }
  };

  return (
    <div onClick={onclick} className="action activity_action_share" role="button" aria-label="Share">
      <ShareIcon className='icon' />
      {note && <span className='share_note' role='status'>{note}</span>}
    </div>
  )
}
