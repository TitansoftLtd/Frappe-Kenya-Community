## Frappe Kenya

The website of the Frappe Kenya Community: its events, speakers, partners and pages, managed from the
desk and published as [Frappe Builder](https://github.com/frappe/builder) pages.

### What it does

- **Events** (Community Event): each meetup, conference or webinar gets its own page at
  `/events/<slug>`, with its banner, date and time, venue or online platform, host, description,
  agenda, speakers, sponsors and, once it has ended, its photos and recording. Events move from
  *Upcoming* to *Past* on their own when they end (checked hourly).
- **Links, not forms**: registration, talk proposals, sponsorship and feedback stay on whichever
  platform runs them. Paste the links on the event's *Links* tab and the buttons appear; empty links
  are hidden.
- **Speakers** and **Partners**: listed on their own pages and on the events they belong to.
- **Pages** (Community Page): home, events, speakers, partners and about, each with its heading,
  text, cards, FAQs and a choice of sections. A page at any other address is built from its cards and FAQ.
- **Community Details**: the community's name, logo, links, menus, colours, fonts, announcement bar
  and every piece of wording the layout uses (Shared Text).
- **Search engines**: schema.org Event data on every event page, `/sitemap.xml`, `/llms.txt`, and a
  calendar file at `/calendar/<slug>.ics` plus a Google Calendar link for upcoming events.

Saving any of these records rebuilds the pages within a minute. Nothing on the website is
hard-coded: change it in the desk.

### Installation

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app https://github.com/TitansoftLtd/Frappe-Kenya-Community.git
bench new-site frappekenya.localhost --install-app frappe_kenya
```

`builder` is installed with it. Installing fills the records from `frappe_kenya/website/seed.json`
and builds the pages. Open **Frappe Kenya** from the apps screen to manage them.

To rebuild by hand:

```bash
bench --site frappekenya.localhost execute frappe_kenya.website.build.run
```

### Layout

- `website/data.py` reads the records; `website/build.py` turns them into Builder pages (layout only).
- `website/styles.py` holds the stylesheet and script, written to `public/site/` on each build.
- `website/seed.py` and `website/seed.json` hold the first content; `sync_texts` adds new layout
  wording on every migrate without changing wording edited in the desk.

### License

GNU General Public License v3.0. See [LICENSE](LICENSE).
