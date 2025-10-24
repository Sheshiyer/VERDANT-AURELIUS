"""
Glass Morphism Styling Utilities for Toga
Advanced visual effects including gradients, blurs, and animations
"""

import toga
from toga.style import Pack
import math
import random
import colorsys
from typing import List, Tuple, Dict, Any

class GlassMorphismStyles:
    """Collection of glass morphism style presets"""
    
    # Color palettes for different themes
    PALETTES = {
        'aurora': [
            '#667eea', '#764ba2', '#f093fb', '#f5576c',
            '#4facfe', '#00f2fe', '#43e97b', '#38f9d7'
        ],
        'sunset': [
            '#fa709a', '#fee140', '#ff9a9e', '#fecfef',
            '#ffecd2', '#fcb69f', '#ff8a80', '#ff5722'
        ],
        'ocean': [
            '#2196f3', '#21cbf3', '#00bcd4', '#009688',
            '#4caf50', '#8bc34a', '#cddc39', '#ffeb3b'
        ],
        'cosmic': [
            '#8e2de2', '#4a00e0', '#667eea', '#764ba2',
            '#f093fb', '#f5576c', '#fa709a', '#fee140'
        ]
    }
    
    @staticmethod
    def glass_card(opacity: float = 0.1, blur: int = 20, border_opacity: float = 0.2) -> Dict[str, Any]:
        """Create a glass morphism card style"""
        return {
            'background_color': f'rgba(255, 255, 255, {opacity})',
            'border_radius': 16,
            'border_width': 1,
            'border_color': f'rgba(255, 255, 255, {border_opacity})',
            'backdrop_filter': f'blur({blur}px)',
            'box_shadow': '0 8px 32px rgba(0, 0, 0, 0.3)',
            'padding': 20,
            'margin': 10
        }
    
    @staticmethod
    def glass_button(variant: str = 'primary') -> Dict[str, Any]:
        """Create glass morphism button styles"""
        styles = {
            'primary': {
                'background_color': 'rgba(107, 191, 89, 0.9)',
                'color': '#0b0f14',
                'border_radius': 12,
                'border_width': 1,
                'border_color': 'rgba(255, 255, 255, 0.2)',
                'backdrop_filter': 'blur(10px)',
                'box_shadow': '0 8px 32px rgba(107, 191, 89, 0.3)',
                'padding': (12, 24)
            },
            'secondary': {
                'background_color': 'rgba(255, 255, 255, 0.1)',
                'color': '#e6e9ef',
                'border_radius': 12,
                'border_width': 1,
                'border_color': 'rgba(255, 255, 255, 0.2)',
                'backdrop_filter': 'blur(10px)',
                'box_shadow': '0 4px 16px rgba(0, 0, 0, 0.2)',
                'padding': (12, 24)
            },
            'glass': {
                'background_color': 'rgba(255, 255, 255, 0.05)',
                'color': '#e6e9ef',
                'border_radius': 16,
                'border_width': 1,
                'border_color': 'rgba(255, 255, 255, 0.1)',
                'backdrop_filter': 'blur(20px)',
                'box_shadow': '0 8px 32px rgba(0, 0, 0, 0.3)',
                'padding': (16, 32)
            },
            'danger': {
                'background_color': 'rgba(244, 67, 54, 0.8)',
                'color': '#ffffff',
                'border_radius': 12,
                'border_width': 1,
                'border_color': 'rgba(255, 255, 255, 0.2)',
                'backdrop_filter': 'blur(10px)',
                'box_shadow': '0 8px 32px rgba(244, 67, 54, 0.3)',
                'padding': (12, 24)
            }
        }
        return styles.get(variant, styles['primary'])
    
    @staticmethod
    def glass_input() -> Dict[str, Any]:
        """Create glass morphism input field style"""
        return {
            'background_color': 'rgba(255, 255, 255, 0.05)',
            'color': '#e6e9ef',
            'border_radius': 8,
            'border_width': 1,
            'border_color': 'rgba(255, 255, 255, 0.1)',
            'backdrop_filter': 'blur(10px)',
            'padding': (12, 16),
            'font_size': 14
        }

