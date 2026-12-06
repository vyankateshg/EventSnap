"""
Template tags used by the dashboard sidebars.

    {% load dashboard_tags %}
    {% nav_link 'events:event_list' 'My Events' 'bi-calendar-event' match='events:event_detail' %}
    {% nav_soon 'Public Gallery' 'bi-images' %}

The active item is worked out from the URL being served, so pages never
have to pass an "active" flag.
"""

from django import template
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag(takes_context=True)
def nav_link(context, url_name, label, icon="bi-circle", match="", badge=None):
    """
    url_name: URL name to link to (it must not need arguments).
    match:    comma-separated URL names that should also highlight this item.
    badge:    optional number shown on the right; hidden when empty or 0.
    """

    request = context.get("request")
    resolver_match = getattr(request, "resolver_match", None)
    current = getattr(resolver_match, "view_name", "") or ""

    names = {url_name}
    names.update(name.strip() for name in match.split(",") if name.strip())
    is_active = current in names

    badge_html = ""
    if badge:
        badge_html = format_html(
            '<span class="badge rounded-pill text-bg-danger ms-auto">{}</span>',
            badge,
        )

    return format_html(
        '<li><a class="dash-link{}" href="{}"{}>'
        '<i class="bi {}"></i><span>{}</span>{}</a></li>',
        " active" if is_active else "",
        reverse(url_name),
        mark_safe(' aria-current="page"') if is_active else "",
        icon,
        label,
        badge_html,
    )


@register.simple_tag
def nav_soon(label, icon="bi-circle"):
    """Render a disabled sidebar item for a feature that is not built yet."""

    return format_html(
        '<li><span class="dash-link disabled" aria-disabled="true">'
        '<i class="bi {}"></i><span>{}</span>'
        '<span class="badge rounded-pill text-bg-secondary ms-auto">Soon</span>'
        '</span></li>',
        icon,
        label,
    )