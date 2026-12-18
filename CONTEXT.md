# Knox County Historical Society CMS

The words this project uses for the society's website: who writes it, what they
write, and how it reaches the public.

## Language

### People

**Society**:
The Knox County Historical Society, the client this CMS is built for.
_Avoid_: Organization, tenant

**Visitor**:
Anyone reading the public website without signing in. Society members and local
teachers are the two kinds of visitor the site is designed around.
_Avoid_: User, reader, guest

**Admin**:
A person who may do everything in the CMS, including managing accounts. Tom, the
society's president, is the only one.
_Avoid_: Superuser, owner, manager

**Editor**:
A person who writes and publishes posts without needing approval, and may change
anything that is not protected. Karen, the secretary, and Linda, a volunteer, are
editors.
_Avoid_: Contributor, author (as a role)

**Shared computer**:
The one machine at the society where the CMS runs and where every admin and
editor signs in to their own account.
_Avoid_: Server, host

**Class visit**:
A trip to the society that a local teacher plans for their students.
_Avoid_: Field trip, tour, booking

### Content

**Post**:
Something dated that the society tells the public, whether it is a meeting, an
event, an exhibit, an announcement, or a research piece.
_Avoid_: Notice, article, news item

**Event**:
The optional when and where of a post: a start date, time, and place, plus an end
date for things that run for weeks, such as exhibits. An event is part of a post,
never a separate kind of content.
_Avoid_: Event post, calendar entry

**Page**:
Lasting information with no date, such as About, Membership, Contact, or
Visit & Class Visits.
_Avoid_: Post, section

**Protected**:
Said of a post or page that only an admin may change, such as Membership or Tom's
research. Editors can still read it.
_Avoid_: Locked, private, read-only

**Site menu**:
The list of links shown across the public website, made up of every published page.
_Avoid_: Navigation, navbar

**Author**:
The person who wrote a post or page, always recorded inside the CMS.
_Avoid_: Owner, creator

**Byline**:
The author's real name shown to visitors. It is absent unless the author chooses
to display it.
_Avoid_: Author (when meaning the public name), "written by"

**Web address**:
The part of a post's or page's link made from its title. It is fixed the first
time the post or page is published, so shared links keep working.
_Avoid_: Slug (in anything an editor sees), permalink, URL

**Private information**:
Details about donors that must never be public: email addresses, phone numbers,
and donation records. The society's own official phone number and email are not
private information.
_Avoid_: Sensitive data, personal data

### On the home page

**Coming up**:
The events that have not started yet, soonest first.
_Avoid_: Upcoming events, calendar

**On now**:
The events that have started but not reached their end date, usually exhibits.
_Avoid_: Current, ongoing

### Reaching the public

**Draft**:
A post or page that is not approved for the public, either because it is new or
because it was unpublished.
_Avoid_: Unpublished (as a separate state), pending, hidden

**Publish**:
To approve a post or page for the public. Visitors see it only after the next
site update.
_Avoid_: Post (as a verb), go live, deploy

**Unpublish**:
To turn a published post or page back into a draft. Visitors stop seeing it after
the next site update.
_Avoid_: Delete, hide, archive

**Update the site**:
To send everything currently published to the public website.
_Avoid_: Publish, deploy, export, sync

**Waiting change**:
Anything new, modified, or removed since the last site update that visitors cannot
see yet. Updating the site sends every waiting change together.
_Avoid_: Pending change, unsaved change

**Last site update**:
The most recent time the public website was successfully updated. A failed attempt
does not count.
_Avoid_: Last publish, last deploy
