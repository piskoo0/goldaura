import sqlite3
from datetime import datetime, timedelta
from flask import render_template, request, redirect, url_for, session, flash, abort
from itsdangerous import BadSignature, SignatureExpired
from . import auth_bp
from app import (
    current_user,
    get_serializer,
    get_safe_redirect_target,
    send_password_reset_email,
)
from app import get_settings
from models.user import get_user_by_email, get_user_by_username, get_user
import services.auth_service as auth_service
import re
from database.db import get_db
from services.admin_helpers import record_audit, send_monitoring_notification
from utils.common import is_valid_moroccan_phone, normalize_phone_value


@auth_bp.route('/login', methods=['GET', 'POST'], endpoint='login')
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        pw = request.form.get('password', '')
        if not username or not pw:
            flash("Nom d'utilisateur et mot de passe sont requis.", 'warning')
            return render_template('auth.html', mode='login', email=username)

        result = auth_service.authenticate_user(username, pw)
        
        # Handle successful authentication
        if result.get('status') == 'success':
            user = result.get('user')
            try:
                record_audit(actor=user, action='login', entity_type='authentication', entity_id=user.get('id'), new_value={'username': user.get('username')}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path, severity='info')
            except Exception:
                pass
            flash('Connecté.', 'success')
            return redirect(get_safe_redirect_target(user, request.args.get('next')))
        
        # Handle account inactive
        if result.get('status') == 'account_inactive':
            flash(result.get('message'), 'danger')
            return render_template('auth.html', mode='login', email=username)
        
        # Handle account locked (future feature)
        if result.get('status') == 'account_locked':
            flash(result.get('message'), 'danger')
            return render_template('auth.html', mode='login', email=username)
        
        # Handle invalid credentials (username or password incorrect)
        if result.get('status') == 'invalid_credentials':
            try:
                record_audit(actor=None, action='failed_login', entity_type='authentication', entity_id=username or None, old_value=None, new_value={'username': username}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path, severity='warning')
            except Exception:
                pass
            try:
                subject = f"GOLD Aura - échec de connexion pour {username or 'utilisateur inconnu'}"
                body = (
                    f"Une tentative de connexion a échoué.\n\n"
                    f"Nom d'utilisateur: {username}\n"
                    f"IP: {request.remote_addr}\n"
                    f"URL: {request.url}\n"
                    f"User-Agent: {request.headers.get('User-Agent')}\n"
                )
                send_monitoring_notification('login_failure', subject, body, severity='warning')
                db = get_db()
                recent_failures = db.execute(
                    "SELECT COUNT(*) AS c FROM audit_logs WHERE action='failed_login' AND ip_address=? AND created_at >= datetime('now','-1 hour')",
                    (request.remote_addr,),
                ).fetchone()['c']
                if recent_failures >= 5:
                    send_monitoring_notification(
                        'security_alert',
                        "GOLD Aura - Plusieurs échecs de connexion détectés",
                        (
                            f"{recent_failures} tentatives de connexion ont échoué depuis l'IP {request.remote_addr} dans la dernière heure.\n"
                            f"Nom d'utilisateur ciblé: {username}\n"
                            f"URL: {request.url}\n"
                        ),
                        severity='critical',
                    )
            except Exception:
                pass
            flash(result.get('message'), 'danger')
            return render_template('auth.html', mode='login', email=username)
        
        # Fallback for unknown status
        flash('Erreur lors de la connexion.', 'danger')
        return render_template('auth.html', mode='login', email=username)
    
    email = request.args.get('email', '')
    return render_template('auth.html', mode='login', email=email)


# Email verification endpoints removed: resend-verification, verify-email, verify-email-pending


@auth_bp.route('/forgot-password', methods=['GET', 'POST'], endpoint='forgot_password')
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        if not email:
            flash('Veuillez saisir votre email.', 'error')
            return render_template('auth.html', mode='forgot')
        user = get_user_by_email(email)
        if not user:
            try:
                record_audit(actor=None, action='password_reset_requested', entity_type='authentication', entity_id=None, new_value={'email': email}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path, severity='info')
            except Exception:
                pass
            flash('Si un compte existe, un lien de réinitialisation a été envoyé à votre email.', 'success')
            return redirect(url_for('login'))
        token = get_serializer().dumps({'user_id': user['id']})
        auth_service.request_password_reset(user, token)
        reset_url = url_for('reset_password', token=token, _external=True)
        sent, error = send_password_reset_email(email, reset_url, get_settings)
        if sent:
            flash('Si un compte existe, un lien de réinitialisation a été envoyé à votre email.', 'success')
            return redirect(url_for('login'))
        flash(f'Impossible d\'envoyer l\'email de réinitialisation : {error}', 'error')
    return render_template('auth.html', mode='forgot')


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'], endpoint='reset_password')
def reset_password(token):
    try:
        payload = get_serializer().loads(token, max_age=3600)
        user_id = payload.get('user_id')
    except SignatureExpired:
        flash('Le lien a expiré. Veuillez demander une nouvelle réinitialisation.', 'error')
        return redirect(url_for('forgot_password'))
    except BadSignature:
        flash('Lien de réinitialisation invalide.', 'error')
        return redirect(url_for('forgot_password'))

    user = get_user(user_id)
    if not auth_service.is_password_reset_token_valid(user, token):
        flash('Lien de réinitialisation invalide, expiré ou déjà utilisé.', 'error')
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        if not password or len(password) < 8:
            flash('Le mot de passe doit contenir au moins 8 caractères, une majuscule, une minuscule, un chiffre et un caractère spécial.', 'error')
            return render_template('auth.html', mode='reset')
        if password != confirm:
            flash('Les mots de passe ne correspondent pas.', 'error')
            return render_template('auth.html', mode='reset')
        auth_service.reset_password(user_id, password)
        try:
            record_audit(actor={'id': user_id, 'username': user.get('username')}, action='password_reset', entity_type='user', entity_id=user_id, old_value=None, new_value={'password_changed': True}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path, severity='info')
        except Exception:
            pass
        flash('Mot de passe réinitialisé. Connectez-vous avec votre nouveau mot de passe.', 'success')
        return redirect(url_for('login'))
    return render_template('auth.html', mode='reset')


