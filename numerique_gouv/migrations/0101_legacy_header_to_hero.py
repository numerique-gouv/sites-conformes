import json
import uuid

from django.db import migrations

# Only the page types whose templates were still reading the legacy header_* fields:
# copying them into the hero keeps their current rendering unchanged.
# Other page types already render the hero and ignore the legacy fields.
MODELS = ["NumeriqueBlogEntryPage", "HubPages"]


def build_hero(image_id, with_title, color_class, large, darken, cta_text, cta_buttons):
    """Return the raw hero StreamField data matching the legacy header fields, or None if they are empty."""
    value = {}
    if image_id:
        value["header_image"] = {"image": image_id, "alt_text": "", "decorative": True}
    if with_title:
        value["header_with_title"] = True
    if color_class:
        value["header_color_class"] = color_class
    if large:
        value["header_large"] = True
    if darken:
        value["header_darken"] = True
    if cta_text:
        value["header_cta_text"] = cta_text
    if cta_buttons:
        value["header_cta_buttons"] = cta_buttons[0]["value"]

    if not value:
        return None
    return [{"type": "old_hero", "value": value, "id": str(uuid.uuid4())}]


def hero_from_page(page):
    if page.hero.raw_data:
        return None
    return build_hero(
        page.header_image_id,
        page.header_with_title,
        page.header_color_class,
        page.header_large,
        page.header_darken,
        page.header_cta_text,
        list(page.header_cta_buttons.raw_data) if page.header_cta_buttons else None,
    )


def hero_from_revision(content):
    def load(value):
        if isinstance(value, str):
            return json.loads(value) if value else []
        return value or []

    if load(content.get("hero")):
        return None
    return build_hero(
        content.get("header_image"),
        content.get("header_with_title"),
        content.get("header_color_class"),
        content.get("header_large"),
        content.get("header_darken"),
        content.get("header_cta_text"),
        load(content.get("header_cta_buttons")),
    )


def migrate_legacy_header_to_hero(apps, schema_editor):
    Revision = apps.get_model("wagtailcore", "Revision")

    for model_name in MODELS:
        model = apps.get_model("numerique_gouv", model_name)
        for page in model.objects.all():
            hero = hero_from_page(page)
            if hero:
                page.hero = hero
                page.save(update_fields=["hero"])

            # Unpublished drafts would otherwise bring back an empty hero when published
            if page.has_unpublished_changes and page.latest_revision_id:
                revision = Revision.objects.get(pk=page.latest_revision_id)
                revision_hero = hero_from_revision(revision.content)
                if revision_hero:
                    revision.content["hero"] = json.dumps(revision_hero)
                    revision.save(update_fields=["content"])


class Migration(migrations.Migration):
    dependencies = [
        ("numerique_gouv", "0100_clean_legacy_blocks"),
    ]

    operations = [
        migrations.RunPython(migrate_legacy_header_to_hero, migrations.RunPython.noop),
    ]
