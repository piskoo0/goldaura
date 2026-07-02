import io
import os
from datetime import datetime
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from config import APP_DIR, SECRET_KEY


def get_missing_invoice_dependencies():
    missing = []
    try:
        import reportlab  # noqa: F401
    except ImportError:
        missing.append("reportlab")
    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        missing.append("Pillow")
    return missing


def get_invoice_serializer():
    return URLSafeTimedSerializer(SECRET_KEY, salt="invoice-download-salt")


def generate_invoice_token(order_id, email=None, user_id=None):
    payload = {
        "order_id": int(order_id),
    }
    if email:
        payload["email"] = email
    if user_id is not None:
        payload["user_id"] = user_id
    return get_invoice_serializer().dumps(payload)


def verify_invoice_token(token, max_age=60 * 60 * 24):
    try:
        payload = get_invoice_serializer().loads(token, max_age=max_age)
        if not isinstance(payload, dict) or "order_id" not in payload:
            return None
        return payload
    except (BadSignature, SignatureExpired):
        return None


def _format_mad(value):
    try:
        amount = float(value or 0)
    except Exception:
        return f"{value} MAD"
    formatted = f"{amount:,.2f}".replace(",", " ").replace(".", ",")
    return f"{formatted} MAD"


def _row_get(source, key, default=None):
    if source is None:
        return default
    if isinstance(source, dict):
        value = source.get(key, default)
        return default if value is None else value
    if hasattr(source, "keys"):
        try:
            if key in source.keys():
                value = source[key]
                return default if value is None else value
        except Exception:
            pass
    return default


