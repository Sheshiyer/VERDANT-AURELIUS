"""
Verdant Aurelius Design System
Comprehensive visual design system with 12-color palette, typography, and responsive layouts.
"""

from typing import Dict, Tuple, Optional, List
from dataclasses import dataclass
from enum import Enum
import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW, CENTER, LEFT, RIGHT, TOP, BOTTOM


class ColorPalette:
    """12-Color Design System Palette"""
    
    # Primary Colors (Dark Theme Base)
    PRIMARY_DARK = "#0b0f14"      # Primary Dark (backgrounds)
    SECONDARY_DARK = "#1a1f26"    # Secondary Dark (cards, containers)
    TERTIARY_DARK = "#2d3748"     # Tertiary Dark (borders, dividers)
    
    # Brand Colors (Verdant Green Family)
    VERDANT_GREEN = "#6bbf59"     # Primary brand color
    VERDANT_GREEN_DARK = "#5aa647"  # Hover states
    VERDANT_GREEN_LIGHT = "#7dd464"  # Accents
    
    # Semantic Colors
    ERROR_RED = "#e53e3e"         # Error states
    SUCCESS_GREEN = "#38a169"     # Success states
    WARNING_YELLOW = "#d69e2e"    # Warning states
    INFO_BLUE = "#3182ce"         # Information states
    
    # Neutral Colors
    PURE_WHITE = "#ffffff"        # Text, icons
    LIGHT_GRAY = "#f7fafc"        # Subtle backgrounds
    MEDIUM_GRAY = "#718096"       # Secondary text


class Typography:
    """Typography System with 3 heading levels and 2 body styles"""
    
    # Font Families
    PRIMARY_FONT = "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    MONOSPACE_FONT = "JetBrains Mono, Fira Code, Monaco, monospace"
    
    # Heading Styles
    @staticmethod
    def h1_style() -> Pack:
        """H1: 32px, Bold, Letter-spacing: -0.5px (Page titles)"""
        return Pack(
            font_size=32,
            font_weight="bold",
            color=ColorPalette.PURE_WHITE,
            padding_bottom=16
        )
    
    @staticmethod
    def h2_style() -> Pack:
        """H2: 24px, Semi-bold, Letter-spacing: -0.25px (Section headers)"""
        return Pack(
            font_size=24,
            font_weight="600",
            color=ColorPalette.PURE_WHITE,
            padding_bottom=12
        )
    
    @staticmethod
    def h3_style() -> Pack:
        """H3: 18px, Medium, Letter-spacing: 0px (Subsection headers)"""
        return Pack(
            font_size=18,
            font_weight="500",
            color=ColorPalette.PURE_WHITE,
            padding_bottom=8
        )
    
    # Body Text Styles
    @staticmethod
    def body_large_style() -> Pack:
        """Body Large: 16px, Regular, Line-height: 1.6 (Primary content)"""
        return Pack(
            font_size=16,
            font_weight="400",
            color=ColorPalette.PURE_WHITE,
            padding_bottom=8
        )
    
    @staticmethod
    def body_small_style() -> Pack:
        """Body Small: 14px, Regular, Line-height: 1.5 (Secondary content)"""
        return Pack(
            font_size=14,
            font_weight="400",
            color=ColorPalette.MEDIUM_GRAY,
            padding_bottom=4
        )


class Spacing:
    """Spacing Scale: 4px, 8px, 12px, 16px, 24px, 32px, 48px, 64px, 96px"""
    
    XS = 4    # Extra small spacing
    SM = 8    # Small spacing
    MD = 12   # Medium-small spacing
    BASE = 16 # Base spacing unit
    LG = 24   # Large spacing
    XL = 32   # Extra large spacing
    XXL = 48  # 2X large spacing
    XXXL = 64 # 3X large spacing
    HUGE = 96 # Huge spacing


