import warnings

import swapper
from django.contrib.auth import get_user_model
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import BooleanField, Count
from django.db.models.expressions import F
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import feedgenerator, timezone
from django.utils.translation import gettext_lazy as _
from modelcluster.fields import ParentalKey, ParentalManyToManyField
from modelcluster.tags import ClusterTaggableManager
from rest_framework import serializers
from taggit.models import TaggedItemBase
from unidecode import unidecode
from wagtail.admin.panels import FieldPanel, FieldRowPanel, MultiFieldPanel, TitleFieldPanel
from wagtail.admin.widgets.slug import SlugInput
from wagtail.api import APIField
from wagtail.contrib.routable_page.models import path
from wagtail.images import get_image_model_string
from wagtail.models import Orderable
from wagtail.search import index
from wagtail.snippets.models import register_snippet

from sites_conformes.blog.abstract import AbstractAuthoredIndexPage
from sites_conformes.core.abstract import SitesConformesBasePage
from sites_conformes.core.models import Category, CategorySerializer

User = get_user_model()


@register_snippet
class Organization(Orderable):
    name = models.CharField(_("Name"), max_length=255)
    slug = models.SlugField(max_length=80)

    panels = [
        TitleFieldPanel("name"),
        FieldPanel("slug", widget=SlugInput),
    ]

    api_fields = [
        APIField("name"),
        APIField("slug"),
    ]

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = _("Organization")


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ("id", "name", "slug")


