import './DesktopNavigation.css';
import { Link } from 'react-router-dom';
import {ReactComponent as Logo} from './svg/logo.svg';
import DesktopNavigationLink from '../components/DesktopNavigationLink';
import CrudButton from '../components/CrudButton';
import ProfileInfo from '../components/ProfileInfo';

export default function DesktopNavigation(props) {

  let button;
  let profile;
  let notificationsLink;
  let messagesLink;
  let peopleLink;
  let profileLink;
  if (props.user) {
    button = <CrudButton setPopped={props.setPopped} />;
    profile = <ProfileInfo user={props.user} handleSignOut={props.handleSignOut} />;
    notificationsLink = <DesktopNavigationLink 
      url="/notifications" 
      name="Notifications" 
      handle="notifications" 
      active={props.active} />;
    messagesLink = <DesktopNavigationLink 
      url="/messages"
      name="Messages"
      handle="messages" 
      active={props.active} />
    peopleLink = <DesktopNavigationLink 
      url="/people"
      name="People"
      handle="people" 
      active={props.active} />
    profileLink = <DesktopNavigationLink 
      url={"/@" + props.user.handle} 
      name="Profile"
      handle="profile"
      active={props.active} />
  }

  // The sidebar holds the only Join and Sign In links, and small screens hide
  // it. responsive.css shows these there instead (Release I).
  let authLinks;
  if (!props.user) {
    authLinks = <div className='nav_auth'>
                  <Link className='join_link' to='/signup'>Join</Link>
                  <Link to='/signin'>Sign In</Link>
                </div>;
  }

  return (
    <nav>
      <Logo className='logo' />
      <DesktopNavigationLink url="/" 
        name="Home"
        handle="home"
        active={props.active} />
      {/* Small screens only: on desktop the search box is in the sidebar. */}
      <div className='nav_search'>
        <DesktopNavigationLink url="/search"
          name="Search"
          handle="search"
          active={props.active} />
      </div>
      {notificationsLink}
      {messagesLink}
      {peopleLink}
      {profileLink}
      {authLinks}
      {button}
      {profile}
    </nav>
  );
}