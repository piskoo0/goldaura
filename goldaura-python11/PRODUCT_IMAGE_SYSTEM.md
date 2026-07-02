# GOLD Aura Global Product Image System

## Overview

This document describes the standardized product image system implemented across GOLD Aura. All product images are now consistent, optimized, and use a single component-based CSS system.

## Image Size Standards

### Recommended Dimensions
- **Size**: 1500 × 1500 pixels
- **Aspect Ratio**: 1:1 (Square)
- **Format**: JPG, PNG, or WEBP
- **Maximum File Size**: 5 MB
- **Background**: White or transparent recommended

### Minimum Acceptable Dimensions
- **Size**: 1000 × 1000 pixels
- Images smaller than this will be rejected
- The system will display a clear warning if dimensions are below recommended

## Global CSS Components

All product images use standardized CSS classes. Never use custom image CSS - always use these components:

### 1. Product Card Images (Homepage, Shop)
```css
.img-product-card
```
- Size: 300 × 300 px (1:1 square)
- Object-fit: `contain`
- Includes hover scale effect (1.03x)
- Used in: Homepage, product listings, category pages

**HTML Example:**
```html
<a href="#" class="img-product-card">
  <img src="{{ product_image_url(p['image']) }}" alt="{{ p['name'] }}" loading="lazy">
</a>
```

### 2. Product Detail Gallery
```css
.img-product-detail
```
- Size: 600 × 600 px (1:1 square)
- Object-fit: `contain`
- Includes zoom functionality
- Used in: Product detail page, lightbox

**HTML Example:**
```html
<div class="img-product-detail">
  <img src="{{ product_image_url(image) }}" alt="{{ p['name'] }}">
</div>
```

### 3. Cart Thumbnails
```css
.img-product-thumb
```
- Size: 90 × 90 px (1:1 square)
- Object-fit: `contain`
- Border: 1px solid
- Used in: Shopping cart, order summary, mini cart

**HTML Example:**
```html
<img src="{{ product_image_url(product['image']) }}" alt="" class="img-product-thumb">
```

### 4. Admin Preview
```css
.img-admin-preview
```
- Size: 150 × 150 px (1:1 square)
- Object-fit: `contain`
- Used in: Admin dashboard, product management

**HTML Example:**
```html
<div class="img-admin-preview">
  <img src="{{ product_image_url(product['image']) }}" alt="">
</div>
```

## Image Format Guidelines

### Supported Formats
- **JPEG** - Best for photographs, compressed quality
- **PNG** - Best for graphics, supports transparency
- **WEBP** - Best for web, modern format with best compression

### Color Space
- **sRGB** recommended
- **CMYK** will be converted automatically
- **Grayscale** acceptable

### Background
- **White** - Preferred for product photography
- **Transparent** - Acceptable for PNG/WEBP
- **Avoid** - Busy patterns, gradients, or shadows

## Upload Process

### Admin Product Upload Form

Located in `/admin/products/add` and `/admin/products/edit/{id}`

#### What Users See:
1. **Image Guidelines Panel** - Recommended and minimum dimensions
2. **Upload Area** - Drag & drop or click to select
3. **Image Preview** - Shows selected image
4. **Image Information** - Displays dimensions, file size
5. **Validation Warnings** - Alerts if dimensions are non-ideal

#### Validation Rules:
- ✓ File format: JPG, PNG, or WEBP only
- ✓ File size: Maximum 5 MB
- ✓ Minimum dimensions: 1000 × 1000 px
- ⚠ Warning if smaller than 1500 × 1500 px recommended
- ⚠ Warning if not square (1:1 aspect ratio)

### Image Processing Pipeline

1. **Upload** - File sent to server
2. **Validation** - Checked for format, size, dimensions
3. **Optimization** - Compressed and converted to WEBP if needed
4. **Thumbnail** - 90 × 90 px version generated automatically
5. **Storage** - Original and thumbnail saved separately

## File Structure

