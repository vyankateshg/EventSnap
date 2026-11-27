# -Visitor-Photo-Slideshow-project-
1. What's wrong with the original concept?
The requirement says:
If the person is visiting again, the slideshow also plays their previous photos.

But consider these scenarios:
- A person visits a college event once a year.
- Someone visits a hotel two or three times a year.
- A person attends a one-day conference.
Will they realistically stand in front of a public TV waiting for their old photographs to appear?

Probably not.

And identifying people through facial recognition introduces additional problems:
- Biometric privacy concerns.
- Consent and legal considerations.
- False identification.
- Additional infrastructure and complexity.
We don't need facial recognition to solve this problem.
2. My suggestion: Change the product concept
Instead of building just a visitor photo slideshow, let's build:
Event Memories
A collaborative event photo-sharing platform








event-photowall.com


One platform where event attendees contribute photographs, enjoy a live photo wall, and access their memories even after the event.

The central idea:

Don't make people return to the TV to find their photographs. Let them take their photographs and memories with them.

This changes the product from a passive slideshow into an actual useful application.
3. How would the new application work?
Imagine TechSpark 2026 at JG University.
TechSpark 2026
LIVE EVENT









cit.tum.de


Step 1 – Join the event

Visitors scan a QR code displayed at the venue entrance.

Step 2 – Create their event profile

They enter their name and optionally verify their mobile number.

Step 3 – Upload memories

They upload photographs from their phones. They can upload individual photos or multiple photos together.

Step 4 – Live photo wall

Approved photographs appear on the large TV at the venue.

Step 5 – Personal event gallery

Visitors can access their uploaded photographs and event memories through their personal gallery.

Step 6 – After the event

The event organizer can keep the gallery available for a defined period, allowing attendees to revisit and download their memories.

Now we have a reason for visitors to use the application even after the event has ended.
4. Features that could make this genuinely useful
I would consider the following enhancements.










1. Event Memory Gallery

All approved photographs from an event are available in a shared gallery. Visitors can browse and download them.












2. Live Photo Wall

Newly uploaded and approved photographs appear on the public display in real time.












3. QR-Based Event Access

Every event gets its own QR code, making it easy for attendees to join without installing an application.












4. Personal Memories

Visitors can see photographs they uploaded and access their event participation history.












5. Photo Moderation

Administrators can approve, reject, hide or remove photographs before public display.












6. Event Analytics

Organizers can see visitor registrations, total uploads, approved photos and participation statistics.



5. But I have an even better idea
Let's introduce a feature called Event Albums.

Think about it:

At a college event, different activities happen:
- Hackathon
- Cultural performances
- Technical competitions
- Workshops
- Award ceremonies
Instead of showing every photograph randomly, organizers can create different albums.

For example:










Hackathon

Team and competition photos











Cultural Night

Performances and celebrations











Workshops

Learning and networking











Award Ceremony

Achievements and winners


This makes the gallery organized and much more valuable after the event.

6. Let's make three important product decisions
I don't want to finalize the architecture yet. First, let's establish what we're actually building.

Question 1: Who should be able to upload photographs?
- A. Every registered event attendee.
- B. Only event organizers and photographers.
- C. Both attendees and official photographers.
My recommendation: C. This makes the platform useful for both community-generated photographs and professional event photography.

Question 2: Should visitors be able to download photographs after the event?
- A. Yes, everyone can browse and download approved photos.
- B. Only registered attendees can download.
- C. Visitors can access their personal photos, while the shared gallery is view-only.
My recommendation: B, with optional organizer-controlled access.

Question 3: Should this platform support multiple events?
- A. One event at a time.
- B. Multiple events, each with a separate gallery, QR code and administrator configuration.
- C. Multiple events plus multiple organizations, where each organization can manage its own events.
My recommendation: C. This gives us a proper SaaS product rather than a project that works only for one college event.
One final thought
I would retain the original requirements as our foundation:
Original requirement	Our improved interpretation
Visitor enters name	Visitor creates an event profile
Visitor uploads photos	Multiple photo uploads with validation
Photos play on TV	Moderated real-time photo wall
Returning visitor	Persistent account and event history
Previous photos appear	Personal memory gallery and shared event albums

We are not abandoning the original problem. We're making its solution more practical.

Let's finalize these three decisions first. Then we can identify the actual functional requirements, define the assumptions, and distinguish essential features from optional enhancements.
