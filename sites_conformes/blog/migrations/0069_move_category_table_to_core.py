from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("sites_conformes_blog", "0068_alter_blogentrypage_body_alter_blogentrypage_hero_and_more"),
        ("sites_conformes_events", "0040_alter_evententrypage_body_alter_evententrypage_hero_and_more"),
    ]

    operations = [
        # State too, not only the database: a project whose own migrations add a foreign key
        # to the category after this one (a swapped BlogEntryPage) must point it at the new table.
        migrations.AlterModelTable(name="category", table="sites_conformes_core_category"),
    ]
