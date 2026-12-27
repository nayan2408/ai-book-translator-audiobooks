// The voice, in a worker: text to sound, and sound to small encoded parts. Ending the worker
// gives all its memory back.
const lib = new URL('../lib/kokoro/', import.meta.url);
const RATE = 24000, MOST = 505;  // The model takes 510 sounds at a time, and would drop the rest without a word.
let tts, codec;

const does = {
  async load({ model, device, dtype }) {
    const { KokoroTTS, env } = await import(new URL('kokoro.js', lib));
    env.wasmPaths = lib.href;
    const seen = {};
    tts = await KokoroTTS.from_pretrained(model, { device, dtype, progress_callback: p => {
      if (p.status !== 'progress' || !(p.total > 1e7)) return;
      seen[p.file] = p; postMessage({ progress: [p.loaded, p.total] });
    } });
    const own = tts.tokenizer;
    tts.tokenizer = (sounds, options) => { if (sounds.length > MOST) throw Error('too long'); return own(sounds, options); };
    codec = await encoding();
    return codec.name;
  },
  // `careful` also cuts a text the model fails on, so that one odd word cannot stop a book.
  async say({ text, voice, speed, careful }) {
    const lost = [];
    const say = async part => {
      try {
        const { audio } = await tts.generate(part, { voice, speed });
        if (!audio.length || !Number.isFinite(audio[audio.length >> 1]) || !audio.some(s => Math.abs(s) > 1e-3)) throw Error('no sound came out');
        return [audio];
      } catch (error) {
        if (!careful && error.message !== 'too long') throw error;
        const middle = part.indexOf(' ', part.length >> 1);
        if (part.length < 12 || middle < 0) { lost.push(part); return []; }
        return [...await say(part.slice(0, middle)), ...await say(part.slice(middle + 1))];
      }
    };
    return { samples: joined(await say(text)), lost };
  },
  async encode({ pieces }) {  // [samples, seconds of silence after them]
    const all = joined(pieces.flatMap(([samples, gap]) => [samples, new Float32Array(Math.round(gap * RATE))]));
    let peak = 0; for (const s of all) peak = Math.max(peak, Math.abs(s));
    if (peak > 1) for (let i = 0; i < all.length; i++) all[i] /= peak;
    return encode(all);
  },
};

function joined(pieces) {
  const all = new Float32Array(pieces.reduce((n, p) => n + p.length, 0));
  let at = 0; for (const p of pieces) { all.set(p, at); at += p.length; }
  return all;
}

// AAC plays everywhere. Where the browser cannot make it, Opus.
async function encoding() {
  const aac = { codec: 'mp4a.40.2', sampleRate: RATE, numberOfChannels: 1, bitrate: 64000 };
  const opus = { codec: 'opus', sampleRate: RATE, numberOfChannels: 1, bitrate: 48000 };
  const can = async config => { try { return (await AudioEncoder.isConfigSupported(config)).supported; } catch { return false; } };
  // Every encoder starts with a moment of silence of its own: `delay`, in samples.
  if (await can(aac)) return { name: 'aac', config: aac, rate: RATE, frame: 1024, delay: 2112 };
  if (await can(opus)) return { name: 'opus', config: opus, rate: 48000, frame: 960, delay: 156 };
  throw Error('This browser cannot make sound files. A current Chrome, Edge, Safari or Firefox can');
}

async function encode(samples) {
  const frames = []; let config, failed;
  const encoder = new AudioEncoder({ error: e => { failed = e; }, output: (chunk, about) => {
    const bytes = new Uint8Array(chunk.byteLength); chunk.copyTo(bytes); frames.push(bytes);
    if (about?.decoderConfig?.description) config ??= new Uint8Array(ArrayBuffer.isView(about.decoderConfig.description) ? about.decoderConfig.description.buffer.slice(about.decoderConfig.description.byteOffset, about.decoderConfig.description.byteOffset + about.decoderConfig.description.byteLength) : about.decoderConfig.description);
  } });
  encoder.configure(codec.config);
  const whole = joined([samples, new Float32Array(2 * codec.delay)]);  // So that the end is not cut off.
  for (let at = 0; at < whole.length; at += RATE) {
    const data = whole.subarray(at, at + RATE);
    const sound = new AudioData({ format: 'f32-planar', sampleRate: RATE, numberOfChannels: 1, numberOfFrames: data.length, timestamp: at / RATE * 1e6, data });
    encoder.encode(sound); sound.close();
  }
  await encoder.flush(); encoder.close();
  if (failed) throw failed;
  if (!config && codec.name === 'opus') config = Uint8Array.of(...new TextEncoder().encode('OpusHead'), 1, 1, 56, 1, 0xc0, 0x5d, 0, 0, 0, 0, 0);
  return { data: joinedBytes(frames), sizes: frames.map(f => f.length), config: [...config], codec: codec.name, rate: codec.rate, frame: codec.frame, delay: codec.delay / RATE };
}

function joinedBytes(frames) {
  const all = new Uint8Array(frames.reduce((n, f) => n + f.length, 0));
  let at = 0; for (const f of frames) { all.set(f, at); at += f.length; }
  return all;
}

onmessage = async ({ data: { id, name, args } }) => {
  try {
    const ok = await does[name](...args);
    postMessage({ id, ok }, [ok?.samples?.buffer, ok?.data?.buffer].filter(Boolean));
  } catch (error) { postMessage({ id, error: String(error?.message ?? error) }); }
};
