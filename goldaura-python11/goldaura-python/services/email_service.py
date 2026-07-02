import os
import smtplib
import ssl
from email.message import EmailMessage
from datetime import datetime, timedelta

from config import APP_DIR
import traceback


def get_smtp_settings(get_settings_fn):
    settings = get_settings_fn()
    smtp_port = _coerce_int(settings.get("smtp_port", ""), 587)
    host = settings.get("smtp_host", "") or os.environ.get("SMTP_HOST", "")
    user = settings.get("smtp_username", "") or os.environ.get("SMTP_USER", "")
    password = settings.get("smtp_password", "") or os.environ.get("SMTP_PASS", "")
    from_email = settings.get("smtp_shop_email", "") or os.environ.get("MAIL_FROM", os.environ.get("SMTP_USER", "no-reply@goldaura.local"))
    sender_name = settings.get("smtp_sender", "") or "GOLD Aura"
    return {
        "host": host,
        "port": smtp_port,
        "user": user,
        "password": password,
        "use_ssl": os.environ.get("SMTP_USE_SSL", "0").lower() in ("1", "true", "yes") or smtp_port == 465,
        "starttls": os.environ.get("SMTP_STARTTLS", "1").lower() in ("1", "true", "yes") and smtp_port != 465,
        "from_email": from_email,
        "from_name": sender_name,
    }


def send_password_reset_email(to_email, reset_url, get_settings_fn):
    print("[email_service] send_password_reset_email called for:", to_email)
    cfg = get_smtp_settings(get_settings_fn)
    # Print SMTP configuration being used
    try:
        print("[email_service] SMTP config:")
        print(f"  host: {cfg.get('host')}")
        print(f"  port: {cfg.get('port')}")
        print(f"  user: {cfg.get('user')}")
        print(f"  from_email: {cfg.get('from_email')}")
        print(f"  use_ssl: {cfg.get('use_ssl')}")
        print(f"  starttls: {cfg.get('starttls')}")
    except Exception:
        print("[email_service] Failed to print SMTP config:")
        print(traceback.format_exc())

    if not cfg.get("host") or not cfg.get("user") or not cfg.get("password"):
        msg = "SMTP non configuré."
        print(f"[email_service] {msg}")
        return False, msg

    cfg = {
        **cfg,
        "from_email": cfg.get("from_email") or cfg["user"],
        "from_name": "GOLD Aura",
    }
    body = f"""Bonjour,\n\nUn lien de réinitialisation de votre mot de passe a été demandé.\nCliquez ici pour réinitialiser votre mot de passe :\n\n{reset_url}\n\nSi vous n'avez pas demandé cette réinitialisation, ignorez ce message.\n"""
    print("[email_service] Rendering verification/reset email body and sending via SMTP...")
    try:
        print("[email_service] Email body preview:\n" + (body[:1000] + '...' if len(body) > 1000 else body))
    except Exception:
        print("[email_service] Could not print body preview:\n", traceback.format_exc())
    success, error = send_smtp_message(cfg, to_email, "Réinitialisation de votre mot de passe", body)
    if not success:
        print("[email_service] send_smtp_message returned error:", error)
    else:
        print("[email_service] send_smtp_message succeeded for", to_email)
    return success, error


