const listeners = new Set();
let user = null;

function notify() {
  listeners.forEach(fn => fn(user));
}

export const store = {
  get user() { return user; },
  setUser(newUser) {
    user = newUser;
    if (newUser) {
      localStorage.setItem('user', JSON.stringify(newUser));
    } else {
      localStorage.removeItem('user');
    }
    notify();
  },
  async loadUser() {
    const stored = localStorage.getItem('user');
    if (stored) {
      try {
        user = JSON.parse(stored);
        notify();
        return user;
      } catch {
        localStorage.removeItem('user');
      }
    }
    return null;
  },
  clearUser() {
    user = null;
    localStorage.removeItem('user');
    notify();
  },
  onAuthChange(fn) {
    listeners.add(fn);
    if (user) fn(user);
    return () => listeners.delete(fn);
  },
};