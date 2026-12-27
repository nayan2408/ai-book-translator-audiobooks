// The kit's own Python (kit/*.py), in a worker: reading books, cutting them up, checking what
// comes back, and writing the results. See kit/browser.py.
const lib = new URL('../lib/', import.meta.url);

const ready = (async () => {
  const { loadPyodide } = await import(new URL('pyodide/pyodide.mjs', lib));
  const fetched = name => fetch(new URL(name, lib)).then(r => { if (!r.ok) throw Error(`${name} was not found`); return r.arrayBuffer(); });
  const [py, packages, kit] = await Promise.all([loadPyodide({ indexURL: new URL('pyodide/', lib).href }), fetched('packages.zip'), fetched('kit.zip')]);
  py.unpackArchive(packages, 'zip', { extractDir: '/app' });
  py.unpackArchive(kit, 'zip', { extractDir: '/app' });
  py.FS.mkdirTree('/books');
  // Sound is made and stored outside Python here, so its library is not needed.
  await py.runPythonAsync(`
import sys, types
sys.path.insert(0, "/app")
sys.modules["soundfile"] = types.ModuleType("soundfile")
from kit import browser`);
  return py;
})();

const does = {
  put: (py, name, bytes) => { py.FS.writeFile(`/books/${name}`, bytes); },
  take: (py, name) => { const bytes = py.FS.readFile(`/books/${name}`); py.FS.unlink(`/books/${name}`); return bytes; },
  starts: (py, text, samples) => {
    const starts = py.pyimport('kit.browser').starts, given = py.toPy(samples), found = starts(text, given), list = found.toJs();
    for (const proxy of [starts, given, found]) proxy.destroy();
    return list;
  },
};

onmessage = async ({ data: { id, name, args } }) => {
  try {
    const py = await ready;
    let ok;
    if (does[name]) ok = does[name](py, ...args);
    else {
      const call = py.pyimport('kit.browser').call, said = JSON.parse(call(name, JSON.stringify(args)));
      call.destroy();
      if (said.error) throw Object.assign(Error(said.error), { plain: true });
      ok = said.ok;
    }
    postMessage({ id, ok }, ok instanceof Uint8Array ? [ok.buffer] : []);
  } catch (error) {
    postMessage({ id, error: error.plain ? error.message : `Something went wrong while working on the book: ${String(error.message ?? error).trim().split('\n').at(-1)}` });
  }
};