def send_smtp_message(cfg, to_email, subject, body, html=None, attachments=None):
    """
    Send an email using provided SMTP config.
    - body: plain text body
    - html: optional HTML body (string)
    - attachments: optional list of dicts with keys filename, content, maintype, subtype
    Returns (success:bool, error_message_or_None)
    """
    if not cfg.get("host") or not cfg.get("user") or not cfg.get("password"):
        return False, "SMTP non configuré."
    from_address = cfg.get("from_email") or cfg["user"]
    from_name = cfg.get("from_name")

    msg = EmailMessage()
    if from_name:
        msg['From'] = f"{from_name} <{from_address}>"
    else:
        msg['From'] = from_address
    msg['To'] = to_email
    msg['Subject'] = subject

    msg.set_content(body or "")
    if html:
        msg.add_alternative(html, subtype='html')

    if attachments:
        for attachment in attachments:
            if not attachment or not attachment.get('filename') or attachment.get('content') is None:
                continue
            filename = attachment['filename']
            content = attachment['content']
            if isinstance(content, str):
                content = content.encode('utf-8')
            maintype = attachment.get('maintype', 'application')
            subtype = attachment.get('subtype', 'octet-stream')
            try:
                msg.add_attachment(content, maintype=maintype, subtype=subtype, filename=filename)
            except Exception:
                continue

    print("[email_service] send_smtp_message: preparing to connect")
    print(f"  target host={cfg.get('host')} port={cfg.get('port')} use_ssl={cfg.get('use_ssl')} starttls={cfg.get('starttls')}")
    try:
        if cfg.get("use_ssl"):
            print("[email_service] using SMTP_SSL")
            server = smtplib.SMTP_SSL(cfg["host"], cfg["port"], context=ssl.create_default_context())
        else:
            print("[email_service] using SMTP")
            server = smtplib.SMTP(cfg["host"], cfg["port"], timeout=10)
        with server:
            try:
                if not cfg.get("use_ssl") and cfg.get("starttls"):
                    print("[email_service] initiating STARTTLS")
                    server.starttls(context=ssl.create_default_context())
                    print("[email_service] STARTTLS completed")
            except Exception as exc:
                tb = traceback.format_exc()
                print("[email_service] STARTTLS failed:\n", tb)
                return False, tb

            try:
                print(f"[email_service] logging in as {cfg.get('user')}")
                server.login(cfg["user"], cfg["password"])
                print("[email_service] SMTP login succeeded")
            except Exception as exc:
                tb = traceback.format_exc()
                print("[email_service] SMTP login failed:\n", tb)
                return False, tb

            try:
                send_result = server.send_message(msg)
                print(f"[email_service] send_message returned: {send_result}")
            except Exception as exc:
                tb = traceback.format_exc()
                print("[email_service] send_message failed:\n", tb)
                return False, tb
    except Exception as exc:
        tb = traceback.format_exc()
        print("[email_service] SMTP connection/setup failed:\n", tb)
        return False, tb
    print("[email_service] email sent successfully to", to_email)
    return True, None


def _coerce_int(value, default=0):
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def render_template_email(template_name, **context):
    """Render an email template with the given context."""
    from flask import render_template
    try:
        html = render_template(f"email/{template_name}", **context)
        # Create plain text version by stripping HTML tags
        import re
        plain_text = re.sub('<[^<]+?>', '', html)
        plain_text = '\n'.join([line.strip() for line in plain_text.split('\n') if line.strip()])
        return html, plain_text
    except Exception as e:
        print(f"[email_service] Failed to render template {template_name}: {e}")
        traceback.print_exc()
        return None, None


def send_template_email(to_email, subject, template_name, get_settings_fn, **context):
    """
    Render an email template and send it.
    Returns (success: bool, error_message_or_None)
    """
    cfg = get_smtp_settings(get_settings_fn)
    
    if not cfg.get("host") or not cfg.get("user") or not cfg.get("password"):
        msg = "SMTP non configuré."
        print(f"[email_service] {msg}")
        return False, msg
    
    cfg = {
        **cfg,
        "from_email": cfg.get("from_email") or cfg["user"],
        "from_name": cfg.get("from_name", "GOLD Aura"),
    }
    
    # Render the template
    html, plain_text = render_template_email(template_name, **context)
    
    if not html:
        return False, "Failed to render email template"
    
    print(f"[email_service] Sending template email '{template_name}' to {to_email}")
    success, error = send_smtp_message(cfg, to_email, subject, plain_text, html=html)
    
    if not success:
        print(f"[email_service] Template email failed: {error}")
    else:
        print(f"[email_service] Template email sent successfully to {to_email}")
    
    return success, error


def send_password_reset_email_html(to_email, username, reset_url, request_time, expiry_time, get_settings_fn):
    """Send password reset email using HTML template."""
    return send_template_email(
        to_email,
        "Reset Your GOLD Aura Password",
        "password_reset.html",
        get_settings_fn,
        username=username,
        reset_url=reset_url,
        request_time=request_time,
        expiry_time=expiry_time
    )


