import numpy as np
import wave

def create_ambient_track(filename="scratch/soundtrack.wav", duration=147.0, sr=44100):
    total_samples = int(duration * sr)
    t = np.linspace(0, duration, total_samples, endpoint=False)
    
    # 4 chord progression cycle every 8 seconds
    # C major (C, E, G) -> A minor (A, C, E) -> F major (F, A, C) -> G major (G, B, D)
    chords = [
        [130.81, 164.81, 196.00, 261.63], # C3, E3, G3, C4
        [110.00, 130.81, 164.81, 220.00], # A2, C3, E3, A3
        [87.31, 110.00, 130.81, 174.61],  # F2, A2, C3, F3
        [98.00, 123.47, 146.83, 196.00]   # G2, B2, D3, G3
    ]
    
    chord_len = 8.0 # seconds per chord
    signal = np.zeros(total_samples, dtype=np.float32)
    
    # Bass & Pads
    for i in range(int(duration / chord_len) + 2):
        chord_idx = i % len(chords)
        chord_freqs = chords[chord_idx]
        start_t = i * chord_len
        end_t = min(start_t + chord_len, duration)
        if start_t >= duration:
            break
            
        idx_start = int(start_t * sr)
        idx_end = int(end_t * sr)
        seg_t = t[idx_start:idx_end]
        
        # Envelope with smooth attack and decay
        seg_len = idx_end - idx_start
        fade_len = int(0.8 * sr)
        env = np.ones(seg_len, dtype=np.float32)
        if seg_len > 2 * fade_len:
            env[:fade_len] = np.linspace(0, 1, fade_len)
            env[-fade_len:] = np.linspace(1, 0, fade_len)
            
        seg_sig = np.zeros(seg_len, dtype=np.float32)
        for freq in chord_freqs:
            # Fundamental + soft harmonics
            seg_sig += 0.08 * np.sin(2 * np.pi * freq * seg_t)
            seg_sig += 0.03 * np.sin(2 * np.pi * (freq * 2) * seg_t)
            seg_sig += 0.01 * np.sin(2 * np.pi * (freq * 3) * seg_t)
            
        signal[idx_start:idx_end] += seg_sig * env

    # Add gentle high shimmer bell arpeggios
    bell_freqs = [523.25, 659.25, 783.99, 1046.50]
    arp_rate = 0.5 # note every 0.5s
    num_notes = int(duration / arp_rate)
    for n in range(num_notes):
        nt_start = n * arp_rate
        nt_idx = int(nt_start * sr)
        decay_samples = int(0.4 * sr)
        if nt_idx + decay_samples > total_samples:
            decay_samples = total_samples - nt_idx
        if decay_samples <= 0:
            break
        f = bell_freqs[n % len(bell_freqs)]
        dt = np.linspace(0, decay_samples / sr, decay_samples, endpoint=False)
        decay_env = np.exp(-dt * 6.0)
        bell = 0.025 * np.sin(2 * np.pi * f * dt) * decay_env
        signal[nt_idx:nt_idx + decay_samples] += bell

    # Overall master fade in (first 3s) and fade out (last 4s)
    master_fade_in = int(3.0 * sr)
    master_fade_out = int(4.0 * sr)
    signal[:master_fade_in] *= np.linspace(0, 1, master_fade_in)
    signal[-master_fade_out:] *= np.linspace(1, 0, master_fade_out)
    
    # Peak normalize
    max_val = np.max(np.abs(signal))
    if max_val > 0:
        signal = (signal / max_val) * 0.75
        
    int_signal = (signal * 32767).astype(np.int16)
    
    # Stereo widening: delay right channel by 15ms
    delay_samples = int(0.015 * sr)
    left_chan = int_signal
    right_chan = np.roll(int_signal, delay_samples)
    
    stereo_data = np.column_stack((left_chan, right_chan)).flatten()
    
    with wave.open(filename, "w") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo_data.tobytes())
        
    print(f"Generated soundtrack: {filename} ({duration}s)")

if __name__ == "__main__":
    create_ambient_track()
