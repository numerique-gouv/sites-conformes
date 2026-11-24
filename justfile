set dotenv-load
set shell := ["bash", "-uc"]

# Variables initialized from env
uv_run := if env("USE_UV", "0") == "1" { "uv run" } else { "" }
docker_cmd := if env("USE_DOCKER", "0") == "1" { "docker compose exec -ti web" } else { "" }
host_proto := env("HOST_PROTO", "http")
host_url := env("HOST_URL", "localhost")
host_port := env("HOST_PORT", "8000")
script_name := env("FORCE_SCRIPT_NAME", "")

#### Default recipe

[private]
default:
    @just --list

#### Main recipes
collectstatic:
    {{docker_cmd}} {{uv_run}} python manage.py collectstatic --noinput

# Compile the translation files
[group('Internationalization')]
compilemessages:
    {{docker_cmd}} {{uv_run}} python manage.py compilemessages -l fr --ignore=.venv*

alias csu := createsuperuser
createsuperuser:
    {{docker_cmd}} {{uv_run}} python manage.py createsuperuser

# Create a site, or complete an existing one (e.g. just create-site --hostname site-c.example.org --name "Site C" --locales fr,en)
[positional-arguments]
create-site *args:
    {{docker_cmd}} {{uv_run}} python manage.py create_site "$@"

alias first-deploy := deploy
deploy:
    just collectstatic
    just compilemessages
    just migrate
    {{docker_cmd}} {{uv_run}} python manage.py create_starter_pages
    {{docker_cmd}} {{uv_run}} python manage.py import_page_templates
    {{docker_cmd}} {{uv_run}} python manage.py import_illustration_images
    just index

# Pass a django command (or list available django commands)
django +command="":
    {{docker_cmd}} {{uv_run}} python manage.py {{command}}

import_domain_whitelist:
    {{docker_cmd}} {{uv_run}} python manage.py import_domain_whitelist

index:
    {{docker_cmd}} {{uv_run}} python manage.py update_index

# Create .env from .env.example with a generated SECRET_KEY (never overwrites an existing .env)
setup-env:
    #!/usr/bin/env bash
    set -euo pipefail
    if [ -f .env ]; then
        echo ".env existe déjà, on n'écrase rien."
        exit 0
    fi
    cp .env.example .env
    python3 -c "import secrets,pathlib; c='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!#%^&*(-_=+)'; k=''.join(secrets.choice(c) for _ in range(50)); p=pathlib.Path('.env'); p.write_text('\n'.join('SECRET_KEY='+k if l.startswith('SECRET_KEY=') else l for l in p.read_text().splitlines())+'\n')"
    echo "✅ .env créé et SECRET_KEY générée."

# Create the PostgreSQL user and database defined in .env (DATABASE_USER / DATABASE_PASSWORD / DATABASE_NAME)
setup-db:
    #!/usr/bin/env bash
    set -euo pipefail
    psql -U postgres -c "CREATE USER ${DATABASE_USER} WITH CREATEDB LOGIN PASSWORD '${DATABASE_PASSWORD}';"
    psql -U postgres -c "CREATE DATABASE ${DATABASE_NAME} OWNER ${DATABASE_USER};"
    echo "✅ Utilisateur et base PostgreSQL créés (${DATABASE_USER} / ${DATABASE_NAME})."

init:
    {{docker_cmd}} uv sync --no-group dev
    just deploy

init-dev:
    {{docker_cmd}} uv sync
    just deploy
    {{docker_cmd}} {{uv_run}} prek install --overwrite

alias messages := makemessages
# Update the translation files
[group('Internationalization')]
makemessages:
    {{docker_cmd}} {{uv_run}} python manage.py makemessages -l fr --ignore=manage.py --ignore=config --ignore=medias --ignore=__init__.py --ignore=setup.py --ignore=staticfiles --ignore=docs --no-location
    {{docker_cmd}} {{uv_run}} python manage.py makemessages -d djangojs -l fr --ignore=config --ignore=medias --ignore=staticfiles --ignore=docs --ignore=node_modules --no-location

