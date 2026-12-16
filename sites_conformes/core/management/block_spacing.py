"""
Content of the "block_spacing" demo page, measured by e2e/block-spacing.spec.ts.

Every block is displayed in its different versions between two identical texts, so that the space
above and below it can be compared, then after other blocks, and inside the containers.

The values use the JSON form of the StreamField: only what differs from the defaults of the
blocks is listed. The texts are fixed and nothing is loaded from another site, so that two
runs give the same page.
"""

from dataclasses import dataclass

LOREM = (
    "Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et "
    "dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip."
)
PARAGRAPH = f"<p>{LOREM}</p>"
LINK = {"link_type": "external_url", "external_url": "https://www.systeme-de-design.gouv.fr/"}
COLOR = "blue-france"
OTHER_COLOR = "green-menthe"


@dataclass
class Assets:
    """Primary keys of the objects the blocks refer to."""

    image: int
    pictogram: int
    blog_index: int
    events_index: int


def block(block_type, value=None):
    return {"type": block_type, "value": value}


def button(**kwargs):
    return block("button", {**LINK, "text": "Bouton", "button_type": "fr-btn", **kwargs})


def image_value(pk):
    return {"image": pk, "alt_text": "", "decorative": True}


class SpacingPage:
    def __init__(self, assets: Assets):
        self.assets = assets

    # Blocks available both in the body of a page and inside the containers

    def simple_variants(self) -> dict[str, dict[str, object]]:
        """{block type: {version: value}}. The first version of each block is the reference one."""
        image = image_value(self.assets.image)
        accordions = [block("accordion", {"title": f"Accordéon {i}", "content": PARAGRAPH}) for i in (1, 2)]
        image_and_text = {"image": image, "text": PARAGRAPH, "image_ratio": "4"}
        tags = [block("tag", {"label": label}) for label in ("Science", "Numérique")]
        entries = {"title": "Dernières publications", "entries_count": 3}
        tile = {"title": "Tuile", "description": PARAGRAPH, "link": LINK}

        return {
            "image": {
                "simple": {"image": image},
                "titre et légende": {"image": image, "title": "Titre de l’image", "caption": "Légende"},
                "petite": {"image": image, "width": "fr-content-media--sm"},
                "large": {"image": image, "width": "fr-content-media--lg"},
            },
            "imageandtext": {
                "image à droite": {**image_and_text, "image_side": "right"},
                "image à gauche, lien": {**image_and_text, "image_side": "left", "link": {**LINK, "text": "Lien"}},
            },
            "table": {
                "avec en-tête": {
                    "columns": [{"type": "text", "heading": "Nom"}, {"type": "text", "heading": "Ville"}],
                    "rows": [
                        {"values": ["<p>Camille</p>", "<p>Lyon</p>"]},
                        {"values": ["<p>Sacha</p>", "<p>Lille</p>"]},
                    ],
                    "caption": "",
                },
                "avec légende": {
                    "columns": [{"type": "text", "heading": "Nom"}, {"type": "text", "heading": "Ville"}],
                    "rows": [{"values": ["<p>Camille</p>", "<p>Lyon</p>"]}],
                    "caption": "Légende du tableau",
                },
            },
            "alert": {
                "info": {"title": "Titre de l’alerte", "description": LOREM, "level": "info"},
                "sans titre": {"description": LOREM, "level": "warning"},
            },
            "text_cta": {
                "avec bouton": {"text": PARAGRAPH, "cta_buttons": [block("buttons", [button()])]},
                "sans bouton": {"text": PARAGRAPH},
            },
            "video": {
                "simple": {"title": "Vidéo", "caption": "Légende", "url": "about:blank", "video_ratio": ""},
                "avec transcription": {
                    "title": "Vidéo",
                    "caption": "Légende",
                    "url": "about:blank",
                    "video_ratio": "",
                    "transcription": {"title": "Transcription", "content": PARAGRAPH},
                },
            },
            "transcription": {"fermée": {"title": "Transcription", "content": PARAGRAPH}},
            "badges_list": {
                "deux badges": [
                    block("badge", {"text": "Nouveau", "color": "new"}),
                    block("badge", {"text": "Succès", "color": "success"}),
                ]
            },
            "tags_list": {"deux tags": tags},
            "buttons_list": {
                "un bouton": {"buttons": [button()]},
                "deux boutons": {"buttons": [button(), button(button_type="fr-btn fr-btn--secondary")]},
            },
            "link": {"externe": {**LINK, "text": "Lien de démonstration"}},
            "accordions": {
                "avec titre": [block("title", "Titre des accordéons"), *accordions],
                "sans titre": accordions,
            },
            "callout": {
                "sans couleur": {"title": "Mise en avant", "text": PARAGRAPH},
                "couleur et bouton": {
                    "title": "Mise en avant",
                    "text": PARAGRAPH,
                    "color": "blue-cumulus",
                    "button": {**LINK, "text": "Bouton", "button_type": "fr-btn"},
                },
            },
            "highlight": {
                "normale": {"text": PARAGRAPH},
                "grand texte": {"text": PARAGRAPH, "size": "fr-text--lg", "color": "green-menthe"},
            },
            "quote": {
                "sans image": {"quote": LOREM, "author_name": "Camille Martin", "author_title": "Auteur"},
                "avec image": {"quote": LOREM, "author_name": "Camille Martin", "image": self.assets.image},
            },
            "stepper": {
                "deux étapes": {
                    "title": "Étapes",
                    "total": 2,
                    "current": 1,
                    "steps": [block("step", {"title": f"Étape {i}", "detail": "Détail"}) for i in (1, 2)],
                }
            },
            "tile": {
                "simple": tile,
                "fond gris": {**tile, "grey_background": True},
                "sans fond ni bordure": {**tile, "no_background": True, "no_border": True},
                "horizontale avec image": {**tile, "is_horizontal": True, "image": image_value(self.assets.pictogram)},
            },
            "anchor": {"invisible": {"anchor_id": "ancre"}},
            "separator": {
                "marges par défaut": {"top_margin": 3, "bottom_margin": 3},
                "marges à zéro": {"top_margin": 0, "bottom_margin": 0},
            },
            "blog_recent_entries": {"trois articles": {**entries, "blog": self.assets.blog_index}},
            "events_recent_entries": {"trois évènements": {**entries, "index_page": self.assets.events_index}},
            "markdown": {"titre et texte": f"## Titre\n\n{LOREM}"},
            "iframe": {"200 px": {"title": "Contenu embarqué", "url": "about:blank", "height": 200}},
            "html": {
                "paragraphe": PARAGRAPH,
                "encadré": f'<div class="fr-p-2w fr-background-alt--grey">{LOREM}</div>',
            },
        }

    def card_variants(self):
        card = {"title": "Carte", "description": PARAGRAPH, "link": LINK}
        return {
            "simple": card,
            "avec image": {**card, "image": image_value(self.assets.image)},
            "fond gris": {**card, "grey_background": True},
            "sans fond ni bordure": {**card, "no_background": True, "no_border": True},
        }

    @staticmethod
    def rich_text_variants():
        return {
            "texte": PARAGRAPH,
            "titre et texte": f"<h2>Titre</h2>{PARAGRAPH}",
            "liste": "<ul><li>Premier</li><li>Deuxième</li></ul>",
        }

    def tabs_variants(self):
        tabs = [{"title": f"Onglet {i}", "content": [block("text", PARAGRAPH)]} for i in (1, 2)]
        return {"deux onglets": [block("tabs", tab) for tab in tabs]}

    def item_grid_variants(self):
        tile = block("tile", {"title": "Tuile", "description": PARAGRAPH, "link": LINK})
        return {
            "une ligne": {"column_width": "4", "items": [tile] * 3},
            "deux lignes": {"column_width": "6", "items": [tile] * 4},
        }

    # Full width blocks: the only ones with a background and adjustable margins

    @staticmethod
    def full_width(color="", top=5, bottom=5, content=None, **kwargs):
        return block(
            "fullwidthbackground",
            {
                "bg_color_class": color,
                "top_margin": top,
                "bottom_margin": bottom,
                "content": content or [block("text", PARAGRAPH)],
                **kwargs,
            },
        )

    @staticmethod
    def side_menu(color="", content=None):
        return block(
            "fullwidthbackgroundwithsidemenu",
            {
                "bg_color_class": color,
                "main_content": content or [block("text", PARAGRAPH)],
                "sidemenu_title": "Menu latéral",
                "sidemenu_content": [block("html", "<p>Contenu du menu</p>")],
            },
        )

    @staticmethod
    def multicolumns(color="", top=5, bottom=5, columns=None, **kwargs):
        return block(
            "multicolumns",
            {
                "bg_color_class": color,
                "top_margin": top,
                "bottom_margin": bottom,
                "columns": columns or [block("text", PARAGRAPH), block("text", PARAGRAPH)],
                **kwargs,
            },
        )

    def sections(self, color="", top=5, bottom=5):
        layout = {"background_color": color, "top_margin": top, "bottom_margin": bottom}
        image = image_value(self.assets.image)
        pictogram = image_value(self.assets.pictogram)
        cards = [block("card", {"title": "Carte", "description": PARAGRAPH, "link": LINK})] * 3
        items = [{"image": pictogram, "title": f"Point {i}", "text": PARAGRAPH} for i in (1, 2, 3)]
        button_value = button()["value"]
        values = {
            "image_text_grid_section": {"items": items},
            "image_text_cta_section": {"text": PARAGRAPH, "image": image, "button": button_value},
            "cta_section": {"text": PARAGRAPH, "button": button_value},
            "spotlight_section": {"items": cards},
            "accordion_section": {
                "accordion": [
                    block("title", "Titre des accordéons"),
                    block("accordion", {"title": "Accordéon", "content": PARAGRAPH}),
                ]
            },
        }
        return [block(name, {"section_title": "Titre", "layout": layout, **value}) for name, value in values.items()]

    # Assembly

    @staticmethod
    def series(runs, text_type="paragraph"):
        """Puts the same text before, between and after the runs of blocks."""
        text = block(text_type, PARAGRAPH)
        stream = [text]
        for run in runs:
            stream += [*run, text]
        return stream

    @staticmethod
    def variant_runs(variants):
        """
        Each block in all its versions, one after the other. The first version comes back at the end:
        the space before and after the same block can be compared.
        """
        runs = []
        for name, versions in variants.items():
            blocks = [block(name, value) for value in versions.values()]
            if name in ("anchor", "separator"):
                # Two in a row have no use
                runs += [[item] for item in blocks]
            else:
                runs.append([*blocks, blocks[0]])
        return runs

    def page_variants(self):
        """The blocks of a page, except the full width ones."""
        richtext = {"text": PARAGRAPH}
        return {
            "paragraph": self.rich_text_variants(),
            **self.simple_variants(),
            "card": self.card_variants(),
            "tabs": self.tabs_variants(),
            "item_grid": self.item_grid_variants(),
            "layout_richtext": {
                "centré": richtext,
                "pleine largeur": {**richtext, "width": "12", "alignment": "left"},
            },
            "subpageslist": {"liste": None},
        }

    def backgrounds(self):
        runs = []
        for color in ("", COLOR):
            runs += [[item] for item in (self.full_width(color), self.side_menu(color), self.multicolumns(color))]
            runs += [[item] for item in self.sections(color)]

        image = {"bg_image": self.assets.image}
        return runs + [
            [self.full_width(**image)],
            [self.multicolumns(**image)],
            [self.multicolumns(COLOR, title="Titre des colonnes")],
            # Without any margin
            [self.full_width(COLOR, 0, 0)],
            [self.multicolumns(COLOR, 0, 0)],
            [self.sections(COLOR, 0, 0)[2]],
        ]

    def successions(self):
        """Different blocks that directly follow each other, without any text in between."""
        samples = {name: block(name, next(iter(versions.values()))) for name, versions in self.page_variants().items()}
        chain = (
            "image card tile card table image alert callout alert anchor alert separator alert table buttons_list "
            "alert highlight quote highlight badges_list tags_list buttons_list accordions callout buttons_list "
            "tabs accordions item_grid alert markdown callout"
        )
        return [[samples[name] for name in chain.split()]]

    def background_successions(self):
        blocks = [self.full_width(), self.full_width(COLOR), self.multicolumns(COLOR), self.sections(COLOR)[2]]
        # Every succession of two of these blocks, itself included, appears once in this order
        order = (0, 0, 1, 0, 2, 0, 3, 1, 1, 2, 1, 3, 2, 2, 3, 3, 0)
        runs = [[blocks[i] for i in order], [self.full_width(COLOR), self.full_width(OTHER_COLOR)]]
        # The margins chosen in the admin for the bottom of the first block and the top of the second one
        for bottom, top in ((0, 0), (5, 0), (0, 5), (2, 10), (10, 10)):
            runs.append([self.full_width(COLOR, bottom=bottom), self.full_width(COLOR, top=top)])
        return runs

    def nested_blocks(self):
        """Each block inside the containers, whose templates do not add the same wrappers."""
        variants = {"text": self.rich_text_variants(), **self.simple_variants(), "card": self.card_variants()}
        full_width = {**variants, "tabs": self.tabs_variants(), "item_grid": self.item_grid_variants()}
        column = {**variants, "contact_card": {"simple": {"name": "Camille Martin", "role": "Contact"}}}
        # Same templates as in the full width background: a few blocks are enough
        sample = {name: variants[name] for name in ("alert", "callout", "tile", "buttons_list")}

        def content(blocks):
            return self.series([[block(name, next(iter(values.values())))] for name, values in blocks.items()], "text")

        column_block = block("column", {"width": "8", "content": content(column)})
        return [
            [self.full_width(COLOR, content=content(full_width))],
            [self.multicolumns(COLOR, columns=[column_block])],
            [self.side_menu(COLOR, content(sample))],
            [block("tabs", [block("tabs", {"title": "Onglet", "content": content(sample)})])],
        ]

    def body(self):
        parts = {
            "seuls": ("Blocs entre deux textes", self.variant_runs(self.page_variants())),
            "fonds": ("Blocs avec ou sans fond", self.backgrounds()),
            "successions": ("Blocs successifs", self.successions()),
            "fonds-successifs": ("Fonds successifs", self.background_successions()),
            "conteneurs": ("Blocs dans un conteneur", self.nested_blocks()),
        }
        links = "".join(f'<li><a href="#{anchor}">{title}</a></li>' for anchor, (title, _) in parts.items())
        stream = [block("paragraph", f"<ul>{links}</ul>")]
        for anchor, (title, runs) in parts.items():
            stream.append(block("paragraph", f'<h2 id="{anchor}">{title}</h2>'))
            stream += self.series(runs)
        return stream

    # Headers: a page only has one, so each version gets its own page

    def heroes(self):
        text = {"hero_title": "Titre de l’en-tête", "hero_subtitle": PARAGRAPH}
        buttons = [button()["value"]]
        image = image_value(self.assets.image)
        background = {"text_content": text, "buttons": buttons}

        def layout(color):
            return {"top_margin": 5, "bottom_margin": 5, "background_color": color}

        return {
            f"{name}-{version}": block(name, value)
            for name, versions in {
                "hero_text_image": {
                    version: {"text_content": text, "buttons": buttons, "image": image, "layout": layout(color)}
                    for version, color in (("sans-fond", ""), ("avec-fond", COLOR))
                },
                "hero_text_wide_image": {
                    version: {
                        "text_content": text,
                        "buttons": buttons,
                        "image": {"image": image},
                        "layout": layout(color),
                    }
                    for version, color in (("sans-fond", ""), ("avec-fond", COLOR))
                },
                "hero_text_background_image": {
                    "image": {**background, "background_color_or_image": "image", "image": {"image": image}},
                    "couleur": {**background, "background_color_or_image": "color", "background_color": COLOR},
                },
                "old_hero": {
                    "image": {"header_with_title": True, "header_image": image},
                    "couleur": {"header_with_title": True, "header_color_class": COLOR},
                },
            }.items()
            for version, value in versions.items()
        }

    def hero_body(self):
        """A text, then a colored block: what follows a header in practice."""
        return self.series([[self.full_width(COLOR)]])