def generate_invoice_pdf_bytes(order, items):
    missing_deps = get_missing_invoice_dependencies()
    if missing_deps:
        missing = ", ".join(missing_deps)
        raise ImportError(f"Missing required package(s) for invoice PDF generation: {missing}")

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    except Exception as exc:
        raise ImportError("ReportLab is required to generate invoice PDF") from exc

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="InvoiceTitle", fontName="Helvetica-Bold", fontSize=24, leading=28, spaceAfter=12, textColor=colors.HexColor("#111111")))
    styles.add(ParagraphStyle(name="InvoiceSubtitle", fontName="Helvetica", fontSize=10, leading=14, textColor=colors.HexColor("#666666")))
    styles.add(ParagraphStyle(name="InvoiceLabel", fontName="Helvetica-Bold", fontSize=10, leading=14, textColor=colors.HexColor("#333333")))
    styles.add(ParagraphStyle(name="InvoiceValue", fontName="Helvetica", fontSize=10, leading=14, textColor=colors.HexColor("#333333")))
    styles.add(ParagraphStyle(name="InvoiceNote", fontName="Helvetica", fontSize=9, leading=12, textColor=colors.HexColor("#555555"), spaceBefore=12))

    invoice_date = _row_get(order, "created_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    customer_name = _row_get(order, "full_name") or _row_get(order, "user_full_name") or "Client invité"
    customer_email = _row_get(order, "email") or _row_get(order, "user_email") or "—"
    customer_phone = _row_get(order, "phone") or "—"
    customer_address = _row_get(order, "address") or "—"
    customer_city = _row_get(order, "city") or "—"
    customer_zip = _row_get(order, "zip") or _row_get(order, "postal_code") or ""
    customer_country = _row_get(order, "country") or "Maroc"

    shop_name = "GOLD Aura"
    shop_address = "5 Rue de l'Or, Casablanca"
    shop_email = "contact@goldaura.example"
    shop_phone = "+212 6 00 00 00 00"
    logo_path = os.path.join(APP_DIR, "static", "img", "logo-goldaura.png")

    header_elements = []
    try:
        if os.path.exists(logo_path):
            logo = RLImage(logo_path, width=60, height=60)
        else:
            logo = Paragraph(f"<b>{shop_name}</b>", styles["InvoiceTitle"])
    except Exception:
        logo = Paragraph(f"<b>{shop_name}</b>", styles["InvoiceTitle"])

    header_right = Paragraph(
        f"<b>{shop_name}</b><br/>{shop_address}<br/>{shop_email}<br/>{shop_phone}",
        styles["InvoiceSubtitle"],
    )
    header = Table([[logo, header_right]], colWidths=[60 * mm, 100 * mm])
    header.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )

    title = Paragraph(f"Facture #{_row_get(order, 'id')}", styles["InvoiceTitle"])
    meta_table = Table(
        [
            [Paragraph("Date de facturation", styles["InvoiceLabel"]), Paragraph(invoice_date, styles["InvoiceValue"])],
            [Paragraph("Méthode de paiement", styles["InvoiceLabel"]), Paragraph(_row_get(order, "payment_method", "—"), styles["InvoiceValue"])],
            [Paragraph("Statut du paiement", styles["InvoiceLabel"]), Paragraph(_row_get(order, "payment_status", "—"), styles["InvoiceValue"])],
            [Paragraph("Statut de la commande", styles["InvoiceLabel"]), Paragraph(_row_get(order, "status", "—"), styles["InvoiceValue"])],
            [Paragraph("Numéro de suivi", styles["InvoiceLabel"]), Paragraph(_row_get(order, "tracking_number", "—"), styles["InvoiceValue"])],
        ],
        colWidths=[45 * mm, 115 * mm],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )

    customer_block = Table(
        [
            [Paragraph("Facturé à", styles["InvoiceLabel"])],
            [Paragraph(customer_name, styles["InvoiceValue"])],
            [Paragraph(customer_email, styles["InvoiceValue"])],
            [Paragraph(customer_phone, styles["InvoiceValue"])],
            [Paragraph(customer_address, styles["InvoiceValue"])],
            [Paragraph(f"{customer_city} {customer_zip}", styles["InvoiceValue"])],
            [Paragraph(customer_country, styles["InvoiceValue"])],
        ],
        colWidths=[140 * mm],
    )
    customer_block.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0)]))

    elements = [header, Spacer(1, 18), title, Spacer(1, 6), meta_table, Spacer(1, 14), customer_block, Spacer(1, 14)]

    product_data = [[Paragraph("Produit", styles["InvoiceLabel"]), Paragraph("Quantité", styles["InvoiceLabel"]), Paragraph("Prix unitaire", styles["InvoiceLabel"]), Paragraph("Sous-total", styles["InvoiceLabel"])]]
    for item in items:
        product_name = _row_get(item, "product_name") or "—"
        product_image = _row_get(item, "product_image")
        if product_image:
            image_path = os.path.join(APP_DIR, "static", "uploads", "products", product_image)
            if os.path.exists(image_path):
                try:
                    product_name = [
                        RLImage(image_path, width=32, height=32),
                        Paragraph(product_name, styles["InvoiceValue"]),
                    ]
                except Exception:
                    product_name = Paragraph(product_name, styles["InvoiceValue"])
        else:
            product_name = Paragraph(product_name, styles["InvoiceValue"])

        quantity = Paragraph(str(_row_get(item, "quantity", 0) or 0), styles["InvoiceValue"])
        unit_price = Paragraph(_format_mad(_row_get(item, "unit_price_eur", 0)), styles["InvoiceValue"])
        subtotal = Paragraph(_format_mad(float(_row_get(item, "unit_price_eur", 0) or 0) * float(_row_get(item, "quantity", 0) or 0)), styles["InvoiceValue"])
        product_data.append([product_name, quantity, unit_price, subtotal])

    table = Table(product_data, colWidths=[85 * mm, 25 * mm, 40 * mm, 40 * mm], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d9d4c3")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f8f3ec")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    subtotal_val = float(_row_get(order, "total_eur", 0) or 0) - float(_row_get(order, "shipping_fee_eur", 0) or 0)
    shipping_val = float(_row_get(order, "shipping_fee_eur", 0) or 0)
    tax_val = 0.0
    total_val = float(_row_get(order, "total_eur", 0) or 0)

    totals_data = [
        [Paragraph("Sous-total", styles["InvoiceLabel"]), Paragraph(_format_mad(subtotal_val), styles["InvoiceValue"])],
        [Paragraph("Livraison", styles["InvoiceLabel"]), Paragraph(_format_mad(shipping_val), styles["InvoiceValue"])],
        [Paragraph("Taxe", styles["InvoiceLabel"]), Paragraph(_format_mad(tax_val), styles["InvoiceValue"])],
        [Paragraph("Total à payer", styles["InvoiceLabel"]), Paragraph(_format_mad(total_val), styles["InvoiceValue"])],
    ]
    totals_table = Table(totals_data, colWidths=[110 * mm, 80 * mm], hAlign="RIGHT")
    totals_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )

    elements.extend([table, Spacer(1, 16), totals_table, Spacer(1, 16)])
    elements.append(Paragraph("Merci pour votre achat chez GOLD Aura. Nous restons à votre disposition pour toute question.", styles["InvoiceNote"]))
    elements.append(Paragraph("Cette facture a été générée électroniquement et ne nécessite pas de signature manuscrite.", styles["InvoiceNote"]))

    doc.build(elements)
    buf.seek(0)
    return buf
