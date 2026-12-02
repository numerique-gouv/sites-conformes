import warnings

from django.core.paginator import Paginator
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.http import HttpRequest, HttpResponse
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import get_language, gettext_lazy as _
from icalendar import Calendar, Event, vText
from modelcluster.fields import ParentalKey, ParentalManyToManyField
from modelcluster.tags import ClusterTaggableManager
from taggit.models import TaggedItemBase
from wagtail.admin.panels import FieldPanel, FieldRowPanel, MultiFieldPanel
from wagtail.api import APIField
from wagtail.contrib.routable_page.models import RoutablePageMixin, path
from wagtail.models.i18n import Locale
from wagtail.search import index

from sites_conformes.blog.abstract import AbstractAuthoredIndexPage
from sites_conformes.blog.models import PersonSerializer
from sites_conformes.core.abstract import SitesConformesBasePage
from sites_conformes.core.models import Category, CategorySerializer, CmsDsfrConfig
from sites_conformes.events.forms import EventSearchForm


class EventsIndexPage(AbstractAuthoredIndexPage):
    posts_per_page = models.PositiveSmallIntegerField(
        default=10,
        validators=[MaxValueValidator(100), MinValueValidator(1)],
        verbose_name=_("Events per page"),
    )

    filter_by_source = models.BooleanField(
        _("Filter by source"), help_text=_("The source is the organization of the event author"), default=False
    )

    tagged_title = _("Events tagged with %(tag)s")
    in_category_title = _("Events in category %(category)s")
    authored_by_title = _("Events created by")
    breadcrumb_shows_taxonomy = False

    settings_panels = SitesConformesBasePage.settings_panels + [
        FieldPanel("posts_per_page"),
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

    subpage_types = ["sites_conformes_events.EventEntryPage"]

    class Meta:
        verbose_name = _("Event calendar index")

    @property
    def filter_locale(self):
        return Locale.objects.get(language_code=get_language())

    @property
    def posts(self):
        # Get list of event pages that are descendants of this page
        today = timezone.now().date()
        entries = (
            EventEntryPage.objects.descendant_of(self)
            .live()
            .filter(event_date_end__date__gte=today)
            .order_by("event_date_start")
            .select_related("owner")
            .prefetch_related("tags", "categories", "date__year")
        )
        return entries

    @property
    def past_events(self):
        today = timezone.now().date()
        entries = (
            EventEntryPage.objects.descendant_of(self)
            .live()
            .filter(event_date_end__date__lte=today)
            .order_by("-event_date_start")
            .select_related("owner")
            .prefetch_related("tags", "categories", "date__year")
        )
        return entries

    def apply_extra_filters(self, request, posts, context, extra_title):
        form = EventSearchForm(request.GET)
        form.is_valid()
        # Invalid dates are left out of cleaned_data, so they are ignored (and the error is shown on the field)
        date_from = form.cleaned_data.get("date_from")
        if date_from:
            posts = posts.filter(event_date_end__date__gte=date_from)
            context["current_date_from"] = date_from

        date_to = form.cleaned_data.get("date_to")
        if date_to:
            posts = posts.filter(event_date_start__date__lte=date_to)
            context["current_date_to"] = date_to

        # Other active filters, kept as hidden fields in the date filter form
        context["preserved_filters"] = [
            (name, request.GET[name]) for name in ("tag", "category", "author", "source") if request.GET.get(name)
        ]

        context["form"] = form
        return posts, extra_title

    @path("ical/")
    def ical_view(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        """
        Render the full calendar as an iCal file
        """
        cal = Calendar()

        cms_settings = CmsDsfrConfig.for_request(request=request)
        site_name = cms_settings.site_title
        language_code = get_language()

        # See https://www.kanzaki.com/docs/ical/prodid.html
        prodid = [
            "-",
            f"{site_name} – {self.title}",
            "Sites Conformes",
            language_code.upper(),
        ]

        cal.add("prodid", "//".join(prodid))
        cal.add("version", "2.0")

        dtstamp = timezone.now()
        for entry in self.posts:
            event = entry.ical_event(dtstamp)
            cal.add_component(event)

        response = HttpResponse(cal.to_ical(), content_type="text/calendar")
        response["Content-Disposition"] = f'attachment; filename="{slugify(site_name)}.ics"'
        return response

    @path("archives/")
    def archives_view(self, request):
        extra_title = _("Past events")

        past_events = self.past_events

        year = request.GET.get("year")
        if year:
            past_events = past_events.filter(event_date_start__year=year)
            extra_title = _("Events published in %(year)s") % {"year": year}
            year = int(year)

        extra_breadcrumbs = {
            "links": [
                {"url": self.get_url(), "title": self.title},
            ],
            "current": extra_title,
        }
        # Pagination
        page_number = request.GET.get("page")
        page_size = self.posts_per_page

        paginator = Paginator(past_events, page_size)  # Show <page_size> posts per page
        past_events = paginator.get_page(page_number)

        return self.render(
            request,
            context_overrides={
                "extra_title": extra_title,
                "extra_breadcrumbs": extra_breadcrumbs,
                "posts": past_events,
                "years": sorted(set(self.past_events.values_list("event_date_start__year", flat=True)), reverse=True),
                "paginator": paginator,
                "current_year": year,
            },
            template="sites_conformes_events/events_archive_page.html",
        )


class EventEntryPage(RoutablePageMixin, SitesConformesBasePage):
    tags = ClusterTaggableManager(through="TagEventEntryPage", blank=True)

    categories = ParentalManyToManyField(
        "sites_conformes_core.Category",
        through="CategoryEventEntryPage",
        blank=True,
        verbose_name=_("Categories"),
    )

    date = models.DateTimeField(verbose_name=_("Post date"), default=timezone.now)
    event_date_start = models.DateTimeField(verbose_name=_("Event start date"), default=timezone.now)
    event_date_end = models.DateTimeField(verbose_name=_("Event end date"), default=timezone.now)

    location = models.CharField(max_length=200, verbose_name=_("Location"), blank=True, null=True)
    registration_url = models.URLField(
        verbose_name=_("Registration URL"),
        help_text=_("Max length: 2000 characters."),
        max_length=2000,
        blank=True,
        null=True,
    )

    authors = ParentalManyToManyField(
        "sites_conformes_blog.Person", blank=True, help_text=_("Author entries can be created in Snippets > Persons")
    )

    parent_page_types = ["sites_conformes_events.EventsIndexPage"]
    subpage_types = []

    search_fields = SitesConformesBasePage.search_fields + [
        index.RelatedFields("categories", [index.SearchField("name")]),
        index.SearchField("event_date_start"),
        index.SearchField("event_date_end"),
        index.SearchField("location"),
        index.SearchField("registration_url"),
    ]

    settings_panels = SitesConformesBasePage.settings_panels + [
        FieldPanel("authors"),
        FieldPanel("date"),
        MultiFieldPanel(
            [
                FieldRowPanel(
                    [
                        FieldPanel("event_date_start"),
                        FieldPanel("event_date_end"),
                    ],
                    classname="label-above",
                ),
                FieldPanel("location"),
                FieldPanel("registration_url"),
            ],
            _("Event date and place"),
        ),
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
        APIField("event_categories", serializer=CategorySerializer(many=True, source="categories")),
        APIField("authors", serializer=PersonSerializer(many=True)),
        APIField("event_date_start"),
        APIField("event_date_end"),
        APIField("location"),
        APIField("registration_url"),
        APIField("go_live_at"),
        APIField("expire_at"),
    ]

    @property
    def event_categories(self):
        warnings.warn(
            "EventEntryPage.event_categories is deprecated and will be removed in the next major version:"
            " use categories instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.categories

    def get_absolute_url(self):
        return self.url

    def ical_event(self, dtstamp=None):
        """
        Formats the event as an iCalendar event
        """
        if not dtstamp:
            dtstamp = timezone.now()

        event = Event()
        event.add("summary", self.title)
        event.add("dtstart", self.event_date_start)
        event.add("dtend", self.event_date_end)
        event.add("dtstamp", dtstamp)
        event.add("uid", str(self.pk))
        event["location"] = vText(self.location)

        return event

    @path("ical/")
    def ical_view(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        """
        Render the event as an iCal file
        """
        cal = Calendar()

        cms_settings = CmsDsfrConfig.for_request(request=request)
        site_name = cms_settings.site_title
        language_code = get_language()

        title = f"{site_name} – {self.title}"

        # See https://www.kanzaki.com/docs/ical/prodid.html for format
        prodid = [
            "-",
            title,
            "Sites Conformes",
            language_code.upper(),
        ]

        cal.add("prodid", "//".join(prodid))
        cal.add("version", "2.0")

        event = self.ical_event()
        cal.add_component(event)

        response = HttpResponse(cal.to_ical(), content_type="text/calendar")
        response["Content-Disposition"] = f'attachment; filename="{slugify(title)}.ics"'
        return response

    class Meta:
        verbose_name = _("Event page")


class TagEventEntryPage(TaggedItemBase):
    content_object = ParentalKey("EventEntryPage", related_name="event_entry_tags")  # type: ignore


class CategoryEventEntryPage(models.Model):
    category = models.ForeignKey(Category, related_name="+", verbose_name=_("Category"), on_delete=models.CASCADE)
    page = ParentalKey("EventEntryPage", related_name="event_entry_categories")  # type: ignore
    panels = [FieldPanel("category")]

    def __str__(self):
        return self.category