class GradientGenerator:
    """Generate beautiful gradient combinations"""
    
    @staticmethod
    def create_gradient(colors: List[str], direction: str = 'linear') -> str:
        """Create CSS gradient string"""
        if direction == 'linear':
            return f"linear-gradient(135deg, {', '.join(colors)})"
        elif direction == 'radial':
            return f"radial-gradient(circle, {', '.join(colors)})"
        elif direction == 'conic':
            return f"conic-gradient({', '.join(colors)})"
        return colors[0]  # Fallback to solid color
    
    @staticmethod
    def generate_random_gradient(palette: str = 'aurora') -> List[str]:
        """Generate a random gradient from a palette"""
        colors = GlassMorphismStyles.PALETTES.get(palette, GlassMorphismStyles.PALETTES['aurora'])
        return random.sample(colors, random.randint(2, 4))
    
    @staticmethod
    def interpolate_colors(color1: str, color2: str, steps: int = 10) -> List[str]:
        """Interpolate between two colors"""
        # Convert hex to RGB
        def hex_to_rgb(hex_color):
            hex_color = hex_color.lstrip('#')
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
        def rgb_to_hex(rgb):
            return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
        
        rgb1 = hex_to_rgb(color1)
        rgb2 = hex_to_rgb(color2)
        
        colors = []
        for i in range(steps):
            ratio = i / (steps - 1)
            r = int(rgb1[0] + (rgb2[0] - rgb1[0]) * ratio)
            g = int(rgb1[1] + (rgb2[1] - rgb1[1]) * ratio)
            b = int(rgb1[2] + (rgb2[2] - rgb1[2]) * ratio)
            colors.append(rgb_to_hex((r, g, b)))
        
        return colors

class AnimationEffects:
    """Animation utilities for dynamic effects"""
    
    @staticmethod
    def create_floating_animation(duration: float = 3.0, distance: float = 10.0) -> Dict[str, Any]:
        """Create floating animation parameters"""
        return {
            'animation': f'float {duration}s ease-in-out infinite',
            'transform_origin': 'center',
            'keyframes': {
                '0%': {'transform': 'translateY(0px)'},
                '50%': {'transform': f'translateY(-{distance}px)'},
                '100%': {'transform': 'translateY(0px)'}
            }
        }
    
    @staticmethod
    def create_pulse_animation(duration: float = 2.0, scale_max: float = 1.05) -> Dict[str, Any]:
        """Create pulsing animation parameters"""
        return {
            'animation': f'pulse {duration}s ease-in-out infinite',
            'transform_origin': 'center',
            'keyframes': {
                '0%': {'transform': 'scale(1)', 'opacity': '1'},
                '50%': {'transform': f'scale({scale_max})', 'opacity': '0.8'},
                '100%': {'transform': 'scale(1)', 'opacity': '1'}
            }
        }
    
    @staticmethod
    def create_shimmer_animation(duration: float = 2.5) -> Dict[str, Any]:
        """Create shimmer effect animation"""
        return {
            'animation': f'shimmer {duration}s linear infinite',
            'background_size': '200% 100%',
            'keyframes': {
                '0%': {'background_position': '-200% 0'},
                '100%': {'background_position': '200% 0'}
            }
        }

class NoiseTextureGenerator:
    """Generate noise textures for backgrounds"""
    
    @staticmethod
    def generate_noise_pattern(width: int = 100, height: int = 100, intensity: float = 0.1) -> List[List[float]]:
        """Generate a 2D noise pattern"""
        noise = []
        for y in range(height):
            row = []
            for x in range(width):
                # Simple noise using sine waves
                value = (
                    math.sin(x * 0.1) * math.cos(y * 0.1) * 0.5 +
                    math.sin(x * 0.05) * math.cos(y * 0.15) * 0.3 +
                    math.sin(x * 0.2) * math.cos(y * 0.08) * 0.2
                ) * intensity
                row.append(abs(value))
            noise.append(row)
        return noise
    
    @staticmethod
    def create_noise_css(intensity: float = 0.02) -> str:
        """Create CSS for noise texture overlay"""
        return f"""
        background-image: 
            radial-gradient(circle at 25% 25%, rgba(255,255,255,{intensity}) 0%, transparent 50%),
            radial-gradient(circle at 75% 75%, rgba(255,255,255,{intensity}) 0%, transparent 50%),
            radial-gradient(circle at 50% 50%, rgba(255,255,255,{intensity/2}) 0%, transparent 50%);
        background-size: 50px 50px, 80px 80px, 120px 120px;
        background-position: 0 0, 40px 40px, 80px 80px;
        """