class Breakpoints:
    """Responsive breakpoints for different screen sizes"""
    
    MOBILE_MAX = 767    # 0-767px
    TABLET_MIN = 768    # 768px+
    TABLET_MAX = 1023   # 768-1023px
    DESKTOP_MIN = 1024  # 1024px+
    
    # Grid Configuration
    MOBILE_COLUMNS = 4
    TABLET_COLUMNS = 8
    DESKTOP_COLUMNS = 12
    
    # Container Max Widths
    MOBILE_CONTAINER = "100%"
    TABLET_CONTAINER = "768px"
    DESKTOP_CONTAINER = "1200px"
    
    # Gutters
    MOBILE_GUTTER = 16
    TABLET_GUTTER = 20
    DESKTOP_GUTTER = 24


@dataclass
class ComponentVariant:
    """Component variant configuration"""
    background_color: str
    text_color: str
    border_color: Optional[str] = None
    hover_background: Optional[str] = None
    hover_text: Optional[str] = None


class ComponentVariants:
    """Predefined component variants for consistent styling"""
    
    # Button Variants
    BUTTON_PRIMARY = ComponentVariant(
        background_color=ColorPalette.VERDANT_GREEN,
        text_color=ColorPalette.PURE_WHITE,
        hover_background=ColorPalette.VERDANT_GREEN_DARK
    )
    
    BUTTON_SECONDARY = ComponentVariant(
        background_color=ColorPalette.SECONDARY_DARK,
        text_color=ColorPalette.PURE_WHITE,
        border_color=ColorPalette.TERTIARY_DARK,
        hover_background=ColorPalette.TERTIARY_DARK
    )
    
    BUTTON_SUCCESS = ComponentVariant(
        background_color=ColorPalette.SUCCESS_GREEN,
        text_color=ColorPalette.PURE_WHITE,
        hover_background="#2f855a"
    )
    
    BUTTON_ERROR = ComponentVariant(
        background_color=ColorPalette.ERROR_RED,
        text_color=ColorPalette.PURE_WHITE,
        hover_background="#c53030"
    )
    
    BUTTON_WARNING = ComponentVariant(
        background_color=ColorPalette.WARNING_YELLOW,
        text_color=ColorPalette.PRIMARY_DARK,
        hover_background="#b7791f"
    )
    
    # Card Variants
    CARD_DEFAULT = ComponentVariant(
        background_color=ColorPalette.SECONDARY_DARK,
        text_color=ColorPalette.PURE_WHITE,
        border_color=ColorPalette.TERTIARY_DARK
    )
    
    CARD_ELEVATED = ComponentVariant(
        background_color=ColorPalette.TERTIARY_DARK,
        text_color=ColorPalette.PURE_WHITE,
        border_color=ColorPalette.VERDANT_GREEN
    )
    
    # Input Variants
    INPUT_DEFAULT = ComponentVariant(
        background_color=ColorPalette.SECONDARY_DARK,
        text_color=ColorPalette.PURE_WHITE,
        border_color=ColorPalette.TERTIARY_DARK
    )
    
    INPUT_FOCUS = ComponentVariant(
        background_color=ColorPalette.SECONDARY_DARK,
        text_color=ColorPalette.PURE_WHITE,
        border_color=ColorPalette.VERDANT_GREEN
    )
    
    INPUT_ERROR = ComponentVariant(
        background_color=ColorPalette.SECONDARY_DARK,
        text_color=ColorPalette.PURE_WHITE,
        border_color=ColorPalette.ERROR_RED
    )


