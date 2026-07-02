from flask import render_template, request, redirect, url_for, session, flash, jsonify, abort
from . import shop_bp
from app import (
    cart_items_and_total,
    get_shipping_cities,
    get_effective_shipping_fee,
    get_settings,
    get_payment_status_for_method,
    normalize_payment_method_value,
    current_user,
    is_admin_user,
    PAYMENT_METHOD_OPTIONS,
)
from database.db import get_db
from services.product_service import get_categories, get_product_by_slug, get_product_colors, get_product_gallery
from services.shop_service import create_checkout_order, validate_checkout_form, get_favorite_products
from utils.common import get_cart, normalize_phone_value


@shop_bp.route('/boutique', endpoint='boutique')
def boutique():
    db = get_db()
    cat = request.args.get('cat', '')
    q = request.args.get('q', '').strip()
    sort = request.args.get('sort', 'new')
    sql = 'SELECT p.*, c.name AS category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE 1=1'
    args = []
    if cat:
        sql += ' AND LOWER(COALESCE(c.name, p.category))=?'
        args.append(cat.lower())
    if q:
        sql += ' AND p.name LIKE ?'
        args.append(f'%{q}%')
    sql += {
        'price_asc': ' ORDER BY p.price_eur ASC',
        'price_desc': ' ORDER BY p.price_eur DESC',
        'new': ' ORDER BY p.id DESC',
    }.get(sort, ' ORDER BY p.id DESC')
    products = db.execute(sql, args).fetchall()
    categories = get_categories(db)
    user = current_user()
    favorite_product_ids = set()
    if user:
        favorite_product_ids = {fav['id'] for fav in get_favorite_products(user['id'])}
    return render_template(
        'boutique.html',
        products=products,
        categories=categories,
        cat=cat,
        q=q,
        sort=sort,
        favorite_product_ids=favorite_product_ids,
    )


@shop_bp.route('/api/products', endpoint='api_products')
def api_products():
    cat = request.args.get('cat', '').strip()
    q = request.args.get('q', '').strip()
    sort = request.args.get('sort', 'new')
    user = current_user()
    favorite_product_ids = set()
    if user:
        favorite_product_ids = {fav['id'] for fav in get_favorite_products(user['id'])}
    sql = 'SELECT p.*, c.name AS category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE 1=1'
    args = []
    if cat:
        sql += ' AND LOWER(COALESCE(c.name, p.category))=?'
        args.append(cat.lower())
    if q:
        sql += ' AND p.name LIKE ?'
        args.append(f'%{q}%')
    sql += {
        'price_asc': ' ORDER BY p.price_eur ASC',
        'price_desc': ' ORDER BY p.price_eur DESC',
        'new': ' ORDER BY p.id DESC',
    }.get(sort, ' ORDER BY p.id DESC')
    products = get_db().execute(sql, args).fetchall()
    products_list = []
    for p in products:
        image = p['image']
        if not image:
            image = ''
        products_list.append({
            'id': p['id'],
            'name': p['name'],
            'slug': p['slug'],
            'image': image,
            'image_url': product_image_url(image),
            'price_eur': p['price_eur'],
            'old_price_eur': p['old_price_eur'],
            'is_favorite': p['id'] in favorite_product_ids,
            'favorite_url': url_for('fav_toggle', pid=p['id']),
            'login_url': url_for('login', next=request.path),
        })
    return jsonify({'products': products_list, 'count': len(products_list)})


@shop_bp.route('/produit/<slug>', endpoint='product_detail')
def product_detail(slug):
    p = get_product_by_slug(slug)
    if not p:
        abort(404)

    gallery = get_product_gallery(p['id'])
    product_images = gallery or []
    if not product_images:
        image_value = p['image'] if p['image'] else ''
        if image_value:
            product_images = [img.strip() for img in image_value.split(',') if img.strip()]
        else:
            product_images = []

    colors = get_product_colors(p['id'])

    user = current_user()
    is_favorite = False
    if user:
        favorites = get_favorite_products(user['id'])
        is_favorite = any(fav['id'] == p['id'] for fav in favorites)

    return render_template(
        'product.html',
        p=p,
        product_images=product_images,
        colors=colors,
        is_favorite=is_favorite,
    )


@shop_bp.route('/cart/add/<int:pid>', methods=['POST'], endpoint='cart_add')
def cart_add(pid):
    qty = max(1, int(request.form.get('qty', 1)))
    cart = get_cart()
    cart[str(pid)] = cart.get(str(pid), 0) + qty
    session.modified = True
    flash('Ajouté au panier.', 'success')
    return redirect(request.referrer or url_for('boutique'))


