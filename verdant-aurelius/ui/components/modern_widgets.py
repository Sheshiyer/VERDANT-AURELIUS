"""
Modern Custom Widgets for Toga Application
Enhanced UI components with glass morphism, animations, and modern design
"""

import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW, CENTER, LEFT, RIGHT
from toga.constants import BOLD, ITALIC
import math
import random
import asyncio
from typing import List, Dict, Any, Optional, Callable
from ..styles.glass_morphism import GlassMorphismStyles, ThemeManager, AnimationEffects

class ModernCard(toga.Box):
    """Enhanced card component with glass morphism and hover effects"""
    
    def __init__(self, title: str = "", content: str = "", icon: Optional[str] = None, 
                 variant: str = 'default', on_click: Optional[Callable] = None, *args, **kwargs):
        super().__init__(style=Pack(direction=COLUMN), *args, **kwargs)
        
        self.title = title
        self.content = content
        self.icon = icon
        self.variant = variant
        self.on_click = on_click
        self.is_hovered = False
        
        self._setup_styles()
        self._build_content()
        
        if on_click:
            self._setup_interaction()
    
    def _setup_styles(self):
        """Apply glass morphism styles based on variant"""
        base_style = GlassMorphismStyles.glass_card()
        
        variant_styles = {
            'primary': {
                'border_color': 'rgba(107, 191, 89, 0.3)',
                'box_shadow': '0 8px 32px rgba(107, 191, 89, 0.2)'
            },
            'secondary': {
                'border_color': 'rgba(79, 172, 254, 0.3)',
                'box_shadow': '0 8px 32px rgba(79, 172, 254, 0.2)'
            },
            'danger': {
                'border_color': 'rgba(244, 67, 54, 0.3)',
                'box_shadow': '0 8px 32px rgba(244, 67, 54, 0.2)'
            },
            'success': {
                'border_color': 'rgba(76, 175, 80, 0.3)',
                'box_shadow': '0 8px 32px rgba(76, 175, 80, 0.2)'
            }
        }
        
        if self.variant in variant_styles:
            base_style.update(variant_styles[self.variant])
        
        self.style.update(base_style)
    
    def _build_content(self):
        """Build the card content structure"""
        # Header with icon and title
        if self.icon or self.title:
            header = toga.Box(style=Pack(direction=ROW, padding_bottom=12))
            
            if self.icon:
                icon_widget = ModernIcon(self.icon, size=24, color=self._get_accent_color())
                header.add(icon_widget)
            
            if self.title:
                title_widget = toga.Label(
                    self.title,
                    style=Pack(
                        font_size=18,
                        font_weight=BOLD,
                        color='#e6e9ef',
                        padding_left=8 if self.icon else 0
                    )
                )
                header.add(title_widget)
            
            self.add(header)
        
        # Content area
        if self.content:
            content_widget = toga.Label(
                self.content,
                style=Pack(
                    font_size=14,
                    color='#9aa4b2',
                    text_align=LEFT
                )
            )
            self.add(content_widget)
    
    def _get_accent_color(self) -> str:
        """Get accent color based on variant"""
        colors = {
            'primary': '#6bbf59',
            'secondary': '#4facfe',
            'danger': '#f44336',
            'success': '#4caf50',
            'default': '#9aa4b2'
        }
        return colors.get(self.variant, colors['default'])
    
    def _setup_interaction(self):
        """Setup click interaction if callback provided"""
        # Note: Toga doesn't have built-in hover/click for Box
        # This would need to be implemented with custom event handling
        pass

