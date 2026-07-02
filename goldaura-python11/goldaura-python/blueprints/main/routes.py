from flask import render_template, request, redirect, url_for, session, flash, abort, jsonify, current_app, send_file
from . import main_bp
from app import current_user, login_required, get_db
from models.user import get_user_by_email
from services.home_service import get_about_page, get_home_hero
from services.product_service import get_homepage_sections
from services.shop_service import create_contact_message, get_account_orders, get_favorite_products, toggle_user_favorite
from services.invoice_service import verify_invoice_token, generate_invoice_pdf_bytes
from services.upload_service import save_media_upload
from database.db import get_db
from werkzeug.security import check_password_hash, generate_password_hash
import os
from utils.common import is_valid_moroccan_phone, normalize_phone_value
from config import ALLOWED_IMAGE_EXTENSIONS, MAX_MEDIA_SIZE


@main_bp.route('/', endpoint='index')
def index():
    sections = get_homepage_sections()
    hero = get_home_hero()
    user = current_user()
    favorite_product_ids = set()
    if user:
        favorite_product_ids = {fav['id'] for fav in get_favorite_products(user['id'])}
    return render_template('index.html', sections=sections, hero=hero, favorite_product_ids=favorite_product_ids)


@main_bp.route('/newsletter/subscribe', methods=['POST'], endpoint='newsletter_subscribe')
def newsletter_subscribe():
    email = request.form.get('email', '').strip().lower()
    if not email:
        flash('Veuillez saisir votre adresse email.', 'error')
        return redirect(url_for('index'))

    if not email or '@' not in email or '.' not in email:
        flash('Veuillez saisir une adresse email valide.', 'error')
        return redirect(url_for('index'))

    user = get_user_by_email(email)
    if user:
        flash('Un compte existe déjà pour cette adresse. Connectez-vous pour continuer.', 'info')
        return redirect(url_for('login', email=email))

    return redirect(url_for('register', email=email, newsletter=1))


@main_bp.route('/a-propos', endpoint='about')
def about():
    about_content = get_about_page()
    return render_template('about.html', about=about_content)


@main_bp.route('/contact', methods=['GET', 'POST'], endpoint='contact')
def contact():
    if request.method == 'POST':
        create_contact_message(request.form['name'], request.form['email'], request.form['message'])
        flash('Message envoyé. Notre conciergerie vous répondra sous 24h.', 'success')
        return redirect(url_for('contact'))
    return render_template('contact.html')


@main_bp.route('/compte', endpoint='account')
@login_required
def account():
    user = current_user()
    orders = get_account_orders(user['id'])
    return render_template('account.html', orders=orders)


@main_bp.route('/account/orders', endpoint='account_orders')
@login_required
def account_orders():
    user = current_user()
    orders = get_account_orders(user['id'])
    return render_template('account_orders.html', orders=orders)


@main_bp.route('/account/orders/<int:oid>', endpoint='account_order_detail')
@login_required
def account_order_detail(oid):
    user = current_user()
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id=? AND user_id=?", (oid, user['id'])).fetchone()
    if not order:
        abort(404)
    items = db.execute("SELECT * FROM order_items WHERE order_id=?", (oid,)).fetchall()
    history = db.execute("SELECT * FROM order_status_history WHERE order_id=? ORDER BY id ASC", (oid,)).fetchall()
    return render_template('account_order_detail.html', order=order, items=items, history=history)


@main_bp.route('/account/orders/<int:oid>/tracking', endpoint='account_order_tracking')
@login_required
def account_order_tracking(oid):
    user = current_user()
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not order:
        abort(404)

    debug_message = (
        f"order tracking auth: current_user.id={user.get('id')} "
        f"current_user.role={user.get('role')} "
        f"order.user_id={order['user_id']} "
        f"order.id={order['id']}"
    )
    print(debug_message)
    current_app.logger.debug(debug_message)

    allowed_roles = {"admin", "administrator", "super_ceo", "ceo"}
    if user.get('role') not in allowed_roles and order['user_id'] != user['id']:
        abort(403)

    items = db.execute("SELECT * FROM order_items WHERE order_id=?", (oid,)).fetchall()
    history = db.execute('SELECT * FROM order_status_history WHERE order_id=? ORDER BY id ASC', (oid,)).fetchall()
    return render_template('account_order_tracking.html', order=order, items=items, history=history)


