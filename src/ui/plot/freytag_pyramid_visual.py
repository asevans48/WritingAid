"""Visual Freytag Pyramid with intensity-based event positioning and act divisions."""

from typing import List, Dict, Tuple
import math
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QPointF, pyqtSignal
from PyQt6.QtGui import QPainter, QPen, QColor, QFont, QBrush, QMouseEvent

from src.models.project import PlotEvent
from src.ui.styles import SYSTEM_FONT
from src.ui.ui_kit import PALETTE  # one look (D.8)
from src.ui import theme as ui_theme  # the theme's colours (N.4)
from src.ui.styles import T  # the theme's tokens (N.9)


class FreytagPyramidVisual(QWidget):
    """Visual representation of Freytag's Pyramid with plot events and act divisions."""

    event_clicked = pyqtSignal(str)  # event ID

    def __init__(self):
        """Initialize pyramid visual."""
        super().__init__()
        self.events: List[PlotEvent] = []
        self.linked_events: List[PlotEvent] = []   # J.7: drawn in the quiet tone
        self.num_acts = 3
        self.act_names = ["Act I", "Act II", "Act III"]
        self.setMinimumHeight(350)
        self.setMinimumWidth(600)
        self.setStyleSheet(f"background-color: {T['field']}; border: 1px solid {PALETTE['border']}; border-radius: 8px;")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        # Track event positions for click detection
        self._event_positions: Dict[str, Tuple[float, float, float]] = {}  # id -> (x, y, radius)

    def set_events(self, events: List[PlotEvent]):
        """Set events to display on pyramid.

        Args:
            events: List of PlotEvent objects
        """
        self.events = events
        self._event_positions.clear()
        self.update()

    def mousePressEvent(self, event: QMouseEvent):
        """Handle mouse click to detect event selection."""
        click_x = event.position().x()
        click_y = event.position().y()

        # Check if click is on any event marker
        for event_id, (x, y, radius) in self._event_positions.items():
            distance = math.sqrt((click_x - x) ** 2 + (click_y - y) ** 2)
            if distance <= radius + 5:  # Add small tolerance
                self.event_clicked.emit(event_id)
                return

        super().mousePressEvent(event)

    def set_acts(self, num_acts: int, act_names: List[str]):
        """Set act configuration.

        Args:
            num_acts: Number of acts
            act_names: List of act names
        """
        self.num_acts = num_acts
        self.act_names = act_names if act_names else [f"Act {i+1}" for i in range(num_acts)]
        self.update()

    def paintEvent(self, event):
        """Draw the Freytag pyramid with events."""
        super().paintEvent(event)

        # Clear event positions before redrawing
        self._event_positions.clear()

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Define pyramid points
        width = self.width() - 40  # Margins
        height = self.height() - 80
        margin_left = 20
        margin_top = 40

        # Calculate act width for positioning
        act_width = width / self.num_acts

        # Draw act divisions first (background)
        self._draw_act_divisions(painter, margin_left, margin_top, width, height)

        # Pyramid stages scaled to fit within acts
        # The pyramid spans the full width, with key points at:
        # - Exposition at start (0%)
        # - Rising action midpoint (~25%)
        # - Climax at center (~50%)
        # - Falling action midpoint (~75%)
        # - Resolution at end (100%)
        exposition_x = margin_left
        exposition_y = margin_top + height

        rising_mid_x = margin_left + width * 0.25
        rising_mid_y = margin_top + height * 0.6

        climax_x = margin_left + width * 0.5
        climax_y = margin_top  # Peak

        falling_mid_x = margin_left + width * 0.75
        falling_mid_y = margin_top + height * 0.6

        resolution_x = margin_left + width
        resolution_y = margin_top + height

        # Draw pyramid structure
        pen = QPen(QColor(PALETTE['ink_faint']), 3)
        from src.ui import story_look                     # N.9: the line in the acts' colours
        if story_look.on():
            from PyQt6.QtGui import QLinearGradient
            grad = QLinearGradient(margin_left, 0, margin_left + width, 0)
            n = max(1, self.num_acts)
            for i in range(n):
                grad.setColorAt(min(1.0, (i + 0.5) / n), QColor(story_look.act_colour(i)))
            pen = QPen(QBrush(grad), 3)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)

        # Draw lines
        painter.drawLine(int(exposition_x), int(exposition_y),
                        int(rising_mid_x), int(rising_mid_y))
        painter.drawLine(int(rising_mid_x), int(rising_mid_y),
                        int(climax_x), int(climax_y))
        painter.drawLine(int(climax_x), int(climax_y),
                        int(falling_mid_x), int(falling_mid_y))
        painter.drawLine(int(falling_mid_x), int(falling_mid_y),
                        int(resolution_x), int(resolution_y))

        # Draw stage labels
        font = QFont(SYSTEM_FONT, 10, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QColor(PALETTE['ink']))

        if story_look.on():                               # N.9: points, and labels on plates
            self._nocturne_points(painter, [
                (exposition_x, exposition_y, "Exposition", 0, 14),
                (rising_mid_x, rising_mid_y, "Rising Action", -40, 22),
                (climax_x, climax_y, "Climax", -24, -14),
                (falling_mid_x, falling_mid_y, "Falling Action", -40, 22),
                (resolution_x, resolution_y, "Resolution", -76, 14)],
                margin_left, width)
        else:
            painter.drawText(int(exposition_x), int(exposition_y + 20), "Exposition")
            painter.drawText(int(rising_mid_x - 30), int(rising_mid_y + 25), "Rising Action")
            painter.drawText(int(climax_x - 20), int(climax_y - 10), "Climax")
            painter.drawText(int(falling_mid_x - 30), int(falling_mid_y + 25), "Falling Action")
            painter.drawText(int(resolution_x - 50), int(resolution_y + 20), "Resolution")

        # Group events by act
        events_by_act = {}
        for evt in list(self.events) + list(self.linked_events or []):
            act_num = evt.act if evt.act and evt.act > 0 else 1  # Default to act 1
            if act_num not in events_by_act:
                events_by_act[act_num] = []
            events_by_act[act_num].append(evt)

        # Sort events within each act by sort_order
        for act in events_by_act:
            events_by_act[act].sort(key=lambda e: e.sort_order)

        # Draw events positioned within their act regions
        for act_num, act_events in events_by_act.items():
            if not act_events:
                continue

            # Calculate act region boundaries
            act_index = min(act_num - 1, self.num_acts - 1)  # 0-based, clamped
            act_start_x = margin_left + act_index * act_width
            act_end_x = act_start_x + act_width

            # Position events within the act region
            for idx, evt in enumerate(act_events):
                # Horizontal position within act (spread events across act width)
                if len(act_events) == 1:
                    t = 0.5  # Center single event
                else:
                    # Add padding from edges
                    padding = 0.15
                    t = padding + (1 - 2 * padding) * (idx / (len(act_events) - 1))

                pos_x = act_start_x + t * act_width

                # Calculate Y position based on pyramid line at this X position
                pyramid_y = self._get_pyramid_y_at_x(
                    pos_x, margin_left, margin_top, width, height
                )

                # Adjust Y position based on intensity (0-100)
                # Higher intensity = closer to the pyramid line
                # Lower intensity = further from the pyramid line (below)
                intensity_offset = (100 - evt.intensity) * 0.4  # Scale: 0-40 pixels
                pos_y = pyramid_y + intensity_offset

                # Draw event marker
                self._draw_event(painter, pos_x, pos_y, evt)

    def _get_pyramid_y_at_x(self, x: float, margin_left: float, margin_top: float,
                            width: float, height: float) -> float:
        """Get the Y coordinate of the pyramid line at a given X position.

        Args:
            x: X coordinate
            margin_left: Left margin
            margin_top: Top margin
            width: Drawing width
            height: Drawing height

        Returns:
            Y coordinate on the pyramid line
        """
        # Pyramid key points
        points = [
            (margin_left, margin_top + height),                    # Exposition (0%)
            (margin_left + width * 0.25, margin_top + height * 0.6),  # Rising mid (25%)
            (margin_left + width * 0.5, margin_top),              # Climax (50%)
            (margin_left + width * 0.75, margin_top + height * 0.6),  # Falling mid (75%)
            (margin_left + width, margin_top + height),           # Resolution (100%)
        ]

        # Find which segment the x falls in
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]

            if x1 <= x <= x2:
                # Linear interpolation
                if x2 == x1:
                    return y1
                t = (x - x1) / (x2 - x1)
                return y1 + t * (y2 - y1)

        # Default to bottom if outside range
        return margin_top + height

    def _draw_event(self, painter: QPainter, x: float, y: float, event: PlotEvent):
        """Draw a single event marker.

        Args:
            painter: QPainter object
            x: X coordinate
            y: Y coordinate
            event: PlotEvent object
        """
        # Event color based on stage
        colors = {
            "exposition": PALETTE['info'],      # Blue
            "rising_action": PALETTE['success'],   # Green
            "climax": PALETTE['error'],          # Red
            "falling_action": PALETTE['warning'],  # Amber
            "resolution": PALETTE['violet']       # Purple
        }
        color = colors.get(event.stage, PALETTE['ink_faint'])
        if getattr(event, "_linked_from", None) is not None:   # J.7: another subproject's
            color = T["text-faint"]

        # Draw circle
        from src.ui import story_look
        painter.setBrush(QBrush(QColor(color)))
        painter.setPen(QPen(QColor(T["canvas"] if story_look.on() else "white"), 2))

        # Size based on intensity
        size = 8 + (event.intensity / 100) * 8  # 8-16px radius
        painter.drawEllipse(QPointF(x, y), size, size)

        # Save position for click detection
        self._event_positions[event.id] = (x, y, size)

        # Draw event title next to marker
        font = QFont(SYSTEM_FONT, 8)
        if story_look.on():                               # N.9: the figures face
            from src.ui import fonts
            font = QFont(fonts.family("metric"))
            font.setPixelSize(fonts.px("metric") + 1)
        painter.setFont(font)
        painter.setPen(QColor(T["text"] if story_look.on() else PALETTE['text_dark']))

        # Truncate long titles
        title = event.title[:20] if len(event.title) > 20 else event.title
        painter.drawText(int(x + size + 5), int(y + 4), title)

    def _draw_act_divisions(self, painter: QPainter, margin_left: float, margin_top: float,
                            width: float, height: float):
        """Draw vertical act division lines and labels.

        Args:
            painter: QPainter object
            margin_left: Left margin
            margin_top: Top margin
            width: Drawing width
            height: Drawing height
        """
        if self.num_acts <= 1:
            return

        # Act colors for background shading
        act_colors = [
            ui_theme.qcolor("arc-wash-blue"),     # Blue
            ui_theme.qcolor("arc-wash-green"),    # Green
            ui_theme.qcolor("arc-wash-red"),      # Red
            ui_theme.qcolor("arc-wash-amber"),    # Amber
            ui_theme.qcolor("arc-wash-purple"),   # Purple
        ]

        # Draw act background regions
        from src.ui import story_look
        from src.ui import theme as _t
        act_width = width / self.num_acts
        for i in range(self.num_acts):
            act_x = margin_left + i * act_width
            color = act_colors[i % len(act_colors)]
            if story_look.on():                           # N.9: each act's own colour, at 10%
                color = QColor(_t.tint(story_look.act_colour(i), 0.10, "field"))
            painter.fillRect(
                int(act_x), int(margin_top - 20),
                int(act_width), int(height + 40),
                color
            )

        # Draw vertical division lines between acts
        pen = QPen(QColor(PALETTE['ink_disabled']), 2, Qt.PenStyle.DashLine)
        painter.setPen(pen)
        if story_look.on():                               # N.9: the washes divide the acts
            self._nocturne_act_names(painter, margin_left, margin_top, act_width)
            return

        for i in range(1, self.num_acts):
            x = margin_left + i * act_width
            painter.drawLine(int(x), int(margin_top - 20), int(x), int(margin_top + height + 20))

        # Draw act labels at top
        font = QFont(SYSTEM_FONT, 11, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QColor(PALETTE['ink']))

        for i in range(self.num_acts):
            act_x = margin_left + i * act_width
            act_name = self.act_names[i] if i < len(self.act_names) else f"Act {i+1}"

            # Center the label in the act region
            text_x = act_x + (act_width / 2) - (len(act_name) * 4)
            painter.drawText(int(text_x), int(margin_top - 25), act_name)

    # ── Nocturne (N.9) ───────────────────────────────────────────────

    def _nocturne_act_names(self, painter: QPainter, margin_left: float, margin_top: float,
                            act_width: float) -> None:
        """Each act's name in capitals at its top left, as the mock."""
        from src.ui import fonts
        font = QFont(fonts.family("group-title"))
        font.setPixelSize(fonts.px("group-title"))
        font.setWeight(QFont.Weight.Bold)
        font.setCapitalization(QFont.Capitalization.AllUppercase)
        painter.setFont(font)
        painter.setPen(QColor(T["text"]))
        for i in range(self.num_acts):
            act_x = margin_left + i * act_width
            name = self.act_names[i] if i < len(self.act_names) else f"Act {i+1}"
            fm = painter.fontMetrics()
            name = fm.elidedText(name, Qt.TextElideMode.ElideRight, int(act_width - 20))
            painter.drawText(int(act_x + 12), int(margin_top - 2), name)

    def _nocturne_points(self, painter: QPainter, points, margin_left: float,
                         width: float) -> None:
        """A dot at each turning point in its act's colour, and the stage's
        name in the figures face on a small plate."""
        from src.ui import fonts, story_look
        font = QFont(fonts.family("metric"))
        font.setPixelSize(fonts.px("metric"))
        painter.setFont(font)
        fm = painter.fontMetrics()
        n = max(1, self.num_acts)
        for x, y, words, dx, dy in points:
            i = min(n - 1, int((x - margin_left) / max(1.0, width) * n))
            painter.setPen(QPen(QColor(T["canvas"]), 2))
            painter.setBrush(QBrush(QColor(story_look.act_colour(i))))
            painter.drawEllipse(QPointF(x, y), 5, 5)
            w = fm.horizontalAdvance(words) + 14
            h = fm.height() + 6
            left = max(2, min(self.width() - w - 2, int(x + dx)))
            top = int(y + dy - h / 2)
            painter.setPen(QPen(QColor(T["border"]), 1))
            painter.setBrush(QBrush(QColor(T["field"])))
            painter.drawRoundedRect(left, top, w, h, 4, 4)
            painter.setPen(QColor(T["text-soft"]))
            painter.drawText(left, top, w, h, Qt.AlignmentFlag.AlignCenter, words)

