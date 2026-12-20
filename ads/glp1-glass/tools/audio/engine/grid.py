"""One source of truth for time: beats <-> seconds <-> video frames. Shared with the video timeline."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Grid:
    bpm: float
    fps: float = 30.0
    beats_per_bar: int = 4
    swing: float = 0.0          # 0 = straight; 0.08 = 16th notes on the off-16th pushed late by 8% of a beat

    @property
    def beat(self): return 60.0 / self.bpm
    @property
    def bar(self): return self.beat * self.beats_per_bar
    def t(self, bar=0.0, beat=0.0, sixteenth=0.0):
        """Seconds for a position given as bars + beats + sixteenths (all from 0). Swing applies to odd 16ths."""
        b = bar * self.beats_per_bar + beat + sixteenth / 4.0
        return self.swung(b) * self.beat
    def swung(self, b):
        if not self.swing: return b
        q = b * 4.0; i = int(round(q))
        if abs(q - i) < 1e-6 and i % 2 == 1: return b + self.swing
        return b
    def sec(self, beats): return self.swung(beats) * self.beat
    def frames(self, beats): return self.sec(beats) * self.fps
    def beats_at(self, seconds): return seconds / self.beat
    def frames_per_beat(self): return self.fps * self.beat
