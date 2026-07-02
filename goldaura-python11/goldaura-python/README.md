# GOLD Aura — Version Python / Flask

Site e-commerce luxe (sacs et accessoires) construit avec **Python + Flask + HTML + CSS**.
Aucun framework JS, base SQLite (zéro configuration).

## Installation

```bash
python -m venv .venv
source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Ouvrir http://localhost:5000

La base SQLite et les données de démonstration (8 produits) sont créées au premier lancement dans `instance/goldaura.db`.

## Compte admin par défaut
- Email : `admin@goldaura.local`
- Mot de passe : `admin123`
- Accès : `/admin`

## Stripe (optionnel)
Définir avant de lancer :
```bash
export STRIPE_PUBLIC_KEY=pk_test_...
export STRIPE_SECRET_KEY=sk_test_...
```
Sans clés, le checkout enregistre simplement la commande (mode démo).

## Pages
- `/` Accueil   `/boutique` Catalogue   `/produit/<slug>` Fiche produit
- `/cart` Panier   `/checkout` Commande
- `/login` `/register` `/compte` `/favoris`
- `/a-propos` `/contact`
- `/admin` Dashboard

## Structure
```
app.py
requirements.txt
templates/   *.html (Jinja2)
static/
  css/style.css
  img/      images produits + logo
instance/   base SQLite (auto)
```