alias mm := makemigrations
makemigrations app="":
    {{docker_cmd}} {{uv_run}} python manage.py makemigrations {{app}}

alias mi := migrate
migrate app="" version="":
    {{docker_cmd}} {{uv_run}} python manage.py migrate {{app}} {{version}}

mmi:
    just makemigrations
    just migrate

nginx-generate-config-file:
    cd scripts && bash nginx_generate_config_file.sh

alias rs := runserver
runserver host_url=host_url host_port=host_port:
    {{docker_cmd}} {{uv_run}} python manage.py runserver {{host_url}}:{{host_port}}

alias rg:= run_gunicorn
run_gunicorn host_url=host_url host_port=host_port script_name=script_name:
    @echo "If nginx is properly configured, the site will run on {{host_proto}}://{{host_url}}:1{{host_port}}{{script_name}}/"
    {{docker_cmd}} {{uv_run}} gunicorn config.wsgi:application --bind {{host_url}}:{{host_port}} --env SCRIPT_NAME={{script_name}}

shell:
    {{docker_cmd}} {{uv_run}} python manage.py shell

# Re-vendor the TarteAuCitron JS library from the installed npm package
sync-tarteaucitron:
    {{docker_cmd}} npm ci
    cd scripts && bash sync_tarteaucitron.sh

test app="":
    {{docker_cmd}} {{uv_run}} python manage.py test {{app}} --buffer --parallel --settings config.settings_test

# Slow tests to run before a release (e.g. memory used by the migrations)
test-release:
    {{docker_cmd}} env RUN_RELEASE_TESTS=1 {{uv_run}} python manage.py test sites_conformes.core.tests.test_migrate_command.MigrateMemoryTestCase --settings config.settings_test

unittest app="":
    {{docker_cmd}} {{uv_run}} python manage.py test {{app}} --settings config.settings_test

update:
    {{docker_cmd}} uv sync --no-group dev
    just deploy

upgrade:
    {{docker_cmd}} uv lock --upgrade
    {{docker_cmd}} {{uv_run}} prek update --cooldown-days 7
    {{docker_cmd}} npm update
    just sync-tarteaucitron
    {{docker_cmd}} uv lock --upgrade --project ./demo

web-prompt:
    {{docker_cmd}} bash

#### Production-related recipes

# Commands run by the Scalingo Procfile
[group('Production')]
scalingo-postdeploy:
    python manage.py migrate_to_packaged_version --no-input
    python manage.py migrate
    python manage.py create_starter_pages
    python manage.py import_page_templates
    python manage.py update_index

# Roll a Scalingo app back to a DB backup and to the code of a given git ref
[group('Production')]
scalingo-rollback app region="-" ref="":
    cd scripts && bash rollback_scalingo.sh {{app}} {{region}} {{ref}}

#### Audit-related recipes

# Run the Django system check framework
[group('Code audit')]
check +apps="":
    {{docker_cmd}} {{uv_run}} python manage.py check {{apps}}

# Run a global quality check
[group('Code audit')]
quality:
    {{docker_cmd}} {{uv_run}} prek run --all-files

# Check that all imported packages are declared as dependencies (and vice versa)
[group('Code audit')]
deps-check:
    {{docker_cmd}} {{uv_run}} deptry .

# Count lines of code per app. Requires cloc (see CONTRIBUTING.md).
[group('Code audit')]
cloc:
    @for d in "config" sites_conformes/{blog,core,dashboard,events,forms,proconnect,templates} ; do \
    (cd "$d" && echo "$d" && cloc --vcs git); \
    done

# Evaluate test coverage then generate and open a HTML report
[group('Code audit')]
coverage app="":
    {{uv_run}} coverage run --source='.' manage.py test {{app}}
    {{uv_run}} coverage html
    {{uv_run}} python -m webbrowser "file://{{justfile_directory()}}/htmlcov/index.html"

