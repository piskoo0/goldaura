from flask import session, render_template, url_for, request
from database.db import get_db
from models.contact import create_message
from models.favorites import get_favorites, toggle_favorite
from models.settings import get_shipping_city_by_name, get_shipping_fee, has_shipping_postal_codes_for_city, is_postal_code_valid_for_city
from utils.common import is_valid_moroccan_phone, normalize_postal_code
from services.email_service import get_smtp_settings, send_smtp_message
from services.invoice_service import generate_invoice_pdf_bytes, generate_invoice_token
from datetime import datetime
from app import get_settings, normalize_payment_method_value
import random
import string


def create_contact_message(name, email, message):
    return create_message(name, email, message)


def get_account_orders(user_id):
    return get_db().execute('SELECT * FROM orders WHERE user_id=? ORDER BY id DESC', (user_id,)).fetchall()


def get_favorite_products(user_id):
    return get_favorites(user_id)


def toggle_user_favorite(user_id, product_id):
    return toggle_favorite(user_id, product_id)


def _generate_tracking_number():
    return "GA" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


def _send_order_email(to_email, subject, body, html=None, attachments=None):
    try:
        settings = get_settings()
        if not settings:
            return False
        cfg = get_smtp_settings(get_settings)
        if not cfg.get("host") or not cfg.get("user") or not cfg.get("password"):
            return False
        send_smtp_message(cfg, to_email, subject, body, html=html, attachments=attachments)
        return True
    except Exception:
        return False


