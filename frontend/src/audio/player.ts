export class AudioPlayer {
  private context: AudioContext | null = null;
  private queue: Array<{ turn: number; audio: ArrayBuffer }> = [];
  private currentSource: AudioBufferSourceNode | null = null;
  private generation = 0;
  private playing = false;

  constructor(
    private readonly onSpeakingChange: (speaking: boolean) => void,
    private readonly onError: (error: unknown) => void,
    private readonly onPlaybackStarted: (turn: number, elapsedMs: number) => void = () => {},
    private vadEndAt: number | null = null,
  ) {}

  get isSpeaking(): boolean {
    return this.playing;
  }

  enqueue(audioData: ArrayBuffer, turn: number = 0): void {
    this.queue.push({ turn, audio: audioData });
    void this.playNext();
  }

  setVadEnd(vadEndAt: number | null): void {
    this.vadEndAt = vadEndAt;
  }

  stop(): void {
    this.generation += 1;
    this.queue = [];
    const source = this.currentSource;
    this.currentSource = null;
    this.playing = false;
    if (source) {
      try {
        source.stop();
      } catch {}
    }
    this.onSpeakingChange(false);
  }

  async dispose(): Promise<void> {
    this.stop();
    const context = this.context;
    this.context = null;
    if (context && context.state !== 'closed') await context.close();
  }

  private async playNext(): Promise<void> {
    if (this.playing || this.queue.length === 0) return;
    this.playing = true;
    this.onSpeakingChange(true);
    const generation = this.generation;
    const playbackStart = performance.now();
    let reportedPlaybackStart = false;

    try {
      const context = this.getContext();
      if (context.state === 'suspended') await context.resume();

      while (this.queue.length > 0 && generation === this.generation) {
        const queued = this.queue.shift();
        if (!queued) continue;
        const encoded = queued.audio;
        const turn = queued.turn;

        let audio: AudioBuffer;
        try {
          audio = await context.decodeAudioData(encoded.slice(0));
        } catch (error) {
          this.onError(error);
          continue;
        }
        if (generation !== this.generation) break;

        const source = context.createBufferSource();
        source.buffer = audio;
        source.connect(context.destination);
        this.currentSource = source;
        await new Promise<void>((resolve) => {
          source.onended = () => resolve();
          source.start();
          if (!reportedPlaybackStart) {
            reportedPlaybackStart = true;
            const perceivedMs = this.vadEndAt === null
              ? Math.max(0, Math.round(performance.now() - playbackStart))
              : Math.max(0, Math.round(performance.now() - this.vadEndAt));
            this.onPlaybackStarted(turn, perceivedMs);
          }
        });
        if (generation === this.generation) this.currentSource = null;
      }
    } catch (error) {
      this.onError(error);
    } finally {
      if (generation === this.generation) {
        this.currentSource = null;
        this.playing = false;
        this.onSpeakingChange(false);
      }
    }
  }

  private getContext(): AudioContext {
    if (!this.context || this.context.state === 'closed') {
      this.context = new AudioContext();
    }
    return this.context;
  }
}