class BlobGenerator:
    """Generate organic blob shapes for backgrounds"""
    
    @staticmethod
    def create_blob_path(points: int = 8, radius: float = 100, irregularity: float = 0.3) -> str:
        """Generate SVG path for organic blob shape"""
        angle_step = 2 * math.pi / points
        path_points = []
        
        for i in range(points):
            angle = i * angle_step
            # Add some randomness to the radius
            r = radius * (1 + random.uniform(-irregularity, irregularity))
            x = r * math.cos(angle)
            y = r * math.sin(angle)
            path_points.append((x, y))
        
        # Create smooth curves between points
        path = f"M {path_points[0][0]},{path_points[0][1]}"
        
        for i in range(len(path_points)):
            current = path_points[i]
            next_point = path_points[(i + 1) % len(path_points)]
            
            # Control points for smooth curves
            cp1_x = current[0] + (next_point[0] - current[0]) * 0.3
            cp1_y = current[1] + (next_point[1] - current[1]) * 0.3
            cp2_x = next_point[0] - (next_point[0] - current[0]) * 0.3
            cp2_y = next_point[1] - (next_point[1] - current[1]) * 0.3
            
            path += f" C {cp1_x},{cp1_y} {cp2_x},{cp2_y} {next_point[0]},{next_point[1]}"
        
        path += " Z"
        return path
    
    @staticmethod
    def create_animated_blob(colors: List[str], size: Tuple[int, int] = (200, 200)) -> str:
        """Create animated blob SVG"""
        blob_path = BlobGenerator.create_blob_path()
        gradient_id = f"blob-gradient-{random.randint(1000, 9999)}"
        
        svg = f"""
        <svg width="{size[0]}" height="{size[1]}" viewBox="-100 -100 200 200">
            <defs>
                <radialGradient id="{gradient_id}" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" style="stop-color:{colors[0]};stop-opacity:0.8"/>
                    <stop offset="100%" style="stop-color:{colors[1] if len(colors) > 1 else colors[0]};stop-opacity:0.2"/>
                </radialGradient>
                <filter id="blur">
                    <feGaussianBlur stdDeviation="3"/>
                </filter>
            </defs>
            <path d="{blob_path}" fill="url(#{gradient_id})" filter="url(#blur)">
                <animateTransform
                    attributeName="transform"
                    type="rotate"
                    values="0;360"
                    dur="20s"
                    repeatCount="indefinite"/>
            </path>
        </svg>
        """
        return svg

class ThemeManager:
    """Manage different visual themes"""
    
    THEMES = {
        'dark_glass': {
            'background': '#0a0e13',
            'surface': 'rgba(255, 255, 255, 0.05)',
            'primary': '#6bbf59',
            'secondary': '#4facfe',
            'text': '#e6e9ef',
            'text_secondary': '#9aa4b2',
            'border': 'rgba(255, 255, 255, 0.1)',
            'shadow': 'rgba(0, 0, 0, 0.3)'
        },
        'light_glass': {
            'background': '#f5f7fa',
            'surface': 'rgba(255, 255, 255, 0.7)',
            'primary': '#5a9f47',
            'secondary': '#3d8bfe',
            'text': '#2c3e50',
            'text_secondary': '#7f8c8d',
            'border': 'rgba(0, 0, 0, 0.1)',
            'shadow': 'rgba(0, 0, 0, 0.1)'
        },
        'cosmic': {
            'background': '#1a0033',
            'surface': 'rgba(138, 43, 226, 0.1)',
            'primary': '#8e2de2',
            'secondary': '#4a00e0',
            'text': '#ffffff',
            'text_secondary': '#b19cd9',
            'border': 'rgba(138, 43, 226, 0.3)',
            'shadow': 'rgba(138, 43, 226, 0.2)'
        }
    }
    
    @staticmethod
    def get_theme_styles(theme_name: str = 'dark_glass') -> Dict[str, str]:
        """Get theme color variables"""
        return ThemeManager.THEMES.get(theme_name, ThemeManager.THEMES['dark_glass'])
    
    @staticmethod
    def apply_theme_to_style(style_dict: Dict[str, Any], theme_name: str = 'dark_glass') -> Dict[str, Any]:
        """Apply theme colors to a style dictionary"""
        theme = ThemeManager.get_theme_styles(theme_name)
        
        # Replace theme variables in style values
        for key, value in style_dict.items():
            if isinstance(value, str):
                for theme_key, theme_value in theme.items():
                    value = value.replace(f'var(--{theme_key})', theme_value)
                style_dict[key] = value
        
        return style_dict

# Utility functions for easy access
def glass_card(opacity: float = 0.1, blur: int = 20) -> Dict[str, Any]:
    """Quick access to glass card style"""
    return GlassMorphismStyles.glass_card(opacity, blur)

def glass_button(variant: str = 'primary') -> Dict[str, Any]:
    """Quick access to glass button style"""
    return GlassMorphismStyles.glass_button(variant)

def random_gradient(palette: str = 'aurora') -> List[str]:
    """Quick access to random gradient generation"""
    return GradientGenerator.generate_random_gradient(palette)

def create_blob_svg(colors: List[str], size: Tuple[int, int] = (200, 200)) -> str:
    """Quick access to blob SVG generation"""
    return BlobGenerator.create_animated_blob(colors, size)