# Gives a rough estimate of the number of internal and external routes
[group('Code audit')]
routes-count:
    @{{uv_run}} python manage.py shell -v 0 -c "from django.urls import get_resolver ; \
    routes = set(v[1] for k,v in get_resolver().reverse_dict.items()) ; \
    print('Total: ' + str(len(routes))) ; \
    print('Internal: ' + str(len(list(filter(lambda k: '-admin' in k, routes))) - 3)) ; \
    print('External: ' + str(len(list(filter(lambda k: '-admin' not in k, routes))) + 3)) ;"
    @# (manually adjusting for login/logout and password reset routes)

##### Database & media management related scripts

# Get the latest local PostgreSQL backup
[group('Dev DB and medias management')]
backup-local:
    cd scripts && bash backup_local.sh

# Clears the local database
[group('Dev DB and medias management')]
clear-local-db:
    cd scripts && bash clear_local_db.sh

# Creates a bunch of example pages
[group('Dev DB and medias management')]
demo:
    just init-dev
    {{docker_cmd}} {{uv_run}} python manage.py create_demo_pages

# Creates the fictional multisite demo sites (on an empty database)
[group('Dev DB and medias management')]
demo-multisite-setup:
    {{docker_cmd}} {{uv_run}} python manage.py setup_multisite_demo

# Load a fictional reference base (monosite|monosite-b|multisite) into its own database
[group('Dev DB and medias management')]
reference-load-db name="":
    cd scripts && bash reference_db.sh load "{{name}}"

# Run the server on a reference base (monosite|monosite-b|multisite) loaded with reference-load-db
[group('Dev DB and medias management')]
reference-runserver name="":
    cd scripts && bash reference_db.sh runserver "{{name}}"

# Pass a django command (e.g. migrate) to a reference base (monosite|monosite-b|multisite)
[group('Dev DB and medias management')]
reference-django name="" *command:
    cd scripts && bash reference_db.sh django "{{name}}" {{command}}

# Regenerate the fixtures of the reference bases (one per site) from the demo sites
[group('Dev DB and medias management')]
reference-export:
    cd scripts && bash reference_db.sh export

# Descend the latest DB backup & media files of the production database
[group('Dev DB and medias management')]
descend-prod:
    cd scripts && bash descend_prod_db.sh && bash descend_prod_medias.sh

# Descend the latest DB backup of the production database
[group('Dev DB and medias management')]
descend-prod-db:
    cd scripts && bash descend_prod_db.sh

# Descend the latest media files from the production server
[group('Dev DB and medias management')]
descend-prod-medias:
    cd scripts && bash descend_prod_medias.sh

# Restore the last local database & medias backup
[group('Dev DB and medias management')]
restore-local:
    cd scripts && bash restore_local_db.sh && bash restore_local_medias.sh

# Restore the last local database backup
[group('Dev DB and medias management')]
restore-local-db:
    cd scripts && bash restore_local_db.sh
    {{docker_cmd}} {{uv_run}} python manage.py set_config

# Restore the last local medias backup
[group('Dev DB and medias management')]
restore-local-medias:
    cd scripts && bash restore_local_medias.sh

# Restore the last downloaded backup & media files from production
[group('Dev DB and medias management')]
restore-prod:
    cd scripts && bash restore_prod_db.sh && bash restore_prod_medias.sh
    {{docker_cmd}} {{uv_run}} python manage.py set_config

# Restore the last downloaded backup of the production database
[group('Dev DB and medias management')]
restore-prod-db:
    cd scripts && bash restore_prod_db.sh
    {{docker_cmd}} {{uv_run}} python manage.py set_config

# Restore the last downloaded media files
[group('Dev DB and medias management')]
restore-prod-medias:
    cd scripts && bash restore_prod_medias.sh

#### Documentation-related recipes

# Build the documentation and serve it locally with live reload (opens the browser)
[group('Documentation')]
docs:
    uv run --no-project --with-requirements docs/requirements.txt --with sphinx-autobuild \
        sphinx-autobuild docs docs/_build/html --open-browser

# Build the documentation once (HTML written to docs/_build/html)
[group('Documentation')]
docs-build:
    uv run --no-project --with-requirements docs/requirements.txt \
        sphinx-build -b html -a docs docs/_build/html
