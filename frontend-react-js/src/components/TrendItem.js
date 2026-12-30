import './TrendItem.css';
import { Link } from 'react-router-dom';

// One "most liked this week" entry. Opens the post (Release J).
export default function TrendItem(props) {
  const trending = props.trending;
  const likes = trending.week_likes;

  return (
    <Link className="trending" to={'/post/' + trending.uuid}>
      <span className="message">{trending.message}</span>
      <span className="count">{trending.display_name} · {likes} {likes === 1 ? 'like' : 'likes'} this week</span>
    </Link>
  );
}
