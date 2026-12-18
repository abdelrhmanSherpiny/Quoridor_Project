"""Aspect-ratio preserving logical canvas and inverse mouse transform."""
from dataclasses import dataclass

LOGICAL_SIZE = (1160, 760)


@dataclass(frozen=True)
class Viewport:
    x: int
    y: int
    width: int
    height: int

    @classmethod
    def fit(cls, size):
        w, h = map(int, size)
        lw, lh = LOGICAL_SIZE
        scale = min(max(1,w)/lw, max(1,h)/lh)
        width, height = max(1, int(lw*scale)), max(1, int(lh*scale))
        return cls((w-width)//2, (h-height)//2, width, height)

    def to_logical(self, pos):
        x, y = pos
        if not (self.x <= x < self.x+self.width and self.y <= y < self.y+self.height):
            return (-1, -1)
        lw, lh = LOGICAL_SIZE
        return ((x-self.x)*lw/self.width, (y-self.y)*lh/self.height)
