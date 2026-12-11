"""Search, AI and calendar files for the public website.

Builder pages are not a web-view doctype, so Frappe's own /sitemap.xml never lists them. These
renderers serve a sitemap and an llms.txt built from published, indexable Builder pages, and a
calendar file for each event at /calendar/<slug>.ics.
"""

from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

import frappe
from frappe.utils import get_url
from frappe.website.page_renderers.base_renderer import BaseRenderer


def indexable_pages():
	return frappe.get_all(
		"Builder Page",
		filters={"published": 1, "disable_indexing": 0, "authenticated_access": 0, "dynamic_route": 0, "is_template": 0},
		fields=["route", "page_title", "meta_description", "modified"],
		order_by="route asc",
	)


def page_url(route):
	route = (route or "").strip("/")
	if route == frappe.db.get_single_value("Builder Settings", "home_page"):
		route = ""
	return get_url("/" + route)


class SitemapPage(BaseRenderer):
	def can_render(self):
		return self.path == "sitemap.xml"

	def render(self):
		entries = "".join(
			f"<url><loc>{escape(page_url(page.route))}</loc><lastmod>{page.modified:%Y-%m-%d}</lastmod></url>\n" for page in indexable_pages()
		)
		xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}</urlset>\n'
		return self.build_response(xml, headers={"Content-Type": "application/xml; charset=utf-8"})


class LlmsTxtPage(BaseRenderer):
	def can_render(self):
		return self.path == "llms.txt"

	def render(self):
		from frappe_kenya.website import data

		info = data.details()
		lines = [f"# {info.name}", "", f"> {info.llms_summary}", "", f"- Based in: {', '.join(filter(None, [info.city, info.country]))}"]
		if info.email:
			lines.append(f"- Email: {info.email}")
		upcoming = data.upcoming_events()
		lines += ["", "## Upcoming events", ""]
		lines += [f"- [{e.title}]({get_url(e.href)}): {e.date}, {e.time}, {data.details().text.get('online', 'Online') if e.online else e.venue}" for e in upcoming] or ["- None scheduled yet."]
		lines += ["", "## Pages", ""]
		for page in indexable_pages():
			description = (page.meta_description or "").strip()
			lines.append(f"- [{page.page_title}]({page_url(page.route)})" + (f": {description}" if description else ""))
		return self.build_response("\n".join(lines) + "\n", headers={"Content-Type": "text/plain; charset=utf-8"})


def ics_text(value):
	"""Text for an iCalendar property: commas, semicolons and line breaks escaped."""
	return (value or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def ics_fold(line):
	"""iCalendar lines longer than 75 octets continue on the next line after a space."""
	out, raw = [], line.encode()
	while len(raw) > 75:
		cut = 75
		while (raw[cut] & 0xC0) == 0x80:  # do not split a UTF-8 character
			cut -= 1
		out.append(raw[:cut].decode())
		raw = b" " + raw[cut:]
	out.append(raw.decode())
	return "\r\n".join(out)


CALENDAR = "calendar"


class EventCalendarPage(BaseRenderer):
	"""/calendar/<slug>.ics: the event as a calendar file, for Outlook, Apple Calendar and others.
	Not under /events/, where Buzz's own event page (events/:route) would take the address first."""

	def can_render(self):
		from frappe_kenya.website import data

		if not (self.path.startswith(CALENDAR + "/") and self.path.endswith(".ics")):
			return False
		slug = self.path.removesuffix(".ics").removeprefix(CALENDAR + "/")
		return bool(frappe.db.exists("Buzz Event", {"route": slug, "is_published": 1}))

	def render(self):
		from frappe_kenya.website import data

		route = data.EVENT_HUB + "/" + self.path.removesuffix(".ics").removeprefix(CALENDAR + "/")
		event = next(e for e in data.events() if e.route == route)
		utc = ZoneInfo("UTC")
		stamp = "%Y%m%dT%H%M%SZ"
		where = event.venue if event.online else ", ".join(filter(None, [event.venue, event.address]))
		url = get_url(event.href)
		lines = [
			"BEGIN:VCALENDAR",
			"VERSION:2.0",
			f"PRODID:-//{ics_text(data.details().name)}//Events//EN",
			"CALSCALE:GREGORIAN",
			"METHOD:PUBLISH",
			"BEGIN:VEVENT",
			f"UID:{event.name}@{frappe.local.site}",
			f"DTSTAMP:{data.now().strftime(stamp)}",
			f"DTSTART:{event.start.astimezone(utc).strftime(stamp)}",
			f"DTEND:{event.end.astimezone(utc).strftime(stamp)}",
			f"SUMMARY:{ics_text(event.title)}",
			f"DESCRIPTION:{ics_text(event.summary + chr(10) + chr(10) + url)}",
			f"LOCATION:{ics_text(where)}",
			f"URL:{url}",
			"END:VEVENT",
			"END:VCALENDAR",
		]
		body = "\r\n".join(ics_fold(line) for line in lines) + "\r\n"
		filename = route.rsplit("/", 1)[-1] + ".ics"
		return self.build_response(body, headers={"Content-Type": "text/calendar; charset=utf-8", "Content-Disposition": f'attachment; filename="{filename}"'})