```
static/
├── uploads/
│   └── products/
│       ├── [product-images].webp       (optimized original)
│       └── thumbs/
│           └── thumb_[product].webp    (90x90 thumbnail)
└── css/
    └── style.css                       (global image components)
```

## Database Integration

### Products Table
```sql
id          - Product ID
image       - Primary image path (e.g., 'uploads/products/sample.webp')
```

### Product Images Table (for galleries)
```sql
product_images:
- product_id    - Foreign key to products
- image_path    - Full path to image
- sort_order    - Display order
```

## Template Usage Examples

### Homepage Product Card
```html
<article class="card">
  <a href="{{ url_for('product_detail', slug=p['slug']) }}" class="img-product-card">
    <img src="{{ product_image_url(p['image']) }}" alt="{{ p['name'] }}" loading="lazy">
  </a>
  <div class="card-body">
    <!-- ... card content ... -->
  </div>
</article>
```

### Product Detail Page
```html
<div class="product-img">
  <div class="img-product-detail">
    <img src="{{ product_image_url(first_image) }}" alt="{{ p['name'] }}">
  </div>
</div>
```

### Shopping Cart
```html
<table class="cart-table">
  <tbody>
    {% for item in items %}
    <tr>
      <td>
        <img src="{{ product_image_url(item.product['image']) }}" alt="" class="img-product-thumb">
      </td>
      <!-- ... more cells ... -->
    </tr>
    {% endfor %}
  </tbody>
</table>
```

### Related Products (Homepage Section)
```html
{% for product in related_products %}
<div class="img-product-card">
  <img src="{{ product_image_url(product['image']) }}" alt="{{ product['name'] }}" loading="lazy">
</div>
{% endfor %}
```

## Image Optimization

### Automatic Processing
- All uploads are automatically converted to WEBP format
- Images are compressed using quality level 85 (excellent quality, small file size)
- Metadata is stripped for smaller file sizes
- Aspect ratio is preserved (images use `object-fit: contain`)

### Performance
- Original: ~500KB → 80-120KB (WEBP optimized)
- Thumbnail: 90×90 → 5-10KB
- Total storage savings: ~70-80%

## Troubleshooting

### Image Appears Stretched
- ❌ Wrong - Using `.card-img img { object-fit: cover }`
- ✓ Correct - Using `.img-product-card { object-fit: contain }`

### Image Appears Blurry
- ❌ Wrong - Uploading small images (< 1000px)
- ✓ Correct - Upload 1500px minimum

### Image Has Wrong Aspect Ratio
- ❌ Wrong - Uploading non-square images
- ✓ Correct - Crop to 1:1 before uploading

### Image Not Displaying
- Check: File path in database is correct
- Check: Image file exists in `/static/uploads/products/`
- Check: File permissions are readable
- Check: Image URL helper function works correctly

## Admin Dashboard Statistics

The admin dashboard shows:
- Total images: Number of product images in database
- Total storage: Combined file size of all images
- Average image size: Per-image storage usage
- Last updated: When images were last processed

## Best Practices

### Do's ✓
- Use square images (1:1 aspect ratio)
- Use 1500 × 1500 px or larger
- Use white or transparent background
- Use high-quality original images
- Use descriptive alt text
- Lazy load images on list pages
- Compress images before uploading

### Don'ts ✗
- Don't upload cropped/stretched images
- Don't use images smaller than 1000px
- Don't use images larger than 5MB
- Don't use CMYK color space
- Don't use images with visible artifacts
- Don't mix formats (some JPG, some PNG)
- Don't use custom CSS for images

## Future Enhancements

Planned improvements:
- [ ] Automatic image cropping to square
- [ ] Batch upload with progress bar
- [ ] Image comparison (before/after optimization)
- [ ] CDN integration for faster delivery
- [ ] Responsive image sizes (srcset generation)
- [ ] WebP with fallback for older browsers

## Support

For issues with product images:
1. Check this documentation
2. Review admin upload guidelines
3. Contact development team with:
   - Product ID
   - Screenshot of issue
   - Original image file
