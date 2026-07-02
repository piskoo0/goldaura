"""
Global image handling and optimization for GOLD Aura.
Standardizes image sizing, formats, and aspect ratios across the entire website.
"""
import os
from pathlib import Path
from PIL import Image
import hashlib

# Image size standards (width x height)
IMAGE_SIZES = {
    'product_card': (300, 300),      # 1:1 square for product cards
    'product_detail': (600, 600),    # 1:1 square for product detail gallery
    'product_thumb': (90, 90),       # 1:1 square for cart/small thumbnails
    'admin_preview': (150, 150),     # 1:1 square for admin previews
}

# Minimum acceptable dimensions (width x height)
MINIMUM_SIZE = (1000, 1000)

# Recommended dimensions (width x height)
RECOMMENDED_SIZE = (1500, 1500)

# Maximum file size (in bytes)
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB

# Supported formats
SUPPORTED_FORMATS = {'JPEG', 'PNG', 'WEBP'}


class ImageValidator:
    """Validates image dimensions, size, and format."""

    @staticmethod
    def get_image_dimensions(file_path):
        """
        Get image width and height.
        
        Args:
            file_path: Path to image file
            
        Returns:
            Tuple of (width, height) or (None, None) if invalid
        """
        try:
            with Image.open(file_path) as img:
                return img.size
        except Exception:
            return None, None

    @staticmethod
    def validate_image(file_path, filename):
        """
        Validate image file.
        
        Args:
            file_path: Path to uploaded file
            filename: Original filename
            
        Returns:
            Dict with validation result: {
                'valid': bool,
                'width': int or None,
                'height': int or None,
                'size_bytes': int,
                'size_mb': float,
                'format': str or None,
                'warnings': list,
                'errors': list
            }
        """
        result = {
            'valid': True,
            'width': None,
            'height': None,
            'size_bytes': 0,
            'size_mb': 0.0,
            'format': None,
            'warnings': [],
            'errors': []
        }

        # Check file exists
        if not os.path.exists(file_path):
            result['errors'].append('File not found')
            result['valid'] = False
            return result

        # Check file size
        size_bytes = os.path.getsize(file_path)
        size_mb = size_bytes / (1024 * 1024)
        result['size_bytes'] = size_bytes
        result['size_mb'] = round(size_mb, 2)

        if size_bytes > MAX_FILE_SIZE:
            result['errors'].append(f'File size {size_mb:.1f}MB exceeds maximum {MAX_FILE_SIZE / (1024 * 1024):.0f}MB')
            result['valid'] = False

        # Check format and get dimensions
        try:
            with Image.open(file_path) as img:
                result['format'] = img.format
                width, height = img.size
                result['width'] = width
                result['height'] = height

                # Validate format
                if img.format not in SUPPORTED_FORMATS:
                    result['errors'].append(f'Format {img.format} not supported. Use JPG, PNG, or WEBP.')
                    result['valid'] = False

                # Check minimum dimensions
                if width < MINIMUM_SIZE[0] or height < MINIMUM_SIZE[1]:
                    result['errors'].append(
                        f'Image too small: {width}×{height}px. '
                        f'Minimum is {MINIMUM_SIZE[0]}×{MINIMUM_SIZE[1]}px.'
                    )
                    result['valid'] = False

                # Check if smaller than recommended (warning, not error)
                if width < RECOMMENDED_SIZE[0] or height < RECOMMENDED_SIZE[1]:
                    result['warnings'].append(
                        f'Image smaller than recommended: {width}×{height}px. '
                        f'Recommended is {RECOMMENDED_SIZE[0]}×{RECOMMENDED_SIZE[1]}px.'
                    )

                # Check if image is square (warning if not)
                if abs(width - height) > 50:  # Allow slight variation
                    result['warnings'].append(
                        f'Image is not square: {width}×{height}px. '
                        f'Square images (1:1) display best in product cards.'
                    )

        except Exception as e:
            result['errors'].append(f'Invalid image file: {str(e)}')
            result['valid'] = False

        return result