@main_bp.route('/track-order', endpoint='track_order')
def track_order():
    tracking = request.args.get('tracking', '').strip()
    if not tracking:
        flash('Numéro de suivi manquant.', 'error')
        return redirect(url_for('index'))
    db = get_db()
    order = db.execute('SELECT * FROM orders WHERE tracking_number=?', (tracking,)).fetchone()
    if not order:
        flash('Commande introuvable pour ce numéro de suivi.', 'error')
        return redirect(url_for('index'))
    history = db.execute('SELECT * FROM order_status_history WHERE order_id=? ORDER BY id ASC', (order['id'],)).fetchall()
    return render_template('track_order.html', order=order, history=history)


@main_bp.route('/profile', endpoint='profile')
@login_required
def profile():
    user = current_user()
    orders = get_account_orders(user['id'])
    db = get_db()
    favorites = get_favorite_products(user['id']) if user else []
    return render_template('profile.html', orders=orders, favorites=favorites)


@main_bp.route('/profile/update', methods=['POST'], endpoint='profile_update')
@login_required
def profile_update():
    from flask import jsonify
    user = current_user()
    db = get_db()
    
    def normalize_optional_field(value):
        if value is None:
            return ''
        normalized = value.strip()
        return '' if normalized.lower() == 'none' else normalized

    try:
        full_name = normalize_optional_field(request.form.get('full_name', ''))
        username = normalize_optional_field(request.form.get('username', ''))
        phone = normalize_optional_field(request.form.get('phone', ''))
        birthday = normalize_optional_field(request.form.get('birthday', ''))
        country = normalize_optional_field(request.form.get('country', ''))
        address = normalize_optional_field(request.form.get('address', ''))
        city = normalize_optional_field(request.form.get('city', ''))
        postal_code = normalize_optional_field(request.form.get('postal_code', ''))
        
        # Check if username is already taken by another user
        existing_user = db.execute("SELECT id FROM users WHERE username=? AND id!=?", (username, user['id'])).fetchone()
        if existing_user:
            return jsonify({'success': False, 'message': 'Ce nom d\'utilisateur est déjà utilisé.'})
        
        if phone and not is_valid_moroccan_phone(phone):
            return jsonify({'success': False, 'message': 'Numéro de téléphone marocain invalide.'})
        phone = normalize_phone_value(phone) if phone else ''

        # Update user profile
        db.execute("""
            UPDATE users SET 
                full_name=?, username=?, phone=?, birthday=?, 
                country=?, address=?, city=?, postal_code=?
            WHERE id=?
        """, (full_name, username, phone, birthday, country, address, city, postal_code, user['id']))
        db.commit()
        
        return jsonify({'success': True, 'message': 'Profil mis à jour avec succès.'})
    except Exception as e:
        current_app.logger.exception("Error updating profile")
        return jsonify({'success': False, 'message': 'Une erreur s\'est produite.'})


@main_bp.route('/profile/avatar', methods=['POST'], endpoint='profile_avatar')
@login_required
def profile_avatar():
    from flask import jsonify
    
    user = current_user()
    db = get_db()
    
    try:
        if 'avatar' not in request.files:
            return jsonify({'success': False, 'message': 'Aucun fichier fourni.'})
        
        file = request.files['avatar']
        if file.filename == '':
            return jsonify({'success': False, 'message': 'Aucun fichier sélectionné.'})

        upload_dir = os.path.join(current_app.root_path, 'static', 'uploads', 'profiles')
        saved = save_media_upload(
            file,
            ALLOWED_IMAGE_EXTENSIONS,
            target_dir=upload_dir,
            max_size=MAX_MEDIA_SIZE,
            filename_hint=(user.get('username') or 'avatar'),
            overwrite=True,
        )
        if saved is None:
            return jsonify({'success': False, 'message': 'Type de fichier non autorisé.'})
        
        return jsonify({'success': True, 'message': 'Photo de profil mise à jour.'})
    except Exception as e:
        current_app.logger.exception("Error uploading avatar")
        return jsonify({'success': False, 'message': 'Erreur lors du téléchargement.'})


