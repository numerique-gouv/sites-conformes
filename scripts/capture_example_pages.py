#!/usr/bin/env python3
"""
Captures public pages of sites made with Sites Conformes, as fixtures for the demo pages.

    python scripts/capture_example_pages.py https://sites.beta.gouv.fr/ https://…

Each page is rebuilt from its public HTML (the API is excluded by the robots.txt of the sites) and
added to sites_conformes/core/page_templates/example_pages.json, or updated. The pages are then
created with `manage.py create_demo_pages --slug menu_page example_pages`.

The texts are kept (check that the site is under the open licence), but not the images, which can
have their own rights: only their size is. The authors of quotes and the captions of videos, which
name people, are replaced. The blocks that don't exist in Sites Conformes (extensions of a site)
are listed and left out.
"""

import json
import re
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup, NavigableString, Tag

FIXTURE = Path(__file__).parent.parent / "sites_conformes/core/page_templates/example_pages.json"
RICH_TEXT = {"p", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "hr"}
DEFAULT_IMAGE_SIZE = (1200, 800)
PICTOGRAM_SIZE = (160, 160)
# Nothing is loaded from the video platforms: only the place of the video matters
VIDEO_URL = "about:blank"


def block(block_type, value=None):
    return {"type": block_type, "value": value}


def clean(value: dict) -> dict:
    return {key: item for key, item in value.items() if item not in (None, "", [], False)}


def classes(el: Tag) -> list[str]:
    return el.get("class") or []


def text(el: Tag | None) -> str:
    return " ".join(el.get_text(" ", strip=True).split()) if el else ""


def lines(el: Tag) -> str:
    """Text of an element, with its line breaks."""
    return "".join("\n" if child.name == "br" else child.strip("\r\n ") for child in el.children).strip()


def first_match(pattern: str, el: Tag) -> str | None:
    return next((match[1] for name in classes(el) if (match := re.fullmatch(pattern, name))), None)


