// How this browser can encode sound. AAC plays everywhere; where it cannot be made, Opus.
export const RATE = 24000;  // What the voice speaks at.

export async function encoding() {
  const aac = rate => ({ codec: 'mp4a.40.2', sampleRate: rate, numberOfChannels: 1, bitrate: 64000 });
  const opus = { codec: 'opus', sampleRate: RATE, numberOfChannels: 1, bitrate: 48000 };
  const can = async config => { try { return (await AudioEncoder.isConfigSupported(config)).supported; } catch { return false; } };
  // Every encoder starts with a moment of silence of its own: `delay`, in samples.
  for (const rate of [RATE, 2 * RATE]) if (await can(aac(rate))) return { name: 'aac', config: aac(rate), rate, frame: 1024, delay: 2112 };
  if (await can(opus)) return { name: 'opus', config: opus, rate: 48000, frame: 960, delay: 312 };
  throw Error('This browser cannot make sound files. A current Chrome or Edge can');
}

const TAPS = Array.from({ length: 16 }, (_, k) => { const x = k + .5; return Math.sin(Math.PI * x) / (Math.PI * x) * Math.cos(Math.PI * x / 32) ** 2; });
export function doubled(samples) {  // The same sound at twice the rate.
  const all = new Float32Array(samples.length * 2);
  for (let i = 0; i < samples.length; i++) {
    let between = 0;
    for (let k = 0; k < 16; k++) between += TAPS[k] * ((samples[i - k] ?? 0) + (samples[i + 1 + k] ?? 0));
    all[2 * i] = samples[i]; all[2 * i + 1] = between;
  }
  return all;
}

// Without the silence at both ends: what is 60 dB below the loudest stretch. The kit does the
// same (trim in kokoro-onnx), so that pauses are as long here as there.
export function trimmed(samples) {
  const step = 512, half = 1024, levels = [];
  for (let at = 0; at <= samples.length; at += step) {
    let sum = 0;
    for (let i = Math.max(0, at - half); i < Math.min(samples.length, at + half); i++) sum += samples[i] ** 2;
    levels.push(sum);
  }
  const least = Math.max(...levels) * 1e-6, heard = level => level > least;
  return samples.slice(levels.findIndex(heard) * step, (levels.findLastIndex(heard) + 1) * step);
}