@auth_bp.route('/register', methods=['GET', 'POST'], endpoint='register')
def register():
    if request.method == 'POST':
        print('[auth.register] POST received')
        try:
            print('[auth.register] form keys:', list(request.form.keys()))
            print('[auth.register] username/email provided:', request.form.get('username'), request.form.get('email'))
        except Exception:
            pass
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').lower().strip()
        pw = request.form.get('password', '')
        name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        form_context = {
            'username': username,
            'full_name': name,
            'email': email,
            'phone': phone,
        }
        if not username:
            flash('Nom d\'utilisateur requis.', 'error')
            return render_template('auth.html', mode='register', **form_context)
        print('[auth.register] username non-empty OK')
        if get_user_by_email(email):
            print('[auth.register] email already exists:', email)
            flash('Cet email est déjà utilisé.', 'error')
            return render_template('auth.html', mode='register', **form_context)
        print('[auth.register] email not in use')
        if get_user_by_username(username):
            print('[auth.register] username already exists:', username)
            flash('Ce nom d\'utilisateur est déjà utilisé.', 'error')
            return render_template('auth.html', mode='register', **form_context)
        print('[auth.register] username not in use')
        if auth_service.is_disposable_email(email):
            print('[auth.register] disposable email detected:', email)
            flash('Veuillez utiliser une adresse email non temporaire.', 'error')
            return render_template('auth.html', mode='register', **form_context)
        print('[auth.register] email not disposable')
        if phone and not is_valid_moroccan_phone(phone):
            flash('Numéro de téléphone marocain invalide.', 'error')
            return render_template('auth.html', mode='register', **form_context)
        phone_e164 = normalize_phone_value(phone) if phone else ''
        is_strong, password_error = auth_service.validate_password(pw)
        if not is_strong:
            print('[auth.register] password validation failed:', password_error)
            flash(password_error, 'error')
            return render_template('auth.html', mode='register', **form_context)
        print('[auth.register] password strength OK')
        compromised = False
        try:
            compromised = auth_service.is_password_compromised(pw)
        except Exception as exc:
            print('[auth.register] password compromised check exception:', type(exc).__name__, exc)
            compromised = False
        print('[auth.register] password compromised result=', compromised)
        if compromised:
            print('[auth.register] password compromised check true')
            flash('Ce mot de passe a déjà été compromis. Veuillez en choisir un autre.', 'error')
            return render_template('auth.html', mode='register', **form_context)
        print('[auth.register] password not compromised')
        try:
            user_id = auth_service.register_user(username, email, pw, name, phone_e164, is_verified=True)
            # Auto-login new user
            session['user_id'] = user_id
            try:
                record_audit(actor={'id': user_id, 'username': username}, action='create_user', entity_type='user', entity_id=user_id, new_value={'username': username, 'email': email}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path, severity='info')
            except Exception:
                pass
            if request.args.get('newsletter') == '1':
                try:
                    auth_service.subscribe_newsletter(email)
                except sqlite3.Error:
                    pass
            flash('Connecté. Votre compte a été créé.', 'success')
            return redirect(url_for('account'))
        except sqlite3.IntegrityError:
            flash("Ce nom d'utilisateur ou cet email existe déjà.", 'error')
        except Exception:
            flash('Erreur lors de la création du compte. Voir les logs du serveur.', 'danger')
    email = request.args.get('email', '')
    return render_template('auth.html', mode='register', email=email)


# /verify-email removed


@auth_bp.route('/logout', endpoint='logout')
def logout():
    user = current_user()
    try:
        if user:
            record_audit(
                actor=user,
                action='logout',
                entity_type='authentication',
                entity_id=user.get('id'),
                new_value={'username': user.get('username')},
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                request_url=request.path,
                severity='info',
            )
    except Exception:
        pass
    session.clear()
    return redirect(url_for('auth.login'))


# verify_email_pending removed
