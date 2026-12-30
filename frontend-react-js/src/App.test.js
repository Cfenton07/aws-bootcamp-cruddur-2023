import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import ActivityFeed from './components/ActivityFeed';
import DesktopNavigation from './components/DesktopNavigation';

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