@register_snippet
class Person(Orderable):
    name = models.CharField(_("Name"), max_length=255)
    role = models.CharField(_("Role"), max_length=255)
    organization = models.ForeignKey("Organization", null=True, on_delete=models.SET_NULL)
    contact_info = models.CharField(_("Contact info"), max_length=500, blank=True)
    image = models.ForeignKey(
        get_image_model_string(), null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    panels = [
        FieldPanel("name"),
        FieldPanel("role"),
        FieldPanel("organization"),
        FieldPanel("contact_info"),
        FieldPanel("image"),
    ]

    api_fields = [
        APIField("name"),
        APIField("role"),
        APIField("organization", serializer=OrganizationSerializer()),
        APIField("contact_info"),
        APIField("image"),
    ]

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = _("Person")


class PersonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Person
        fields = ("id", "name", "role", "organization", "contact_info", "image")
        depth = 1


class BlogIndexPage(AbstractAuthoredIndexPage):
    posts_per_page = models.PositiveSmallIntegerField(
        default=10,
        validators=[MaxValueValidator(100), MinValueValidator(1)],
        verbose_name=_("Posts per page"),
    )

    feed_posts_limit = models.PositiveSmallIntegerField(
        default=20,
        validators=[MaxValueValidator(100), MinValueValidator(1)],
        verbose_name=_("Post limit in the RSS/Atom feeds"),
    )

    filter_by_source = models.BooleanField(
        _("Filter by source"), help_text=_("The source is the organization of the post author"), default=False
    )

    tagged_title = _("Posts tagged with %(tag)s")
    in_category_title = _("Posts in category %(category)s")
    authored_by_title = _("Posts written by")
    tags_route = "tags_list"
    categories_route = "categories_list"

    settings_panels = SitesConformesBasePage.settings_panels + [
        FieldPanel("posts_per_page"),
        FieldPanel("feed_posts_limit"),
        MultiFieldPanel(
            [
                FieldPanel("filter_by_category"),
                FieldPanel("filter_categories"),
                FieldPanel("filter_by_tag"),
                FieldPanel("filter_by_author"),
                FieldPanel("filter_by_source"),
            ],
            heading=_("Show filters"),
        ),
    ]

    subpage_types = [swapper.get_model_name("sites_conformes_blog", "BlogEntryPage")]

    class Meta:
        verbose_name = _("Blog index")

    @property
    def posts(self):
        # Get list of blog pages that are descendants of this page
        BlogEntryPage = swapper.load_model("sites_conformes_blog", "BlogEntryPage")
        posts = BlogEntryPage.objects.descendant_of(self).live()
        posts = posts.order_by("-date").select_related("owner").prefetch_related("tags", "categories", "date__year")
        return posts

    def apply_extra_filters(self, request, posts, context, extra_title):
        year = request.GET.get("year")
        if year:
            posts = posts.filter(date__year=year)
            extra_title = _("Posts published in %(year)s") % {"year": year}
        context["year"] = year
        return posts, extra_title

    def list_categories(self) -> list:
        posts = self.posts.specific()
        return (
            posts.values(
                cat_slug=F("categories__slug"),
                cat_name=F("categories__name"),
            )
            .annotate(cat_count=Count("cat_slug"))
            .filter(cat_count__gte=1)
            .order_by("-cat_count")
        )

    def list_tags(self, min_count: int = 1) -> list:
        posts = self.posts.specific()
        return (
            posts.values(tag_name=F("tags__name"), tag_slug=F("tags__slug"))
            .annotate(tag_count=Count("tag_slug"))
            .filter(tag_count__gte=min_count)
            .order_by("-tag_count")
        )

    @property
    def show_filters(self) -> bool | BooleanField:
        return self.filter_by_category or self.filter_by_tag or self.filter_by_author or self.filter_by_source

    def feed_posts(self, feed, request):
        """
        Returns the posts for a RSS or ATOM feed relative to the parameters
        """
        posts = self.posts

        category = request.GET.get("category")
        if category:
            category = get_object_or_404(Category, slug=category, locale=self.locale)
            posts = posts.filter(categories=category)

        limit = int(request.GET.get("limit", self.feed_posts_limit))
        posts = posts[:limit]

        for post in posts:
            feed.add_item(
                post.title,
                post.full_url,
                pubdate=post.date,
                description=post.search_description,
            )

        return feed

    @path("rss/", name="rss_feed")
    def rss_view(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        """
        Return the current blog as a RSS feed
        """

        if self.seo_title:
            title = self.seo_title
        else:
            title = self.title

        feed = feedgenerator.Rss201rev2Feed(
            title=title,
            link=self.full_url,
            description=self.search_description,
            language=self.locale.language_code,
            feed_url=f"{self.full_url}{self.reverse_subpage('rss_feed')}",
        )
        feed = self.feed_posts(feed, request)

        response = HttpResponse(feed.writeString("UTF-8"), content_type="application/xml")
        return response

    @path("atom/", name="atom_feed")
    def atom_view(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        """
        Return the current blog as an Atom feed
        """

        if self.seo_title:
            title = self.seo_title
        else:
            title = self.title

        feed = feedgenerator.Atom1Feed(
            title=title,
            link=self.full_url,
            description=self.search_description,
            language=self.locale.language_code,
            feed_url=f"{self.full_url}{self.reverse_subpage('atom_feed')}",
        )
        feed = self.feed_posts(feed, request)

        response = HttpResponse(feed.writeString("UTF-8"), content_type="application/xml")
        return response

    @path("categories/", name="categories_list")
    def categories_list(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        extra_title = _("Categories")
        categories = self.list_categories()

        extra_breadcrumbs = {
            "links": [
                {"url": self.get_url(), "title": self.title},
            ],
            "current": _("Categories"),
        }

        return self.render(
            request,
            context_overrides={
                "categories": categories,
                "page": self,
                "extra_title": extra_title,
                "extra_breadcrumbs": extra_breadcrumbs,
            },
            template="sites_conformes_blog/categories_list_page.html",
        )

    @path("tags/", name="tags_list")
    def tags_list(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        extra_title = _("Tags")
        tags = self.list_tags()

        tags_by_first_letter = {}
        for tag in tags:
            first_letter = unidecode(tag["tag_slug"][0].upper())
            if first_letter not in tags_by_first_letter:
                tags_by_first_letter[first_letter] = []
            tags_by_first_letter[first_letter].append(tag)

        extra_breadcrumbs = {
            "links": [
                {"url": self.get_url(), "title": self.title},
            ],
            "current": _("Tags"),
        }

        return self.render(
            request,
            context_overrides={
                "sorted_tags": tags_by_first_letter,
                "page": self,
                "extra_title": extra_title,
                "extra_breadcrumbs": extra_breadcrumbs,
            },
            template="sites_conformes_blog/tags_list_page.html",
        )


class AbstractBlogEntryPage(SitesConformesBasePage):
    """
    Base class of the swappable blog entry model (setting ``SF_BLOGENTRYPAGE_MODEL``).

    Declare ``tags``, ``categories`` and their through models on the concrete subclass,
    as ``BlogEntryPage`` does below.
    """

    date = models.DateTimeField(verbose_name=_("Post date"), default=timezone.now)
    authors = ParentalManyToManyField(
        "sites_conformes_blog.Person", blank=True, help_text=_("Author entries can be created in Snippets > Persons")
    )

    search_fields = SitesConformesBasePage.search_fields + [
        index.FilterField("date"),
        index.RelatedFields("categories", [index.SearchField("name")]),
    ]

    parent_page_types = ["sites_conformes_blog.BlogIndexPage"]
    subpage_types = []

    settings_panels = SitesConformesBasePage.settings_panels + [
        FieldPanel("authors"),
        FieldPanel("date"),
        MultiFieldPanel(
            [
                FieldRowPanel(
                    [
                        FieldPanel("go_live_at"),
                        FieldPanel("expire_at"),
                    ],
                    classname="label-above",
                ),
            ],
            _("Scheduled publishing"),
            classname="publishing",
        ),
        MultiFieldPanel(
            [
                FieldPanel("categories"),
                FieldPanel("tags"),
            ],
            heading=_("Tags and Categories"),
        ),
    ]

    api_fields = SitesConformesBasePage.api_fields + [
        APIField("tags"),
        APIField("blog_categories", serializer=CategorySerializer(many=True, source="categories")),
        APIField("authors", serializer=PersonSerializer(many=True)),
        APIField("go_live_at"),
        APIField("expire_at"),
    ]

    @property
    def blog_categories(self):
        warnings.warn(
            "BlogEntryPage.blog_categories is deprecated and will be removed in the next major version:"
            " use categories instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.categories

    def get_absolute_url(self):
        return self.url

    def get_template(self, request, *args, **kwargs):
        # Wagtail derives ``template`` from the concrete model's app label;
        # fall back to the shipped template when the subclass app has none.
        return [self.template, "sites_conformes_blog/blog_entry_page.html"]

    class Meta:
        abstract = True


class BlogEntryPage(AbstractBlogEntryPage):
    class Meta:
        verbose_name = _("Blog page")
        swappable = swapper.swappable_setting("sites_conformes_blog", "BlogEntryPage")

    if not swapper.is_swapped("sites_conformes_blog", "BlogEntryPage"):
        # A swapped project declares its own tags, categories and through models (see AbstractBlogEntryPage);
        # declaring ours against the swapped-in model would register phantom child relations on it.
        tags = ClusterTaggableManager(through="TagEntryPage", blank=True)
        categories = ParentalManyToManyField(
            "sites_conformes_core.Category",
            through="CategoryEntryPage",
            blank=True,
            verbose_name=_("Categories"),
        )


if not swapper.is_swapped("sites_conformes_blog", "BlogEntryPage"):

    class CategoryEntryPage(models.Model):
        category = models.ForeignKey(Category, related_name="+", verbose_name=_("Category"), on_delete=models.CASCADE)
        page = ParentalKey(BlogEntryPage, related_name="entry_categories")  # type: ignore
        panels = [FieldPanel("category")]

        def __str__(self):
            return self.category

    class TagEntryPage(TaggedItemBase):
        content_object = ParentalKey(BlogEntryPage, related_name="entry_tags")  # type: ignore
