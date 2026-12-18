"""Small reusable Pygame drawing primitives."""
from dataclasses import dataclass
import pygame
from . import theme as t


def label(screen, font, text, pos, color=t.TEXT, align="left"):
    image = font.render(str(text), True, color)
    rect = image.get_rect()
    if align == "center":
        rect.midtop = pos
    elif align == "right":
        rect.topright = pos
    else:
        rect.topleft = pos
    screen.blit(image, rect)


def panel(screen, rect, fill=t.SURFACE, outline=t.BORDER, radius=14):
    rect = pygame.Rect(rect)
    pygame.draw.rect(screen, fill, rect, border_radius=radius)
    if outline is not None:
        pygame.draw.rect(screen, outline, rect, width=1, border_radius=radius)


@dataclass(frozen=True)
class Button:
    key: str
    text: str
    rect: pygame.Rect
    selected: bool = False
    enabled: bool = True
    primary: bool = False

    def draw(self, screen, fonts, mouse):
        hover = self.enabled and self.rect.collidepoint(mouse)
        if not self.enabled:
            fill, border, ink = t.BG, t.BORDER, t.MUTED
        elif self.primary:
            fill = (117, 229, 242) if hover else t.ACCENT
            border, ink = fill, t.BG
        elif self.selected:
            fill, border, ink = t.SURFACE_HOVER, t.ACCENT, t.TEXT
        else:
            fill = t.SURFACE_HOVER if hover else t.SURFACE
            border, ink = t.BORDER, t.TEXT
        panel(screen, self.rect, fill, border, radius=9)
        font = fonts["body"]
        if font.size(self.text)[0] > self.rect.width - 16:
            font = fonts["small"]
        img = font.render(self.text, True, ink)
        screen.blit(img, img.get_rect(center=self.rect.center))


def button(key, text, rect, **kwargs):
    return Button(key, text, pygame.Rect(rect), **kwargs)


def hit(buttons, pos):
    for item in buttons:
        if item.enabled and item.rect.collidepoint(pos):
            return item.key
    return None
