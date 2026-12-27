// Everything this site keeps, in the browser's own database for this site: books and results,
// and each finished passage and part, so that a closed tab or a crash costs only the last one.
// The models are kept apart, by the libraries that load them.
const opened = new Promise((resolve, reject) => {
  const ask = indexedDB.open('books', 1);
  ask.onupgradeneeded = () => { for (const name of ['files', 'passages', 'parts', 'notes']) ask.result.createObjectStore(name); };
  ask.onsuccess = () => resolve(ask.result);
  ask.onerror = () => reject(ask.error);
});

async function run(shelf, mode, work) {
  const room = (await opened).transaction(shelf, mode);
  const asked = work(room.objectStore(shelf));
  return new Promise((resolve, reject) => {
    room.oncomplete = () => resolve(asked?.result);
    room.onabort = room.onerror = () => reject(room.error ?? asked?.error);
  });
}

export const get = (shelf, key) => run(shelf, 'readonly', s => s.get(key));
export const put = (shelf, key, value) => run(shelf, 'readwrite', s => s.put(value, key));
export const remove = (shelf, key) => run(shelf, 'readwrite', s => s.delete(key));
export const removeAll = (shelf, keys) => run(shelf, 'readwrite', s => { for (const key of keys) s.delete(key); });

// A file is {blob, time}. Newest first.
export const file = async name => (await get('files', name))?.blob;
export const save = (name, blob) => put('files', name, { blob, time: Date.now() });
export async function files() {
  const found = [];
  await run('files', 'readonly', s => {
    s.openCursor().onsuccess = e => {
      const at = e.target.result;
      if (at) { found.push({ name: at.key, time: at.value.time, size: at.value.blob.size }); at.continue(); }
    };
  });
  return found.sort((a, b) => b.time - a.time);
}