class ImageOptimizer:
    """Optimizes and processes images."""

    @staticmethod
    def optimize_image(input_path, output_path, target_format='WEBP', quality=85):
        """
        Optimize image: convert format and compress.
        
        Args:
            input_path: Path to input image
            output_path: Path to save optimized image
            target_format: Output format (WEBP, PNG, JPEG)
            quality: Compression quality (1-100)
            
        Returns:
            Dict with result: {'success': bool, 'error': str or None, 'size_before': int, 'size_after': int}
        """
        result = {'success': False, 'error': None, 'size_before': 0, 'size_after': 0}

        try:
            size_before = os.path.getsize(input_path)
            result['size_before'] = size_before

            with Image.open(input_path) as img:
                # Convert RGBA to RGB for JPEG
                if target_format == 'JPEG' and img.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = background

                # Save optimized image
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                img.save(output_path, format=target_format, quality=quality, optimize=True)

                size_after = os.path.getsize(output_path)
                result['size_after'] = size_after
                result['success'] = True

        except Exception as e:
            result['error'] = str(e)

        return result

    @staticmethod
    def resize_image(input_path, output_path, width, height, target_format='WEBP', quality=85):
        """
        Resize image to exact dimensions using contain method (no cropping).
        Adds padding if necessary to maintain aspect ratio.
        
        Args:
            input_path: Path to input image
            output_path: Path to save resized image
            width: Target width
            height: Target height
            target_format: Output format
            quality: Compression quality
            
        Returns:
            Dict with result
        """
        result = {'success': False, 'error': None}

        try:
            with Image.open(input_path) as img:
                # Convert RGBA to RGB if needed
                if target_format == 'JPEG' and img.mode in ('RGBA', 'LA', 'P'):
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = background

                # Calculate aspect-ratio-preserving resize
                img.thumbnail((width, height), Image.Resampling.LANCZOS)

                # Create new image with padding (white background)
                new_img = Image.new('RGB' if target_format == 'JPEG' else 'RGBA', (width, height), (255, 255, 255))
                offset = ((width - img.width) // 2, (height - img.height) // 2)
                new_img.paste(img, offset)

                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                new_img.save(output_path, format=target_format, quality=quality, optimize=True)
                result['success'] = True

        except Exception as e:
            result['error'] = str(e)

        return result


class ImageManager:
    """Manages image lifecycle: upload, validation, optimization, storage."""

    def __init__(self, upload_folder):
        """
        Initialize image manager.
        
        Args:
            upload_folder: Base folder for uploads (e.g., static/uploads)
        """
        self.upload_folder = upload_folder
        self.products_folder = os.path.join(upload_folder, 'products')
        self.thumbs_folder = os.path.join(upload_folder, 'products', 'thumbs')

    def process_product_image(self, file_path, filename):
        """
        Process uploaded product image: validate, optimize, generate thumbnails.
        
        Args:
            file_path: Uploaded file path
            filename: Original filename
            
        Returns:
            Dict with processing result
        """
        result = {
            'success': False,
            'validation': None,
            'original_path': None,
            'optimized_path': None,
            'thumb_path': None,
            'errors': []
        }

        # Validate
        validation = ImageValidator.validate_image(file_path, filename)
        result['validation'] = validation

        if not validation['valid']:
            result['errors'] = validation['errors']
            return result

        try:
            # Generate unique filename
            file_hash = hashlib.md5(f"{filename}{os.urandom(16).hex()}".encode()).hexdigest()[:8]
            name_only = Path(filename).stem
            safe_name = f"{name_only}_{file_hash}.webp"

            # Paths
            original_path = os.path.join(self.products_folder, safe_name)
            thumb_path = os.path.join(self.thumbs_folder, f"thumb_{safe_name}")

            # Optimize main image
            os.makedirs(self.products_folder, exist_ok=True)
            opt_result = ImageOptimizer.optimize_image(file_path, original_path, 'WEBP', quality=85)
            if not opt_result['success']:
                result['errors'].append(f"Optimization failed: {opt_result['error']}")
                return result

            # Generate thumbnail (90x90)
            os.makedirs(self.thumbs_folder, exist_ok=True)
            thumb_result = ImageOptimizer.resize_image(file_path, thumb_path, 90, 90, 'WEBP', quality=85)
            if not thumb_result['success']:
                result['errors'].append(f"Thumbnail generation failed: {thumb_result['error']}")

            result['success'] = True
            result['original_path'] = f"uploads/products/{safe_name}"
            result['thumb_path'] = f"uploads/products/thumbs/thumb_{safe_name}"

        except Exception as e:
            result['errors'].append(str(e))

        return result