class ModernButton(toga.Button):
    """Enhanced button with glass morphism and loading states"""
    
    def __init__(self, text: str, on_press: Optional[Callable] = None, 
                 variant: str = 'primary', size: str = 'medium', 
                 icon: Optional[str] = None, loading: bool = False, *args, **kwargs):
        super().__init__(text, on_press=on_press, *args, **kwargs)
        
        self.variant = variant
        self.size = size
        self.icon = icon
        self.loading = loading
        self.original_text = text
        
        self._apply_styles()
    
    def _apply_styles(self):
        """Apply modern button styles"""
        base_style = GlassMorphismStyles.glass_button(self.variant)
        
        # Size variations
        size_styles = {
            'small': {'padding': (8, 16), 'font_size': 12},
            'medium': {'padding': (12, 24), 'font_size': 14},
            'large': {'padding': (16, 32), 'font_size': 16}
        }
        
        if self.size in size_styles:
            base_style.update(size_styles[self.size])
        
        # Apply styles (Note: Toga style application may vary)
        for key, value in base_style.items():
            if hasattr(self.style, key):
                setattr(self.style, key, value)
    
    def set_loading(self, loading: bool):
        """Set loading state"""
        self.loading = loading
        if loading:
            self.text = "⟳ Loading..."
            self.enabled = False
        else:
            self.text = self.original_text
            self.enabled = True

class ModernIcon(toga.Canvas):
    """Custom icon widget with smooth rendering and animations"""
    
    ICONS = {
        'play': '▶',
        'pause': '⏸',
        'stop': '⏹',
        'settings': '⚙',
        'chat': '💬',
        'home': '🏠',
        'search': '🔍',
        'user': '👤',
        'heart': '❤',
        'star': '⭐',
        'check': '✓',
        'cross': '✗',
        'arrow-right': '→',
        'arrow-left': '←',
        'arrow-up': '↑',
        'arrow-down': '↓',
        'plus': '+',
        'minus': '-',
        'menu': '☰',
        'close': '✕'
    }
    
    def __init__(self, icon_type: str, size: int = 24, color: str = '#e6e9ef', 
                 animated: bool = False, *args, **kwargs):
        super().__init__(
            style=Pack(width=size, height=size),
            *args, **kwargs
        )
        
        self.icon_type = icon_type
        self.size = size
        self.color = color
        self.animated = animated
        self.animation_frame = 0
        
        if animated:
            self._start_animation()
    
    def on_draw(self, widget, context, **kwargs):
        """Draw the icon"""
        center_x = self.size // 2
        center_y = self.size // 2
        
        context.fill_style = self.color
        context.font_size = self.size * 0.8
        context.text_align = 'center'
        context.text_baseline = 'middle'
        
        # Get icon character or draw custom shape
        if self.icon_type in self.ICONS:
            icon_char = self.ICONS[self.icon_type]
            context.fill_text(icon_char, center_x, center_y)
        else:
            self._draw_custom_icon(context, center_x, center_y)
        
        if self.animated:
            self.animation_frame += 1
    
    def _draw_custom_icon(self, context, center_x: int, center_y: int):
        """Draw custom icon shapes"""
        context.stroke_style = self.color
        context.line_width = 2
        
        if self.icon_type == 'loading':
            # Spinning loading indicator
            for i in range(8):
                angle = (i * math.pi / 4) + (self.animation_frame * 0.1)
                opacity = 1 - (i * 0.1)
                
                x1 = center_x + math.cos(angle) * (self.size * 0.2)
                y1 = center_y + math.sin(angle) * (self.size * 0.2)
                x2 = center_x + math.cos(angle) * (self.size * 0.35)
                y2 = center_y + math.sin(angle) * (self.size * 0.35)
                
                context.stroke_style = f'rgba(230, 233, 239, {opacity})'
                context.move_to(x1, y1)
                context.line_to(x2, y2)
                context.stroke()
        
        elif self.icon_type == 'pulse':
            # Pulsing circle
            radius = (self.size * 0.3) + (math.sin(self.animation_frame * 0.1) * 5)
            context.stroke_ellipse(
                center_x - radius, center_y - radius,
                radius * 2, radius * 2
            )
    
    def _start_animation(self):
        """Start animation loop"""
        async def animate():
            while self.animated:
                self.refresh()
                await asyncio.sleep(1/60)  # 60 FPS
        
        asyncio.create_task(animate())

