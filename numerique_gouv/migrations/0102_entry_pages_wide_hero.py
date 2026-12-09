import json
import uuid

from django.db import migrations

# Blog and event entry pages used to display their header image inline, above the title.
# The legacy "configurable header" (old_hero) displays it as a full-width banner instead,
# so these pages switch to a "vertical header" set up to look like the former rendering.
MODELS = ["NumeriqueBlogEntryPage", "NumeriqueEventPage"]


def wide_hero_from_old_hero(hero, title):
    """Return the raw hero data converted to a "vertical header", or None if it is not an old_hero with an image."""
    if not hero or hero[0].get("type") != "old_hero":
        return None
    value = hero[0].get("value") or {}
    header_image = value.get("header_image")
    # Once saved, an empty image is stored as {"image": None, ...} rather than None
    if not header_image or (isinstance(header_image, dict) and not header_image.get("image")):
        return None

    return [
        {
            "type": "hero_text_wide_image",
            "value": {
                "text_content": {
                    "hero_title": title,
                    "hero_subtitle": value.get("header_cta_text") or "",
                    "position": "bottom",
                },
                "layout": {"background_color": "", "top_margin": 0, "bottom_margin": 0},
                "buttons": [],
                "image": {
                    "image": value["header_image"],
                    "image_positioning": "bottom",
                    "image_width": "fr-content-media--sm",
                    "image_ratio": "",
                },
            },
            "id": str(uuid.uuid4()),
        }
    ]


def load_hero(value):
    if isinstance(value, str):
        return json.loads(value) if value else []
    return list(value or [])


def migrate_entry_pages_to_wide_hero(apps, schema_editor):
    Revision = apps.get_model("wagtailcore", "Revision")

    for model_name in MODELS:
        model = apps.get_model("numerique_gouv", model_name)
        for page in model.objects.all():
            hero = wide_hero_from_old_hero(list(page.hero.raw_data), page.title)
            if hero:
                page.hero = hero
                page.save(update_fields=["hero"])

            # Unpublished drafts would otherwise bring back the old_hero when published
            if page.has_unpublished_changes and page.latest_revision_id:
                revision = Revision.objects.get(pk=page.latest_revision_id)
                revision_hero = wide_hero_from_old_hero(
                    load_hero(revision.content.get("hero")), revision.content.get("title", page.title)
                )
                if revision_hero:
                    revision.content["hero"] = json.dumps(revision_hero)
                    revision.save(update_fields=["content"])


class Migration(migrations.Migration):
    dependencies = [
        ("numerique_gouv", "0101_legacy_header_to_hero"),
    ]

    operations = [
        migrations.RunPython(migrate_entry_pages_to_wide_hero, migrations.RunPython.noop),
    ]
