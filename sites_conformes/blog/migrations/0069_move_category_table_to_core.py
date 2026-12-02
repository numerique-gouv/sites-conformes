from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("sites_conformes_blog", "0068_alter_blogentrypage_body_alter_blogentrypage_hero_and_more"),
        ("sites_conformes_events", "0040_alter_evententrypage_body_alter_evententrypage_hero_and_more"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.AlterModelTable(name="category", table="sites_conformes_core_category"),
            ],
        ),
    ]