class ModernProgressBar(toga.Box):
    """Custom progress bar with glass morphism styling"""
    
    def __init__(self, value: float = 0.0, max_value: float = 100.0, 
                 show_percentage: bool = True, color: str = '#6bbf59', *args, **kwargs):
        super().__init__(style=Pack(direction=COLUMN), *args, **kwargs)
        
        self.value = value
        self.max_value = max_value
        self.show_percentage = show_percentage
        self.color = color
        
        self._build_progress_bar()
    
    def _build_progress_bar(self):
        """Build the progress bar components"""
        # Progress container
        self.container = toga.Box(
            style=Pack(
                direction=ROW,
                height=8,
                background_color='rgba(255, 255, 255, 0.1)',
                border_radius=4,
                margin_bottom=8 if self.show_percentage else 0
            )
        )
        
        # Progress fill
        progress_width = (self.value / self.max_value) * 100 if self.max_value > 0 else 0
        self.progress_fill = toga.Box(
            style=Pack(
                width=f'{progress_width}%',
                height=8,
                background_color=self.color,
                border_radius=4
            )
        )
        
        self.container.add(self.progress_fill)
        self.add(self.container)
        
        # Percentage label
        if self.show_percentage:
            percentage = (self.value / self.max_value) * 100 if self.max_value > 0 else 0
            self.percentage_label = toga.Label(
                f'{percentage:.1f}%',
                style=Pack(
                    font_size=12,
                    color='#9aa4b2',
                    text_align=CENTER
                )
            )
            self.add(self.percentage_label)
    
    def update_progress(self, value: float):
        """Update progress value"""
        self.value = min(max(value, 0), self.max_value)
        
        # Update progress fill width
        progress_width = (self.value / self.max_value) * 100 if self.max_value > 0 else 0
        # Note: Toga doesn't support dynamic width updates easily
        # This would need to be rebuilt or use a different approach
        
        # Update percentage label
        if self.show_percentage and hasattr(self, 'percentage_label'):
            percentage = (self.value / self.max_value) * 100 if self.max_value > 0 else 0
            self.percentage_label.text = f'{percentage:.1f}%'

class ModernSwitch(toga.Box):
    """Custom switch component with glass morphism styling"""
    
    def __init__(self, label: str = "", value: bool = False, 
                 on_change: Optional[Callable] = None, *args, **kwargs):
        super().__init__(style=Pack(direction=ROW, alignment=CENTER), *args, **kwargs)
        
        self.label_text = label
        self.value = value
        self.on_change = on_change
        
        self._build_switch()
    
    def _build_switch(self):
        """Build the switch components"""
        # Label
        if self.label_text:
            self.label = toga.Label(
                self.label_text,
                style=Pack(
                    font_size=14,
                    color='#e6e9ef',
                    padding_right=12
                )
            )
            self.add(self.label)
        
        # Switch container
        self.switch_container = toga.Box(
            style=Pack(
                width=50,
                height=26,
                background_color='rgba(255, 255, 255, 0.1)' if not self.value else '#6bbf59',
                border_radius=13,
                border_width=1,
                border_color='rgba(255, 255, 255, 0.2)',
                direction=ROW,
                alignment=LEFT if not self.value else RIGHT,
                padding=2
            )
        )
        
        # Switch thumb
        self.switch_thumb = toga.Box(
            style=Pack(
                width=22,
                height=22,
                background_color='#ffffff',
                border_radius=11,
                box_shadow='0 2px 4px rgba(0, 0, 0, 0.2)'
            )
        )
        
        self.switch_container.add(self.switch_thumb)
        self.add(self.switch_container)
    
    def toggle(self):
        """Toggle switch value"""
        self.value = not self.value
        self._update_appearance()
        
        if self.on_change:
            self.on_change(self.value)
    
    def _update_appearance(self):
        """Update switch appearance based on value"""
        # Update container background
        bg_color = '#6bbf59' if self.value else 'rgba(255, 255, 255, 0.1)'
        # Note: Dynamic style updates in Toga may require rebuilding the component
        
        # Update thumb position
        alignment = RIGHT if self.value else LEFT
        # Note: Dynamic alignment changes may require rebuilding

