class AudioProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    // For 16kHz sample rate, 20-40ms is 320-640 samples.
    // AudioWorklet processes in 128-sample blocks.
    this.bufferSize = 512; // 32ms at 16kHz
    this.buffer = new Float32Array(this.bufferSize);
    this.bufferIndex = 0;
  }

  process(inputs, outputs, parameters) {
    const input = inputs[0];
    if (input.length > 0) {
      const channelData = input[0];
      for (let i = 0; i < channelData.length; i++) {
        this.buffer[this.bufferIndex++] = channelData[i];
        if (this.bufferIndex >= this.bufferSize) {
          // Send a copy of the buffer to the main thread
          this.port.postMessage(this.buffer.slice(0, this.bufferSize));
          this.bufferIndex = 0;
        }
      }
    }
    return true;
  }
}

registerProcessor('audio-processor', AudioProcessor);