@shop_bp.route('/cart/update/<int:pid>', methods=['POST'], endpoint='cart_update')
def cart_update(pid):
    try:
        qty = int(request.form.get('qty', 0))
    except Exception:
        qty = 0
    cart = get_cart()
    if qty <= 0:
        cart.pop(str(pid), None)
    else:
        cart[str(pid)] = qty
    session.modified = True
    # prepare JSON response for AJAX
    items, total = cart_items_and_total()
    settings = get_settings()
    shipping = get_effective_shipping_fee('', total=total, settings=settings)
    # compute item subtotal for pid
    db = get_db()
    row = db.execute('SELECT price_eur FROM products WHERE id=?', (pid,)).fetchone()
    item_subtotal = None
    if row:
        item_subtotal = (row['price_eur'] * qty) if qty > 0 else 0
    return jsonify(
        success=True,
        cart_count=sum(int(q) for q in cart.values()),
        subtotal=total,
        shipping=shipping,
        grand=total + shipping,
        item_subtotal=item_subtotal,
    )


@shop_bp.route('/cart/remove/<int:pid>', methods=['POST'], endpoint='cart_remove')
def cart_remove(pid):
    cart = get_cart()
    cart.pop(str(pid), None)
    session.modified = True
    items, total = cart_items_and_total()
    settings = get_settings()
    shipping = get_effective_shipping_fee('', total=total, settings=settings)
    return jsonify(
        success=True,
        cart_count=sum(int(q) for q in cart.values()),
        subtotal=total,
        shipping=shipping,
        grand=total + shipping,
    )


@shop_bp.route('/cart', endpoint='cart')
def cart():
    items, total = cart_items_and_total()
    settings = get_settings()
    shipping = get_effective_shipping_fee('', total=total, settings=settings)
    return render_template('cart.html', items=items, total=total, shipping=shipping)


@shop_bp.route('/checkout', methods=['GET', 'POST'], endpoint='checkout')
def checkout():
    items, total = cart_items_and_total()
    if not items:
        flash('Votre panier est vide.', 'info')
        return redirect(url_for('boutique'))

    user = current_user()
    settings = get_settings()
    default_shipping = get_effective_shipping_fee('', total=total, settings=settings)
    shipping_cities = get_shipping_cities()
    form_data = {}
    field_errors = {}

    if request.method == 'POST':
        f = request.form
        full_name = f.get('full_name', '').strip()
        phone = f.get('phone', '').strip()
        email = f.get('email', '').strip().lower()
        address = f.get('address', '').strip()
        entered_city = f.get('city', '').strip()
        entered_zip = f.get('zip', '').strip()
        country = f.get('country', '').strip()
        payment_method = (f.get('payment_method', 'Carte') or 'Carte').strip() or 'Carte'
        payment_method = normalize_payment_method_value(payment_method)
        form_data = {
            'full_name': full_name,
            'phone': phone,
            'email': email,
            'address': address,
            'city': entered_city,
            'zip': entered_zip,
            'country': country,
            'payment_method': payment_method,
        }
        field_errors, shipping, normalized_zip = validate_checkout_form(form_data, total, settings)
        if field_errors:
            grand = total + shipping if shipping is not None else total
            flash('Veuillez corriger les champs obligatoires.', 'error')
            return render_template(
                'checkout.html',
                items=items,
                total=total,
                shipping=shipping or 0,
                grand=grand,
                shipping_cities=shipping_cities,
                shipping_settings=settings,
                payment_methods=PAYMENT_METHOD_OPTIONS,
                form_data=form_data,
                field_errors=field_errors,
                user=user,
            )
        grand = total + shipping
        payment_status = get_payment_status_for_method(payment_method)
        create_checkout_order({
            'user_id': session.get('user_id'),
            'full_name': full_name,
            'phone': normalize_phone_value(phone) if phone else '',
            'email': email,
            'address': address,
            'city': entered_city,
            'zip': entered_zip,
            'country': country,
            'grand_total': grand,
            'shipping_fee': shipping,
            'payment_method': payment_method,
            'payment_status': payment_status,
            'items': items,
        })
        session['cart'] = {}
        flash('Commande confirmée. Merci !', 'success')
        if session.get('user_id'):
            if is_admin_user(user):
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('account'))
        return redirect(url_for('index'))

    if user:
        form_data = {
            'full_name': user.get('full_name') or '',
            'phone': user.get('phone') or '',
            'email': user.get('email') or '',
            'address': user.get('address') or '',
            'city': user.get('city') or '',
            'zip': user.get('zip') or user.get('postal_code') or '',
            'country': user.get('country') or 'Maroc',
            'payment_method': 'Carte',
        }
    else:
        form_data = {
            'country': 'Maroc',
            'payment_method': 'Carte',
        }

    shipping = default_shipping
    grand = total + shipping
    return render_template('checkout.html', items=items, total=total,
                           shipping=shipping, grand=grand,
                           shipping_cities=shipping_cities,
                           shipping_settings=settings,
                           payment_methods=PAYMENT_METHOD_OPTIONS,
                           form_data=form_data,
                           field_errors=field_errors,
                           user=user)