def send_welcome_email(to_email, username, full_name, shop_url, created_date, get_settings_fn):
    """Send welcome email for new user registration."""
    return send_template_email(
        to_email,
        "Welcome to GOLD Aura — Your Account is Created",
        "welcome.html",
        get_settings_fn,
        username=username,
        email=to_email,
        full_name=full_name,
        shop_url=shop_url,
        created_date=created_date
    )


def send_login_success_email(to_email, username, login_time, ip_address, browser, account_url, location=None, get_settings_fn=None):
    """Send login success confirmation email."""
    return send_template_email(
        to_email,
        "Successful Login — GOLD Aura",
        "login_success.html",
        get_settings_fn,
        username=username,
        login_time=login_time,
        ip_address=ip_address,
        browser=browser,
        location=location,
        account_url=account_url
    )


def send_login_failed_email(to_email, username, attempt_time, ip_address, browser, review_security_url, location=None, get_settings_fn=None):
    """Send login failed alert email."""
    return send_template_email(
        to_email,
        "Security Alert – Failed Login Attempt — GOLD Aura",
        "login_failed.html",
        get_settings_fn,
        username=username,
        attempt_time=attempt_time,
        ip_address=ip_address,
        browser=browser,
        location=location,
        review_security_url=review_security_url
    )


def send_contact_form_email(to_email, contact_name, contact_email, contact_phone, contact_message, submission_time, get_settings_fn):
    """Send contact form notification email to admin."""
    return send_template_email(
        to_email,
        "New Contact Form Submission",
        "contact_form.html",
        get_settings_fn,
        contact_name=contact_name,
        contact_email=contact_email,
        contact_phone=contact_phone,
        contact_message=contact_message,
        submission_time=submission_time
    )


def send_contact_confirmation_email(to_email, contact_name, submission_time, reference_number, category=None, get_settings_fn=None):
    """Send contact form confirmation to customer."""
    return send_template_email(
        to_email,
        "We Received Your Message — GOLD Aura",
        "contact_confirmation.html",
        get_settings_fn,
        contact_name=contact_name,
        submission_time=submission_time,
        reference_number=reference_number,
        category=category
    )


def send_order_confirmation_email(to_email, customer_name, order, items, subtotal, shipping, total, delivery_address, track_url, tracking_page_url, user_logged_in, get_settings_fn):
    """Send order confirmation email."""
    return send_template_email(
        to_email,
        f"Order Confirmation #{order['id']} — GOLD Aura",
        "order_confirmation.html",
        get_settings_fn,
        customer_name=customer_name,
        order=order,
        items=items,
        subtotal=subtotal,
        shipping=shipping,
        total=total,
        delivery_address=delivery_address,
        track_url=track_url,
        tracking_page_url=tracking_page_url,
        user_logged_in=user_logged_in
    )


def send_order_shipped_email(to_email, order, tracking_number, ship_date, estimated_delivery, tracking_url, delivery_address, carrier=None, get_settings_fn=None):
    """Send order shipped notification email."""
    return send_template_email(
        to_email,
        f"Your Order #{order['id']} Has Been Shipped — GOLD Aura",
        "order_shipped.html",
        get_settings_fn,
        order=order,
        tracking_number=tracking_number,
        ship_date=ship_date,
        estimated_delivery=estimated_delivery,
        tracking_url=tracking_url,
        delivery_address=delivery_address,
        carrier=carrier
    )


def send_order_delivered_email(to_email, order, delivery_date, delivery_address, tracking_number, review_url, shop_url, get_settings_fn=None):
    """Send order delivered confirmation email."""
    return send_template_email(
        to_email,
        f"Your Order #{order['id']} Has Been Delivered — GOLD Aura",
        "order_delivered.html",
        get_settings_fn,
        order=order,
        delivery_date=delivery_date,
        delivery_address=delivery_address,
        tracking_number=tracking_number,
        review_url=review_url,
        shop_url=shop_url
    )


def send_order_status_update_email(to_email, order, new_status, tracking_number, update_time, track_url, get_settings_fn=None):
    """Send order status update email."""
    return send_template_email(
        to_email,
        f"Order #{order['id']} - Status Update: {new_status.upper()}",
        "order_status_update.html",
        get_settings_fn,
        order=order,
        new_status=new_status,
        tracking_number=tracking_number,
        update_time=update_time,
        track_url=track_url
    )
