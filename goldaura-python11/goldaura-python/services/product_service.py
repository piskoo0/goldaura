from models.category import get_categories as category_model_get_categories
from models.homepage import (
    get_homepage_section as homepage_model_get_section,
    get_homepage_sections as homepage_model_get_sections,
    get_section_product_ids as homepage_model_get_section_product_ids,
)
from models.product import (
    get_product as get_product_model,
    get_product_by_slug as get_product_by_slug_model,
    get_product_colors as get_product_colors_model,
    get_product_gallery as get_product_gallery_model,
    get_product_primary_image as get_product_primary_image_model,
)


def get_categories(db=None):
    return category_model_get_categories()


def get_product(product_id):
    return get_product_model(product_id)


def get_product_by_slug(slug):
    return get_product_by_slug_model(slug)


def get_product_colors(product_id):
    return get_product_colors_model(product_id)


def get_product_gallery(product_id):
    return get_product_gallery_model(product_id)


def get_product_primary_image(product_id):
    return get_product_primary_image_model(product_id)


def get_homepage_sections(db=None):
    return homepage_model_get_sections(db=db)


def get_homepage_section_product_ids(db=None):
    sections = homepage_model_get_sections(db=db)
    assignments = {}
    for section in sections:
        assignments[section["id"]] = [product["id"] for product in section.get("products", [])]
    return assignments


def get_homepage_section(section_id, db=None):
    return homepage_model_get_section(section_id, db=db)


def get_section_product_ids(section_id, db=None):
    return homepage_model_get_section_product_ids(section_id, db=db)