class ModernTooltip(toga.Box):
    """Custom tooltip component"""
    
    def __init__(self, text: str, position: str = 'top', *args, **kwargs):
        super().__init__(
            style=Pack(
                direction=COLUMN,
                background_color='rgba(0, 0, 0, 0.9)',
                color='#ffffff',
                border_radius=6,
                padding=8,
                font_size=12,
                position='absolute',
                z_index=1000
            ),
            *args, **kwargs
        )
        
        self.text = text
        self.position = position
        
        self._build_tooltip()
    
    def _build_tooltip(self):
        """Build tooltip content"""
        tooltip_label = toga.Label(
            self.text,
            style=Pack(
                color='#ffffff',
                font_size=12,
                text_align=CENTER
            )
        )
        self.add(tooltip_label)
    
    def show_at(self, x: int, y: int):
        """Show tooltip at specific coordinates"""
        # Position tooltip based on position preference
        offset_x, offset_y = 0, 0
        
        if self.position == 'top':
            offset_y = -40
        elif self.position == 'bottom':
            offset_y = 40
        elif self.position == 'left':
            offset_x = -100
        elif self.position == 'right':
            offset_x = 100
        
        # Note: Absolute positioning in Toga may require different approach
        self.style.left = x + offset_x
        self.style.top = y + offset_y

class ModernDropdown(toga.Selection):
    """Enhanced dropdown with glass morphism styling"""
    
    def __init__(self, items: List[str], placeholder: str = "Select an option...", 
                 on_selection: Optional[Callable] = None, *args, **kwargs):
        super().__init__(items=items, on_selection=on_selection, *args, **kwargs)
        
        self.placeholder = placeholder
        self._apply_styles()
    
    def _apply_styles(self):
        """Apply glass morphism styles to dropdown"""
        glass_style = GlassMorphismStyles.glass_input()
        
        # Apply styles to the selection widget
        for key, value in glass_style.items():
            if hasattr(self.style, key):
                setattr(self.style, key, value)

class ModernTextInput(toga.TextInput):
    """Enhanced text input with glass morphism styling and validation"""
    
    def __init__(self, placeholder: str = "", validator: Optional[Callable] = None,
                 error_message: str = "", *args, **kwargs):
        super().__init__(placeholder=placeholder, *args, **kwargs)
        
        self.validator = validator
        self.error_message = error_message
        self.is_valid = True
        
        self._apply_styles()
        self._setup_validation()
    
    def _apply_styles(self):
        """Apply glass morphism styles"""
        glass_style = GlassMorphismStyles.glass_input()
        
        for key, value in glass_style.items():
            if hasattr(self.style, key):
                setattr(self.style, key, value)
    
    def _setup_validation(self):
        """Setup input validation"""
        if self.validator:
            # Note: Toga input validation would need custom implementation
            pass
    
    def validate(self) -> bool:
        """Validate input value"""
        if self.validator:
            self.is_valid = self.validator(self.value)
            self._update_validation_appearance()
            return self.is_valid
        return True
    
    def _update_validation_appearance(self):
        """Update appearance based on validation state"""
        if not self.is_valid:
            # Add error styling
            self.style.border_color = 'rgba(244, 67, 54, 0.5)'
            self.style.box_shadow = '0 0 0 2px rgba(244, 67, 54, 0.2)'
        else:
            # Reset to normal styling
            self.style.border_color = 'rgba(255, 255, 255, 0.1)'
            self.style.box_shadow = 'none'

# Utility functions for easy widget creation
def create_glass_card(title: str, content: str, variant: str = 'default') -> ModernCard:
    """Create a glass morphism card quickly"""
    return ModernCard(title=title, content=content, variant=variant)

def create_modern_button(text: str, on_press: Callable, variant: str = 'primary') -> ModernButton:
    """Create a modern button quickly"""
    return ModernButton(text=text, on_press=on_press, variant=variant)

def create_icon_button(icon: str, on_press: Callable, size: int = 24) -> toga.Box:
    """Create an icon button"""
    container = toga.Box(style=Pack(direction=ROW, padding=8))
    icon_widget = ModernIcon(icon, size=size)
    # Note: Would need to add click handling
    container.add(icon_widget)
    return container