class LayoutSystem:
    """12-Column Grid System with Responsive Layouts"""
    
    @staticmethod
    def container_style(max_width: str = "1200px") -> Pack:
        """Main container with responsive max-width"""
        return Pack(
            direction=COLUMN,
            padding=Spacing.BASE,
            flex=1
        )
    
    @staticmethod
    def row_style() -> Pack:
        """Grid row container"""
        return Pack(
            direction=ROW,
            padding=(0, Spacing.BASE)
        )
    
    @staticmethod
    def column_style(width_ratio: float = 1.0) -> Pack:
        """Grid column with flexible width"""
        return Pack(
            direction=COLUMN,
            flex=width_ratio,
            padding=Spacing.SM
        )
    
    @staticmethod
    def card_style() -> Pack:
        """Standard card layout"""
        return Pack(
            direction=COLUMN,
            background_color=ColorPalette.SECONDARY_DARK,
            padding=Spacing.LG
        )
    
    @staticmethod
    def form_group_style() -> Pack:
        """Form group container"""
        return Pack(
            direction=COLUMN,
            padding_bottom=Spacing.BASE
        )


class StatusIndicators:
    """Status indicator styles for different states"""
    
    @staticmethod
    def success_badge() -> Pack:
        """Green success badge"""
        return Pack(
            background_color=ColorPalette.SUCCESS_GREEN,
            color=ColorPalette.PURE_WHITE,
            padding=(Spacing.XS, Spacing.SM),
            font_size=12,
            font_weight="600"
        )
    
    @staticmethod
    def warning_badge() -> Pack:
        """Yellow warning badge"""
        return Pack(
            background_color=ColorPalette.WARNING_YELLOW,
            color=ColorPalette.PRIMARY_DARK,
            padding=(Spacing.XS, Spacing.SM),
            font_size=12,
            font_weight="600"
        )
    
    @staticmethod
    def error_badge() -> Pack:
        """Red error badge"""
        return Pack(
            background_color=ColorPalette.ERROR_RED,
            color=ColorPalette.PURE_WHITE,
            padding=(Spacing.XS, Spacing.SM),
            font_size=12,
            font_weight="600"
        )
    
    @staticmethod
    def info_badge() -> Pack:
        """Blue info badge"""
        return Pack(
            background_color=ColorPalette.INFO_BLUE,
            color=ColorPalette.PURE_WHITE,
            padding=(Spacing.XS, Spacing.SM),
            font_size=12,
            font_weight="600"
        )


class AnimationConfig:
    """Animation timing and easing configurations"""
    
    # Duration (in milliseconds)
    FAST = 150      # Quick interactions
    NORMAL = 300    # Standard transitions
    SLOW = 500      # Complex animations
    
    # Easing functions (CSS-style)
    EASE_IN = "ease-in"
    EASE_OUT = "ease-out"
    EASE_IN_OUT = "ease-in-out"
    EASE_BOUNCE = "cubic-bezier(0.68, -0.55, 0.265, 1.55)"


class AccessibilityConfig:
    """WCAG AA accessibility configuration"""
    
    # Contrast Ratios
    TEXT_CONTRAST_RATIO = 4.5      # Minimum for normal text
    UI_CONTRAST_RATIO = 3.0        # Minimum for UI elements
    
    # Touch Targets
    MIN_TOUCH_TARGET = 44          # Minimum touch target size (px)
    
    # Focus Indicators
    FOCUS_OUTLINE_WIDTH = 2        # Focus outline width
    FOCUS_OUTLINE_COLOR = ColorPalette.VERDANT_GREEN
    
    # Screen Reader
    ARIA_LABEL_REQUIRED = True     # Require ARIA labels
    ALT_TEXT_REQUIRED = True       # Require alt text for images