class PageCapture:
    def __init__(self, url: str, html: str):
        self.url = url
        self.soup = BeautifulSoup(html, "html.parser")
        # Such as "opens in a new window", added by the templates
        for el in self.soup.select("main .fr-sr-only"):
            el.decompose()
        self.skipped: list[str] = []

    def skip(self, el: Tag) -> list:
        self.skipped.append(f"<{el.name} class=\"{' '.join(classes(el))}\">")
        return []

    # Values shared by several blocks

    def href(self, el: Tag) -> str:
        href = urljoin(self.url, el["href"])
        return "mailto:contact@example.com" if href.startswith("mailto:") else href

    def rich_text(self, elements) -> str:
        """HTML of the elements, without the classes and attributes added by the templates."""
        html = "".join(str(el) for el in elements if not isinstance(el, NavigableString) or el.strip())
        soup = BeautifulSoup(html, "html.parser")
        for el in soup.find_all(True):
            if el.name in ("script", "style", "img"):
                el.decompose()
            elif el.name in ("span", "div"):
                el.unwrap()
            else:
                href = el.get("href")
                el.attrs = {"href": self.href(el)} if href and el.name == "a" else {}
        return str(soup).strip()

    def image(self, el: Tag | None, size=DEFAULT_IMAGE_SIZE) -> dict | None:
        """The real size of the image, in place of the image: the loader makes a placeholder."""
        img = el and (el if el.name == "img" else el.find("img"))
        if not img:
            return None
        width, height = (str(img.get(side) or "") for side in ("width", "height"))
        if width.isdigit() and height.isdigit():
            size = (int(width), int(height))
        return {"image": {"size": list(size)}, "decorative": True, "alt_text": ""}

    def link(self, el: Tag | None) -> dict | None:
        if not el or not el.get("href"):
            return None
        return {"link_type": "external_url", "external_url": self.href(el)}

    def button(self, el: Tag) -> dict:
        names = [name for name in classes(el) if name.startswith("fr-btn")]
        kind = " ".join(name for name in names if "icon" not in name and name not in ("fr-btn--sm", "fr-btn--lg"))
        icon = next((name for name in classes(el) if name.startswith("fr-icon-")), None)
        value = {**(self.link(el) or {}), "text": text(el), "button_type": kind or "fr-btn"}
        if icon:
            side = "fr-btn--icon-right" if "fr-btn--icon-right" in names else "fr-btn--icon-left"
            value.update(icon_class=icon, icon_side=side)
        return value

    def buttons(self, el: Tag | None) -> list[dict]:
        return [block("button", self.button(a)) for a in el.select("a.fr-btn")] if el else []

    def badges(self, el: Tag | None) -> list[dict]:
        return [block("badge", {"text": text(badge)}) for badge in el.select(".fr-badge")] if el else []

    def tags(self, el: Tag | None) -> list[dict]:
        return [block("tag", {"label": text(tag)}) for tag in el.select(".fr-tag")] if el else []

    def layout(self, el: Tag) -> dict:
        color = re.search(r"--background-alt-([\w-]+)", el.get("style") or "")
        margins = {side: first_match(rf"fr-m{side[0]}-(\d+)w", el) for side in ("top", "bottom")}
        return {
            "bg_color_class": color[1] if color else "",
            "bg_image": {"size": [1600, 900]} if "url(" in (el.get("style") or "") else None,
            **{f"{side}_margin": int(margin or 0) for side, margin in margins.items()},
        }

    # Blocks: each method gets the element of the block, whatever is around it

    def component(self, el: Tag) -> list[dict] | None:
        """Block drawn by a component of the DSFR."""
        names = set(classes(el))
        if "fr-tile" in names:
            return [block("tile", self.tile(el))]
        if "fr-card" in names:
            return [block("card", self.card(el))]
        if "fr-callout" in names:
            title = el.select_one(".fr-callout__title")
            icon = first_match(r"(fr-icon-.+)", el)
            button = el.select_one("a.fr-btn")
            value = {
                "title": text(title),
                "heading_tag": title.name if title else None,
                "icon_class": icon,
                "text": self.rich_text(el.select(".fr-callout__text")),
                "button": self.button(button) if button else None,
                "color": first_match(r"fr-callout--(.+)", el),
            }
            return [block("callout", clean(value))]
        if "fr-alert" in names:
            title = el.select_one(".fr-alert__title")
            value = {
                "title": text(title),
                "heading_tag": title.name if title else None,
                "description": " ".join(text(p) for p in el.find_all("p") if p is not title),
                "level": first_match(r"fr-alert--(error|success|info|warning)", el),
            }
            return [block("alert", clean(value))]
        if "fr-highlight" in names:
            return [block("highlight", {"text": self.rich_text(el.children)})]
        if "fr-quote" in names:
            quote = text(el.select_one("blockquote")).strip("«» ")
            image = self.image(el.select_one(".fr-quote__image"), PICTOGRAM_SIZE)
            value = {
                "quote": quote,
                # No name of a real person in the fixtures
                "author_name": "Prénom Nom" if el.select_one(".fr-quote__author") else "",
                "author_title": "Fonction" if text(el.select_one(".fr-quote__source")) else "",
                "image": image and image["image"],
            }
            return [block("quote", clean(value))]
        if "fr-stepper" in names:
            return [block("stepper", self.stepper(el))]
        if "fr-tabs" in names:
            return [block("tabs", self.tabs(el))]
        if "fr-content-media" in names and el.find("img"):
            return [block("image", self.centered_image(el))]
        if "fr-content-media" in names:
            return [block("video", self.video(el))]
        if "fr-btns-group" in names:
            position = first_match(r"(fr-btns-group--(?:center|right))", el)
            return [block("buttons_list", clean({"buttons": self.buttons(el), "position": position}))]
        if names & {"fr-badge-group", "fr-badges-group"}:
            return [block("badges_list", self.badges(el))]
        if "fr-tags-group" in names:
            return [block("tags_list", self.tags(el))]
        return None

    def tile(self, el: Tag) -> dict:
        names = classes(el)
        title = el.select_one(".fr-tile__title")
        value = {
            "title": text(title),
            "heading_tag": title.name if title else None,
            "description": self.rich_text(el.select(".fr-tile__desc")),
            "image": self.image(el.select_one(".fr-tile__img"), PICTOGRAM_SIZE),
            "link": self.link(title and title.find("a")),
            "detail_text": text(el.select_one(".fr-tile__detail")),
            "is_small": "fr-tile--sm" in names,
            "grey_background": "fr-tile--grey" in names,
            "no_background": "fr-tile--no-background" in names,
            "no_border": "fr-tile--no-border" in names,
            "shadow": "fr-tile--shadow" in names,
            "is_horizontal": "fr-tile--horizontal" in names,
        }
        start = el.select_one(".fr-tile__start")
        if details := self.details(start):
            value["top_detail_badges_tags"] = details
        return clean(value)

    def details(self, el: Tag | None) -> list[dict]:
        if badges := self.badges(el):
            return [block("badges", badges)]
        if tags := self.tags(el):
            return [block("tags", tags)]
        return []

    def card(self, el: Tag) -> dict:
        names = classes(el)
        title = el.select_one(".fr-card__title")
        img = el.select_one(".fr-card__header img")
        start, end = el.select_one(".fr-card__start"), el.select_one(".fr-card__end")
        value = {
            "title": text(title),
            "heading_tag": title.name if title else None,
            "description": self.rich_text(el.select(".fr-card__desc")),
            "image": self.image(img),
            "image_badge": self.badges(el.select_one(".fr-card__header")),
            "link": self.link(title and title.find("a")),
            "top_detail_text": text(start.select_one(".fr-card__detail") if start else None),
            "top_detail_badges_tags": self.details(start),
            "bottom_detail_text": text(end.select_one(".fr-card__detail") if end else None),
            "grey_background": "fr-card--grey" in names,
            "no_background": "fr-card--no-background" in names,
            "no_border": "fr-card--no-border" in names,
            "shadow": "fr-card--shadow" in names,
        }
        if "fr-card--horizontal" in names:
            value["image_ratio"] = first_match(r"(fr-card--horizontal-(?:tier|half))", el)
        elif img:
            value["image_ratio"] = first_match(r"(fr-ratio-.+)", img)
        if buttons := self.buttons(el.select_one(".fr-card__footer")):
            value["call_to_action"] = [block("buttons", buttons)]
        return clean(value)

    def stepper(self, el: Tag) -> dict:
        title, steps = el.select_one(".fr-stepper__title"), el.select_one(".fr-stepper__steps")
        label = " ".join(" ".join(title.find_all(string=True, recursive=False)).split())
        return {
            "title": label,
            "heading_tag": title.name,
            "total": int(steps["data-fr-steps"]),
            "current": int(steps["data-fr-current-step"]),
            "steps": [
                block("step", {"title": text(dt), "detail": lines(dt.find_next_sibling("dd"))})
                for dt in el.select("dl dt")
            ],
        }

    def tabs(self, el: Tag) -> list[dict]:
        titles = [text(tab) for tab in el.select(".fr-tabs__tab")]
        panels = el.select(".fr-tabs__panel")
        return [
            block("tabs", {"title": title, "content": self.stream(panel)})
            for title, panel in zip(titles, panels, strict=True)
        ]

    def centered_image(self, figure: Tag) -> dict:
        title = figure.find_previous_sibling(re.compile("h[2-6]"))
        caption = figure.select_one(".fr-content-media__caption")
        return clean(
            {
                "title": text(title),
                "heading_tag": title.name if title else None,
                "image": self.image(figure),
                "width": first_match(r"(fr-content-media--(?:sm|lg))", figure),
                "image_ratio": first_match(r"(fr-ratio-.+)", figure.find("img")),
                "caption": text(caption),
            }
        )

    def video(self, figure: Tag) -> dict:
        caption = figure.select_one(".fr-content-media__caption")
        media = figure.select_one("iframe, [class*='fr-ratio-']")
        return clean(
            {
                "title": text(figure.find_previous_sibling(re.compile("h[2-6]"))) or "Vidéo",
                "caption": "Légende de la vidéo" if text(caption) else "",
                "url": VIDEO_URL,
                "width": first_match(r"(fr-content-media--(?:sm|lg))", figure),
                "video_ratio": media and first_match(r"(fr-ratio-.+)", media),
            }
        )

    def image_and_text(self, el: Tag) -> list[dict]:
        columns = el.select_one(".fr-grid-row").find_all("div", recursive=False)
        image_column = next(column for column in columns if column.find("img"))
        text_column = next(column for column in columns if column is not image_column)
        link = text_column.select_one("a.fr-link")
        content = [c for c in text_column.children if not (isinstance(c, Tag) and link and link in c.descendants)]
        value = {
            "image": self.image(image_column),
            "image_side": "left" if image_column is columns[0] else "right",
            "image_ratio": first_match(r"fr-col-(?:sm|md)-(\d+)", image_column),
            "text": self.rich_text(content),
            "link": {**(self.link(link) or {}), "text": text(link)} if link else None,
        }
        return [block("imageandtext", clean(value))]

    def text_cta(self, el: Tag) -> list[dict]:
        group = el.select_one(".fr-btns-group")
        content = [c for c in el.children if not (isinstance(c, Tag) and group and group in (c, *c.descendants))]
        value = {"text": self.rich_text(content)}
        if buttons := self.buttons(group):
            value["cta_buttons"] = [block("buttons", buttons)]
        return [block("text_cta", value)]

    def accordions(self, el: Tag) -> list[dict]:
        title = el.find("h2")
        items = [block("title", text(title))] if title else []
        for section in el.select(".fr-accordion"):
            content = section.select_one(".fr-collapse")
            button = section.select_one(".fr-accordion__btn")
            items.append(block("accordion", {"title": text(button), "content": self.rich_text(content.children)}))
        return [block("accordions", items)]

    def item_grid(self, el: Tag) -> list[dict]:
        row = el.select_one(".fr-grid-row")
        columns = row.find_all("div", recursive=False)
        value = {
            "column_width": first_match(r"fr-col-md-(\d+)", columns[0]),
            "horizontal_align": first_match(r"fr-grid-row--(left|center|right)", row),
            "vertical_align": first_match(r"fr-grid-row--(top|middle|bottom)", row),
            "items": [item for column in columns for item in self.stream(column)],
        }
        return [block("item_grid", clean(value))]

    def recent_entries(self, el: Tag, block_type: str) -> list[dict]:
        page_field, page = {
            "blog_recent_entries": ("blog", "blog_index"),
            "events_recent_entries": ("index_page", "events_index"),
        }[block_type]
        title = el.find(re.compile("h[2-5]"))
        value = {
            "title": text(title),
            "heading_tag": title.name if title else "h2",
            page_field: {"ref": page},
            "entries_count": len(el.select(".fr-card")),
        }
        return [block(block_type, value)]

    def multicolumns(self, el: Tag) -> list[dict]:
        rows = el.select_one(".fr-container").find_all("div", class_="fr-grid-row", recursive=False)
        title = el.select_one(".fr-container").find(re.compile("h[2-6]"), recursive=False)
        if len(rows) > 1:
            title = rows[0].find(re.compile("h[2-6]"))
        columns = []
        for column in rows[-1].find_all("div", recursive=False):
            width = first_match(r"fr-col-lg-(\d+)", column)
            content = self.stream(column)
            if width:
                columns.append(block("column", {"width": width, "content": content}))
            else:
                columns.extend(content)
        value = {**self.layout(el), "title": text(title), "columns": columns}
        if title:
            value["heading_tag"] = title.name
        return [block("multicolumns", value)]

    def background(self, el: Tag) -> list[dict]:
        return [
            block("fullwidthbackground", {**self.layout(el), "content": self.stream(el.select_one(".fr-container"))})
        ]

    def background_with_sidemenu(self, el: Tag) -> list[dict]:
        _, main = el.select_one(".fr-grid-row").find_all("div", recursive=False)
        value = {
            **self.layout(el),
            "main_content": self.stream(main),
            "sidemenu_title": text(el.select_one(".fr-sidemenu__title")),
            "sidemenu_content": [block("pagetree", {"page": {"ref": "parent"}})],
        }
        return [block("fullwidthbackgroundwithsidemenu", value)]

    def named(self, el: Tag, name: str) -> list[dict]:
        """Block whose wrapper has its name, such as `cmsfr-block-card` or `block-card`."""
        name = name.replace("-", "_")
        if name in ("full_width_background", "fullwidthbackground"):
            return self.background(el)
        if name == "full_width_background_with_sidemenu":
            return self.background_with_sidemenu(el)
        if name == "multicolumns":
            return self.multicolumns(el)
        if name in ("image_and_text", "imageandtext"):
            return self.image_and_text(el)
        if name in ("text_cta", "text_and_cta"):
            return self.text_cta(el.select_one(".cmsfr-block-text-and-cta") or el)
        if name == "item_grid":
            return self.item_grid(el)
        if name == "accordions":
            return self.accordions(el)
        if name in ("blog_recent_entries", "events_recent_entries"):
            return self.recent_entries(el, name)
        if name == "anchor":
            anchor = el.find(id=True)
            return [block("anchor", {"anchor_id": anchor["id"]})] if anchor else []
        if name == "separator":
            line = el.find("hr") or el.find("div") or el
            margins = {side: int(first_match(rf"fr-[mp]{side[0]}-(\d+)w", line) or 3) for side in ("top", "bottom")}
            return [block("separator", {f"{side}_margin": margin for side, margin in margins.items()})]
        if name == "subpageslist":
            return [block("subpageslist")]
        if name == "link" and (link := el.select_one("a.fr-link")):
            return [block("link", {**(self.link(link) or {}), "text": text(link)})]
        if name == "iframe" and (iframe := el.find("iframe")):
            value = {
                "title": iframe.get("title") or "Iframe",
                "height": int(re.sub(r"\D.*", "", iframe.get("height") or "") or 450),
            }
            return [
                block("html", f'<div style="height: {value["height"]}px; background: #ddd">{value["title"]}</div>')
            ]
        if name in ("paragraph", "text", "markdown", "title"):
            return self.stream(el)
        if name in ("image", "video", "card", "tile", "callout", "alert", "highlight", "quote", "stepper", "tabs") or (
            name in ("buttons_list", "badges_list", "tags_list")
        ):
            return self.stream(el)
        return self.skip(el)

    def stream(self, parent: Tag) -> list[dict]:
        """Blocks found in an element. The texts next to each other are a single block."""
        blocks: list[dict] = []
        texts: list[Tag] = []

        def flush():
            if html := self.rich_text(texts):
                blocks.append(block("text", html))
            texts.clear()

        children = [el for el in parent.children if isinstance(el, Tag)]
        for i, el in enumerate(children):
            # The title of an image is part of its block
            if i + 1 < len(children) and "fr-content-media" in classes(children[i + 1]) and el.name.startswith("h"):
                continue
            if el.name in RICH_TEXT and not any(
                name.startswith(("fr-btns", "fr-tags", "fr-badge")) for name in classes(el)
            ):
                texts.append(el)
                continue
            flush()
            name = next(
                (match[1] for c in classes(el) if (match := re.fullmatch(r"(?:cmsfr-)?block-([a-z_-]+)", c))), None
            )
            if name:
                blocks += self.named(el, name)
            elif (component := self.component(el)) is not None:
                blocks += component
            elif el.name in ("div", "nav", "section"):
                blocks += self.stream(el)
            elif el.name not in ("script", "style", "br"):
                self.skip(el)
        flush()
        return blocks

    # Page

    def hero(self, el: Tag) -> list[dict]:
        title = el.find("h1")
        value = {
            "text_content": {"hero_title": text(title), "hero_subtitle": self.rich_text(el.select("p.fr-text--lg"))},
            "buttons": [self.button(a) for a in el.select(".cmsfr-hero-btns a.fr-btn")],
        }
        margins = el.select_one("[class*='fr-mt-'], [class*='fr-mb-']")
        layout = self.layout(el) | (
            {k: v for k, v in self.layout(margins).items() if "margin" in k} if margins else {}
        )
        layout = {
            "background_color": layout["bg_color_class"],
            "top_margin": layout["top_margin"],
            "bottom_margin": layout["bottom_margin"],
        }
        figure, media = el.select_one("figure"), el.select_one(".cmsfr-hero-media img, .fr-col-md-6 img")
        if figure:
            img = figure.find("img")
            value["text_content"]["position"] = "bottom" if el.select_one(".cmsfr-order__2") else "top"
            value["layout"] = layout
            value["image"] = {
                "image": self.image(img, (1600, 450)),
                "image_positioning": first_match(r"cmsfr-image-focus-(top|bottom|left|right)", img) or "bottom",
                "image_width": first_match(r"(fr-content-media--(?:sm|lg))", figure) or "",
                "image_ratio": first_match(r"(fr-ratio-.+)", img) or "fr-ratio-32x9",
            }
            return [block("hero_text_wide_image", value)]
        if media:
            value["text_content"]["position"] = "right" if el.select_one(".cmsfr-order__2") else "left"
            value["layout"] = layout
            value["image"] = self.image(media)
            value["image_format"] = first_match(r"(fr-responsive-img--.+)", media) or ""
            return [block("hero_text_image", value)]
        if "cmsfr-hero" in classes(el) and title and el.select_one("[class*='cmsfr-text-content--']"):
            content = el.select_one("[class*='cmsfr-text-content--']")
            position = first_match(r"cmsfr-text-content--(left|right)", content)
            has_image = "url(" in (el.get("style") or "")
            value["text_content"]["position"] = position or ""
            value["background_color_or_image"] = "image" if has_image else "color"
            value["background_color"] = layout["background_color"]
            value["image"] = {
                "image": {"image": {"size": [1920, 800]}, "decorative": True, "alt_text": ""} if has_image else None,
                "image_mask": "darken" if "cmsfr-background-dark" in classes(el) else "",
                "background_format": first_match(r"fr-ratio-(32x9|16x9)", el) or "",
            }
            return [block("hero_text_background_image", clean(value))]
        content = el.select_one(".fr-col, .fr-col-12")
        texts = [p for p in content.find_all("p") if not p.find_parent(class_="fr-btns-group")] if content else []
        value = {
            "header_with_title": bool(title),
            "header_image": {"image": {"size": [1200, 350]}, "decorative": True, "alt_text": ""},
            "header_large": "cmsfr-hero-large" in classes(el),
            "header_darken": "cmsfr-background-dark" in classes(el),
            "header_cta_text": self.rich_text(texts),
            "header_cta_buttons": self.buttons(content),
        }
        if "url(" not in (el.get("style") or ""):
            value["header_image"] = None
            value["header_color_class"] = layout["background_color"]
        return [block("old_hero", clean(value))]

    def capture(self) -> dict:
        main = self.soup.find("main")
        children = [el for el in main.children if isinstance(el, Tag)]
        hero, body, title = [], [], text(self.soup.title).split(" — ")[0]
        for el in children:
            names = classes(el)
            if not hero and not body and "min-height" in (el.get("style") or ""):
                hero = self.hero(el)
            elif "fr-pt-4w" in names:  # breadcrumb and title of the page
                title = text(el.find("h1")) or title
            elif el.select_one(".fr-share") or el.name in ("script", "style") or "fr-modal" in names:
                continue
            else:
                wrapper = BeautifulSoup("<div></div>", "html.parser").div
                wrapper.append(el)
                body += self.stream(wrapper)
        # Outside of the containers, the rich texts have another name
        body = [block("paragraph", item["value"]) if item["type"] == "text" else item for item in body]
        return {"source_url": self.url, "title": title, "hero": hero, "body": body}


def slug_of(url: str) -> str:
    parts = urlsplit(url)
    site = re.sub(r"^www\.|(\.beta)?\.gouv\.fr$", "", parts.netloc)
    name = unquote(parts.path).strip("/").split("/")[-1] or "accueil"
    return re.sub(r"[^a-z0-9]+", "-", f"{site}-{strip_accents(name)}".lower()).strip("-")


def strip_accents(value: str) -> str:
    return unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()


def main(urls: list[str]) -> None:
    pages = json.loads(FIXTURE.read_text()) if FIXTURE.exists() else {}
    for i, url in enumerate(urls):
        if i:
            time.sleep(1)
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (fixtures)"})
        with urllib.request.urlopen(request, timeout=20) as response:  # nosec B310
            capture = PageCapture(url, response.read().decode())
        page = capture.capture()
        pages[slug_of(url)] = page
        print(
            f"{slug_of(url)}: {len(page['body'])} blocs", *(f"  ignoré : {name}" for name in capture.skipped), sep="\n"
        )
    FIXTURE.write_text(json.dumps(pages, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:] or sys.exit(__doc__))
