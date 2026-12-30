import { Link } from "react-router-dom";
import {ReactComponent as HomeIcon} from './svg/home.svg';
import {ReactComponent as NotificationsIcon} from './svg/notifications.svg';
import {ReactComponent as ProfileIcon} from './svg/profile.svg';
import {ReactComponent as PeopleIcon} from './svg/people.svg';
import {ReactComponent as SearchIcon} from './svg/search.svg';
import {ReactComponent as MoreIcon} from './svg/more.svg';
import {ReactComponent as MessagesIcon} from './svg/messages.svg';

export default function DesktopNavigationLink(props) {
  const classes = ()=> {
    const classes = ['primary']
    if (props.handle === props.active) {
      classes.push('active')
    }
    return classes.join(' ')
  }

  const icon = ()=> {
    switch(props.handle){
      case 'home':
        return <HomeIcon className='icon' />
        break;
      case 'notifications':
        return <NotificationsIcon className='icon' />
        break;
      case 'profile':
        return <ProfileIcon className='icon' />
        break;
      case 'more':
        return <MoreIcon className='icon' />
        break;
      case 'search':
        return <SearchIcon className='icon' />
      case 'messages':
        return <MessagesIcon className='icon' />
        break;
      case 'people':
        return <PeopleIcon className='icon' />
        break;
    }
  }

  return (
    <Link to={props.url} className={classes()} href="#">
      {icon()}
      <span>{props.name}</span>
      {props.badge > 0 &&
        <div className='nav_badge' aria-label={`${props.badge} unread`}>{props.badge > 9 ? '9+' : props.badge}</div>}
    </Link>
  );
}