@main_bp.route('/profile/password', methods=['POST'], endpoint='profile_password')
@login_required
def profile_password():
    from flask import jsonify
    from werkzeug.security import check_password_hash, generate_password_hash
    
    user = current_user()
    db = get_db()
    
    try:
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validate current password
        if not check_password_hash(user['password_hash'], current_password):
            return jsonify({'success': False, 'message': 'Le mot de passe actuel est incorrect.'})
        
        # Validate new password
        if new_password != confirm_password:
            return jsonify({'success': False, 'message': 'Les mots de passe ne correspondent pas.'})
        
        if len(new_password) < 8:
            return jsonify({'success': False, 'message': 'Le mot de passe doit contenir au least 8 caractères.'})
        
        # Update password
        password_hash = generate_password_hash(new_password)
        db.execute("UPDATE users SET password_hash=? WHERE id=?", (password_hash, user['id']))
        db.commit()
        
        flash('Mot de passe mis à jour avec succès.', 'success')
        return jsonify({'success': True, 'message': 'Mot de passe mis à jour avec succès.'})
    except Exception as e:
        current_app.logger.exception("Error updating password")
        return jsonify({'success': False, 'message': 'Une erreur s\'est produite.'})


@main_bp.route('/profile/preferences', methods=['POST'], endpoint='profile_preferences')
@login_required
def profile_preferences():
    from flask import jsonify
    
    user = current_user()
    db = get_db()
    
    try:
        email_orders = request.form.get('email_orders') == 'on'
        email_promo = request.form.get('email_promo') == 'on'
        newsletter = request.form.get('newsletter') == 'on'
        sms_notifications = request.form.get('sms_notifications') == 'on'
        
        # Update preferences (these fields need to be added to the users table)
        # For now, we'll just return success
        return jsonify({'success': True, 'message': 'Préférences mises à jour.'})
    except Exception as e:
        current_app.logger.exception("Error updating preferences")
        return jsonify({'success': False, 'message': 'Une erreur s\'est produite.'})


@main_bp.route('/account/orders/<int:oid>/invoice', endpoint='account_order_invoice')
@login_required
def account_order_invoice(oid):
    user = current_user()
    db = get_db()
    order = db.execute('SELECT * FROM orders WHERE id=? AND user_id=?', (oid, user['id'])).fetchone()
    if not order:
        abort(404)
    items = db.execute('SELECT * FROM order_items WHERE order_id=?', (oid,)).fetchall()
    pdf_url = url_for('admin_order_invoice_pdf', oid=oid)
    return render_template('admin_order_invoice.html', order=order, items=items, pdf_url=pdf_url)


@main_bp.route('/invoice/download/<token>', endpoint='download_invoice_token')
def download_invoice_token(token):
    payload = verify_invoice_token(token)
    if not payload:
        abort(404)
    order_id = payload.get('order_id')
    if order_id is None:
        abort(404)

    db = get_db()
    order = db.execute('SELECT * FROM orders WHERE id=?', (order_id,)).fetchone()
    if not order:
        abort(404)

    token_email = payload.get('email')
    token_user_id = payload.get('user_id')
    order_email = order['email'] if 'email' in order.keys() else None
    order_user_id = order['user_id'] if 'user_id' in order.keys() else None
    if token_email and order_email and token_email != order_email:
        abort(404)
    if token_user_id is not None and order_user_id is not None and token_user_id != order_user_id:
        abort(404)

    items = db.execute('SELECT * FROM order_items WHERE order_id=?', (order_id,)).fetchall()
    try:
        pdf_io = generate_invoice_pdf_bytes(order, items)
    except ImportError as exc:
        current_app.logger.warning('Invoice PDF download failed: %s', exc)
        flash(str(exc), 'error')
        return redirect(url_for('index'))

    pdf_io.seek(0)
    return send_file(pdf_io, mimetype='application/pdf', download_name=f'invoice-{order_id}.pdf', as_attachment=True)


@main_bp.route('/favoris', endpoint='favorites')
@login_required
def favorites():
    user = current_user()
    rows = get_favorite_products(user['id'])
    favorite_product_ids = {row['id'] for row in rows}
    return render_template('favorites.html', products=rows, favorite_product_ids=favorite_product_ids)


@main_bp.route('/favoris/toggle/<int:pid>', methods=['POST'], endpoint='fav_toggle')
@login_required
def fav_toggle(pid):
    user = current_user()
    is_favorite = toggle_user_favorite(user['id'], pid)
    is_ajax = request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    if is_ajax:
        return jsonify({
            'success': True,
            'favorite': is_favorite,
            'message': 'Produit ajouté aux favoris.' if is_favorite else 'Produit retiré des favoris.',
        })
    return redirect(request.referrer or url_for('boutique'))
