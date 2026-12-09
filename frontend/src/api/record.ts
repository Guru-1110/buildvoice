// Capture mono PCM directly so Safari and Chromium send the same WAV format.
export async function recordWav(onStop: (blob: Blob) => void) {
  if (!navigator.mediaDevices?.getUserMedia)
    throw new Error(
      "Microphone access requires HTTPS. You can upload or type instead.",
    );
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1 },
  });
  let ctx: AudioContext;
  try {
    ctx = new AudioContext({ sampleRate: 16000 });
    await ctx.resume();
  } catch (error) {
    stream.getTracks().forEach((t) => t.stop());
    throw error;
  }
  const input = ctx.createMediaStreamSource(stream);
  const processor = ctx.createScriptProcessor(2048, 1, 1);
  const chunks: Float32Array[] = [];
  let length = 0,
    stopped = false;
  const end = (discard = false) => {
    if (stopped) return;
    stopped = true;
    clearTimeout(timer);
    processor.disconnect();
    input.disconnect();
    stream.getTracks().forEach((t) => t.stop());
    void ctx.close();
    if (discard) return;
    const data = new ArrayBuffer(44 + length * 2),
      view = new DataView(data);
    const word = (at: number, value: string) =>
      Array.from(value).forEach((c, i) =>
        view.setUint8(at + i, c.charCodeAt(0)),
      );
    word(0, "RIFF");
    view.setUint32(4, 36 + length * 2, true);
    word(8, "WAVE");
    word(12, "fmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, ctx.sampleRate, true);
    view.setUint32(28, ctx.sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    word(36, "data");
    view.setUint32(40, length * 2, true);
    let offset = 44;
    for (const chunk of chunks)
      for (const sample of chunk) {
        view.setInt16(offset, Math.max(-1, Math.min(1, sample)) * 32767, true);
        offset += 2;
      }
    onStop(new Blob([data], { type: "audio/wav" }));
  };
  const timer = window.setTimeout(() => end(), 29500);
  processor.onaudioprocess = (event) => {
    const chunk = event.inputBuffer.getChannelData(0).slice();
    chunks.push(chunk);
    length += chunk.length;
  };
  input.connect(processor);
  processor.connect(ctx.destination);
  return end;
}