def create_checkout_order(payload):
    db = get_db()
    payload['payment_method'] = normalize_payment_method_value(payload.get('payment_method'))
    tracking_number = _generate_tracking_number()
    cur = db.execute(
        '''INSERT INTO orders(user_id,full_name,phone,email,address,city,zip,country,total_eur,shipping_fee_eur,payment_method,payment_status,status,tracking_number,estimated_delivery,last_status_update)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
        (
            payload.get('user_id'),
            payload.get('full_name'),
            payload.get('phone'),
            payload.get('email'),
            payload.get('address'),
            payload.get('city'),
            payload.get('zip'),
            payload.get('country'),
            payload.get('grand_total'),
            payload.get('shipping_fee'),
            payload.get('payment_method'),
            payload.get('payment_status'),
            'pending',
            tracking_number,
            payload.get('estimated_delivery') or '',
            datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        ),
    )
    oid = cur.lastrowid
    for item in payload.get('items', []):
        db.execute(
            '''INSERT INTO order_items(order_id,product_id,product_name,unit_price_eur,quantity)
               VALUES (?,?,?,?,?)''',
            (oid, item['product']['id'], item['product']['name'], item['product']['price_eur'], item['qty']),
        )
        # Decrement stock if enabled
        try:
            settings = get_settings()
            if settings.get('product_stock_management'):
                pid = item['product']['id']
                cur_stock = db.execute('SELECT stock FROM products WHERE id=?', (pid,)).fetchone()
                if cur_stock and cur_stock['stock'] is not None:
                    new_stock = max(0, int(cur_stock['stock']) - int(item['qty']))
                    db.execute('UPDATE products SET stock=? WHERE id=?', (new_stock, pid))
                    # low stock notification
                    low_threshold = 5
                    if settings.get('notification_low_stock') and new_stock <= low_threshold:
                        try:
                            cfg = get_smtp_settings(get_settings)
                            admin_email = settings.get('smtp_shop_email')
                            subject = '⚠️ Alerte stock faible - GOLD Aura'
                            order_link = ''
                            try:
                                order_link = url_for('admin_products', _external=True)
                            except Exception:
                                order_link = request.host_url if hasattr(request, 'host_url') else ''
                            html = f"""
                            <html><body>
                              <h2>GOLD Aura — Alerte stock faible</h2>
                              <p>Le produit <strong>{item['product']['name']}</strong> (ID {pid}) a atteint un stock faible: <strong>{new_stock}</strong>.</p>
                              <p><a href=\"{order_link}\">Voir le catalogue</a></p>
                            </body></html>
                            """
                            send_smtp_message(cfg, admin_email, subject, f"Stock faible pour {item['product']['name']}: {new_stock}", html=html)
                        except Exception:
                            pass
        except Exception:
            pass
    db.commit()
    # send new order notification
    try:
        settings = get_settings()
        if settings.get('notification_new_order'):
            cfg = get_smtp_settings(get_settings)
            admin_email = settings.get('smtp_shop_email')
            subject = '🛍️ Nouvelle commande - Gold Aura'
            order_link = ''
            try:
                order_link = url_for('admin_order_view', oid=oid, _external=True)
            except Exception:
                order_link = request.host_url if hasattr(request, 'host_url') else ''
            html_items = ''.join([f"<li>{it['product']['name']} x {it['qty']} — {it['product']['price_eur']/100:.2f}</li>" for it in payload.get('items', [])])
            html = f"""
            <html><body>
              <div style=\"font-family:Arial,Helvetica,sans-serif;max-width:600px;margin:0 auto;\">
                <img src=\"{request.host_url.rstrip('/')}/static/img/logo-goldaura.png\" alt=\"GOLD Aura\" style=\"height:48px;\" />
                <h2>🛍️ Nouvelle commande</h2>
                <p>Numéro : <strong>#{oid}</strong></p>
                <p>Client : <strong>{payload.get('full_name') or payload.get('email')}</strong></p>
                <p>Montant : <strong>{(payload.get('grand_total') or 0):.2f}</strong></p>
                <p>Date : <strong>{datetime.now().strftime('%d/%m/%Y')}</strong></p>
                <p>Articles :</p>
                <ul>{html_items}</ul>
                <p><a href=\"{order_link}\" style=\"display:inline-block;padding:10px 14px;background:#d4af37;color:#000;text-decoration:none;border-radius:4px;\">Voir la commande</a></p>
              </div>
            </body></html>
            """
            send_smtp_message(cfg, admin_email, subject, f"Nouvelle commande #{oid} - {(payload.get('grand_total') or 0):.2f}", html=html)
    except Exception:
        pass

    if payload.get('email'):
        try:
            db_order = db.execute('SELECT * FROM orders WHERE id=?', (oid,)).fetchone()
            db_items = db.execute('SELECT * FROM order_items WHERE order_id=?', (oid,)).fetchall()
            invoice_link = None
            pdf_io = None
            try:
                pdf_io = generate_invoice_pdf_bytes(db_order, db_items)
                invoice_token = generate_invoice_token(order_id=oid, email=db_order['email'] if 'email' in db_order.keys() else None, user_id=db_order['user_id'] if 'user_id' in db_order.keys() else None)
                if invoice_token:
                    invoice_link = url_for('download_invoice_token', token=invoice_token, _external=True)
                elif payload.get('user_id'):
                    invoice_link = url_for('account_order_invoice', oid=oid, _external=True)
            except Exception:
                invoice_link = url_for('account_order_invoice', oid=oid, _external=True) if payload.get('user_id') else None

            html = render_template(
                'email/order_confirmation.html',
                order=db_order,
                items=db_items,
                user_logged_in=bool(payload.get('user_id')),
                invoice_link=invoice_link,
            )

            attachments = []
            if pdf_io is not None:
                pdf_io.seek(0)
                attachments.append({
                    'filename': f'invoice-{oid}.pdf',
                    'content': pdf_io.read(),
                    'maintype': 'application',
                    'subtype': 'pdf',
                })

            _send_order_email(
                payload['email'],
                'Confirmation de votre commande GOLD Aura',
                f"Bonjour,\n\nVotre commande #{oid} a bien été enregistrée.\nSuivi : {tracking_number}",
                html,
                attachments=attachments if attachments else None,
            )
        except Exception:
            fallback_link = None
            try:
                if payload.get('user_id'):
                    fallback_link = url_for('account_order_invoice', oid=oid, _external=True)
                elif db_order and ('email' in db_order.keys() and db_order['email']):
                    fallback_link = url_for('download_invoice_token', token=generate_invoice_token(order_id=oid, email=db_order['email'], user_id=db_order['user_id'] if 'user_id' in db_order.keys() else None), _external=True)
            except Exception:
                fallback_link = None
            html = f"<html><body><h2>Confirmation de commande</h2><p>Bonjour,</p><p>Votre commande <strong>#{oid}</strong> a bien été enregistrée.</p><p>Numéro de suivi : <strong>{tracking_number}</strong></p>"
            if fallback_link:
                html += f"<p><a href=\"{fallback_link}\" style=\"display:inline-block;padding:10px 14px;background:#d4af37;color:#000;text-decoration:none;border-radius:4px;\">Télécharger la facture</a></p>"
            html += "<p>Merci pour votre confiance.</p></body></html>"
            _send_order_email(
                payload['email'],
                'Confirmation de votre commande GOLD Aura',
                f"Bonjour,\n\nVotre commande #{oid} a bien été enregistrée. Nous vous tiendrons informé de son évolution.\n\nSuivi : {tracking_number}",
                html,
            )

    return oid


def record_order_status_history(order_id, new_status, new_payment_status, changed_by=None, notes=None):
    db = get_db()
    db.execute(
        "INSERT INTO order_status_history(order_id, status, payment_status, changed_at, changed_by, notes) VALUES (?, ?, ?, ?, ?, ?)",
        (order_id, new_status, new_payment_status, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), changed_by, notes),
    )
    db.commit()
    return True


def update_order_status(order_id, new_status, new_payment_status, changed_by=None, notes=None):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
    if not order:
        return None
    tracking_number = order['tracking_number'] or _generate_tracking_number()
    if not order['tracking_number']:
        db.execute("UPDATE orders SET tracking_number=? WHERE id=?", (tracking_number, order_id))
    db.execute(
        "UPDATE orders SET status=?, payment_status=?, status_updated_at=?, last_status_update=?, tracking_number=? WHERE id=?",
        (new_status, new_payment_status, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), datetime.now().strftime('%Y-%m-%d %H:%M:%S'), tracking_number, order_id),
    )
    db.commit()
    record_order_status_history(order_id, new_status, new_payment_status, changed_by=changed_by, notes=notes)
    try:
        if order['email']:
            try:
                html = render_template('email/order_status_update.html', order=order, tracking_number=tracking_number, new_status=new_status)
                _send_order_email(
                    order['email'],
                    f'Mise à jour de votre commande #{order_id}',
                    f"Bonjour,\n\nVotre commande #{order_id} a été mise à jour au statut : {new_status}.\n\nSuivi : {tracking_number}",
                    html,
                )
            except Exception:
                _send_order_email(
                    order['email'],
                    f'Mise à jour de votre commande #{order_id}',
                    f"Bonjour,\n\nVotre commande #{order_id} a été mise à jour au statut : {new_status}.\n\nSuivi : {tracking_number}",
                    f"<html><body><h2>Mise à jour de commande</h2><p>Bonjour,</p><p>Votre commande <strong>#{order_id}</strong> est maintenant au statut <strong>{new_status}</strong>.</p><p>Numéro de suivi : <strong>{tracking_number}</strong></p></body></html>",
                )
    except Exception:
        pass
    return True


def validate_checkout_form(form_data, total, settings):
    from app import get_effective_shipping_fee
    errors = {}
    normalized_zip = normalize_postal_code(form_data.get('zip', ''))
    if not form_data.get('full_name', '').strip():
        errors['full_name'] = 'Le nom complet est requis.'
    if not form_data.get('phone', '').strip():
        errors['phone'] = 'Le numéro de téléphone est requis.'
    elif not is_valid_moroccan_phone(form_data.get('phone', '')):
        errors['phone'] = 'Numéro de téléphone marocain invalide.'
    if not form_data.get('email', '').strip():
        errors['email'] = 'L\'email est requis.'
    elif '@' not in form_data['email'] or '.' not in form_data['email']:
        errors['email'] = 'Adresse email invalide.'
    if not form_data.get('address', '').strip():
        errors['address'] = 'L\'adresse est requise.'
    if not form_data.get('city', '').strip():
        errors['city'] = 'La ville est requise.'
    if not normalized_zip:
        errors['zip'] = 'Le code postal doit contenir exactement 5 chiffres.'
    if not form_data.get('country', '').strip():
        errors['country'] = 'Le pays est requis.'
    if errors:
        return errors, None, None
    city = form_data.get('city', '').strip()
    matched_city = get_shipping_city_by_name(city)
    if normalized_zip and matched_city and has_shipping_postal_codes_for_city(matched_city['id']) and not is_postal_code_valid_for_city(matched_city['id'], normalized_zip):
        errors['zip'] = 'Le code postal ne correspond pas à la ville sélectionnée.'
        return errors, None, None
    shipping = get_effective_shipping_fee(city, total=total, settings=settings)
    return {}, shipping, normalized_zip
