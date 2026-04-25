import { useEffect, useState } from 'react';

const KEY = 'rag.user_id';

function makeId() {
  return 'user-' + Math.random().toString(36).slice(2, 10);
}

export default function useUserId() {
  const [userId, setUserId] = useState(() => {
    const stored = localStorage.getItem(KEY);
    if (stored) return stored;
    const fresh = makeId();
    localStorage.setItem(KEY, fresh);
    return fresh;
  });

  useEffect(() => {
    localStorage.setItem(KEY, userId);
  }, [userId]);

  return [userId, setUserId];
}
