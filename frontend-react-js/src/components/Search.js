import './Search.css';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

// The search box (Release J). Enter opens /search?q=..., so a search has its
// own address: Back works and the results can be bookmarked.
export default function Search({ initialValue = '', autoFocus = false }) {
  const [term, setTerm] = useState(initialValue);
  const navigate = useNavigate();

  // Follow the address when it changes, for example on Back.
  useEffect(() => {
    setTerm(initialValue);
  }, [initialValue]);

  const onsubmit = (event) => {
    event.preventDefault();
    const trimmed = term.trim();
    if (trimmed) {
      navigate('/search?q=' + encodeURIComponent(trimmed));
    }
  };

  return (
    <form className='search_field' role='search' onSubmit={onsubmit}>
      <input
        type='text'
        enterKeyHint='search'
        aria-label='Search Cruddur'
        placeholder='Search Cruddur'
        maxLength={100}
        autoFocus={autoFocus}
        value={term}
        onChange={(event) => setTerm(event.target.value)}
      />
    </form>
  );
}