class ThemeManager:
    """Centralized theme management"""
    
    def __init__(self):
        self.current_theme = "dark"
        self.themes = {
            "dark": self._create_dark_theme(),
            "light": self._create_light_theme()
        }
    
    def _create_dark_theme(self) -> Dict:
        """Create dark theme configuration"""
        return {
            "background": ColorPalette.PRIMARY_DARK,
            "surface": ColorPalette.SECONDARY_DARK,
            "primary": ColorPalette.VERDANT_GREEN,
            "text": ColorPalette.PURE_WHITE,
            "text_secondary": ColorPalette.MEDIUM_GRAY,
            "border": ColorPalette.TERTIARY_DARK,
            "error": ColorPalette.ERROR_RED,
            "success": ColorPalette.SUCCESS_GREEN,
            "warning": ColorPalette.WARNING_YELLOW,
            "info": ColorPalette.INFO_BLUE
        }
    
    def _create_light_theme(self) -> Dict:
        """Create light theme configuration"""
        return {
            "background": ColorPalette.LIGHT_GRAY,
            "surface": ColorPalette.PURE_WHITE,
            "primary": ColorPalette.VERDANT_GREEN,
            "text": ColorPalette.PRIMARY_DARK,
            "text_secondary": ColorPalette.MEDIUM_GRAY,
            "border": ColorPalette.MEDIUM_GRAY,
            "error": ColorPalette.ERROR_RED,
            "success": ColorPalette.SUCCESS_GREEN,
            "warning": ColorPalette.WARNING_YELLOW,
            "info": ColorPalette.INFO_BLUE
        }
    
    def get_current_theme(self) -> Dict:
        """Get current theme configuration"""
        return self.themes[self.current_theme]
    
    def switch_theme(self, theme_name: str) -> bool:
        """Switch to a different theme"""
        if theme_name in self.themes:
            self.current_theme = theme_name
            return True
        return False


class DesignSystem:
    """Main design system class that combines all components"""
    
    def __init__(self):
        self.colors = ColorPalette()
        self.typography = Typography()
        self.spacing = Spacing()
        self.breakpoints = Breakpoints()
        self.variants = ComponentVariants()
        self.layout = LayoutSystem()
        self.status = StatusIndicators()
        self.animation = AnimationConfig()
        self.accessibility = AccessibilityConfig()
        self.theme_manager = ThemeManager()
    
    def create_button_style(self, variant: ComponentVariant, size: str = "medium") -> Pack:
        """Create button style with variant and size"""
        base_padding = {
            "small": (Spacing.XS, Spacing.SM),
            "medium": (Spacing.SM, Spacing.BASE),
            "large": (Spacing.MD, Spacing.LG)
        }
        
        font_size = {
            "small": 12,
            "medium": 14,
            "large": 16
        }
        
        return Pack(
            background_color=variant.background_color,
            color=variant.text_color,
            padding=base_padding[size],
            font_size=font_size[size],
            font_weight="600"
        )
    
    def create_input_style(self, variant: ComponentVariant) -> Pack:
        """Create input field style with variant"""
        return Pack(
            background_color=variant.background_color,
            color=variant.text_color,
            padding=(Spacing.SM, Spacing.BASE),
            font_size=14
        )
    
    def create_card_style(self, variant: ComponentVariant, elevated: bool = False) -> Pack:
        """Create card style with variant and elevation"""
        return Pack(
            direction=COLUMN,
            background_color=variant.background_color,
            color=variant.text_color,
            padding=Spacing.LG
        )
    
    def get_responsive_columns(self, screen_width: int) -> int:
        """Get number of columns based on screen width"""
        if screen_width <= self.breakpoints.MOBILE_MAX:
            return self.breakpoints.MOBILE_COLUMNS
        elif screen_width <= self.breakpoints.TABLET_MAX:
            return self.breakpoints.TABLET_COLUMNS
        else:
            return self.breakpoints.DESKTOP_COLUMNS
    
    def get_responsive_gutter(self, screen_width: int) -> int:
        """Get gutter size based on screen width"""
        if screen_width <= self.breakpoints.MOBILE_MAX:
            return self.breakpoints.MOBILE_GUTTER
        elif screen_width <= self.breakpoints.TABLET_MAX:
            return self.breakpoints.TABLET_GUTTER
        else:
            return self.breakpoints.DESKTOP_GUTTER


# Global design system instance
design_system = DesignSystem()