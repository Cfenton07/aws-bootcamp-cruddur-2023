import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import ActivityFeed from './components/ActivityFeed';
import DesktopNavigation from './components/DesktopNavigation';
import NotificationItem from './components/NotificationItem';

// Replaces the Create React App sample test, which looked for a "learn react"
// link that never existed in Cruddur (Release H).
jest.mock('aws-amplify/auth', () => ({
  fetchAuthSession: jest.fn(async () => ({})),
  getCurrentUser: jest.fn(),
  fetchUserAttributes: jest.fn(),
  signOut: jest.fn(),
}));

const activity = {
  uuid: 'a1', handle: 'sam', display_name: 'Sam', message: 'hello there',
  created_at: new Date().toISOString(), replies_count: 0, likes_count: 0,
};

const show = (ui) => render(<MemoryRouter>{ui}</MemoryRouter>);

test('a feed lists its posts and does not show the empty message', () => {
  show(<ActivityFeed activities={[activity]} emptyText="Nothing here" />);
  expect(screen.getByText('hello there')).toBeInTheDocument();
  expect(screen.queryByText('Nothing here')).not.toBeInTheDocument();
});

test('an empty feed shows the message only once the page passes it', () => {
  const { rerender } = show(<ActivityFeed activities={[]} emptyText={null} />);
  expect(screen.queryByText('Nothing here')).not.toBeInTheDocument();
  rerender(<MemoryRouter><ActivityFeed activities={[]} emptyText="Nothing here" /></MemoryRouter>);
  expect(screen.getByText('Nothing here')).toBeInTheDocument();
});

test('controls that do nothing are not on screen', () => {
  const { container } = show(<ActivityFeed activities={[activity]} />);
  expect(container.querySelector('.activity_action_repost')).toBeNull();
  show(<DesktopNavigation user={{ handle: 'sam', display_name: 'Sam' }} />);
  expect(screen.queryByText('More')).not.toBeInTheDocument();
});

test('Share copies a link to the post when there is no share sheet', async () => {
  const writeText = jest.fn(async () => {});
  Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
  show(<ActivityFeed activities={[activity]} />);
  screen.getByRole('button', { name: 'Share' }).click();
  expect(await screen.findByText('Link copied')).toBeInTheDocument();
  expect(writeText).toHaveBeenCalledWith('http://localhost/post/a1');
});

test('a notification says who did what and opens the thread', () => {
  const base = { activity_uuid: 'a1', handle: 'sam', display_name: 'Sam', message: 'hi', created_at: new Date().toISOString() };
  show(<>
    <NotificationItem notification={{ ...base, kind: 'reply', unread: true }} />
    <NotificationItem notification={{ ...base, kind: 'like', unread: false }} />
  </>);
  const [reply, like] = screen.getAllByRole('link');
  expect(reply).toHaveTextContent('Sam replied to you');
  expect(reply).toHaveTextContent('New');
  expect(reply).toHaveAttribute('href', '/post/a1');
  expect(like).toHaveTextContent('Sam liked your crud');
  expect(like).not.toHaveTextContent('New');
});
