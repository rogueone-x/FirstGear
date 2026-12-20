# Public enquiry page

Status: done

Vocabulary follows `GLOSSARY.md`.

## Problem

Enquiries reach the school only through Office, by call, walk-in or WhatsApp, and get forgotten. Someone who finds FirstGear online has no way to get in touch from the web app.

## Solution

A public page at `/join`, "Join FirstGear", that records an **Enquiry**. It does not create a login: Office still enrols the person, which emails the link to set a password. Staff accounts are never created from a public page.

## Decisions

**The form**
- Asks for name, phone, car, scooter or both, licence status and, optionally, email. Pick-up address and course are left for Office's call.
- Says "We'll use these details only to contact you about driving lessons." There is no checkbox. Have this checked against India's data protection rules before real use.
- Afterwards the page says "Thanks, Priya. We'll call you within 24 hours on the number you gave." No email is sent, as anyone could type a stranger's address.
- Login links to `/join` and back. Someone logged in goes to their own home instead.

**New enquiries**
- The source is `website`, set by the server. Office can't choose it.
- Nobody has spoken to the person, so the Attention Item appears at once as `soon`, and turns `now` after 24 hours. Other sources still appear only after 24 hours.

**A phone number already on record**
- The visitor gets the same answer as anyone else. The stored record is never changed.
- The submission is saved as a **Repeat Enquiry**, for Enquiries and Learners alike. Office sees it beside the record with the differences marked.
- It raises an Attention Item, "got in touch again", which is `now` after 24 hours. **Mark as handled**, with an optional note, clears it and records who did it and when.
- If the first call is still to be made, no second item is raised. Recording that call, or enrolling the person, handles the repeat too.
- A person has at most one open Repeat Enquiry. A newer one replaces its details but keeps the time they have been waiting since. Office can't mark as handled details that were replaced while they were reading.

**Enrolment**
- Office can correct the email when enrolling, because a typo would send the login link to a stranger.

**Wanting both**
- Office's form offers both too. Office chooses the vehicle for the one free trial, and enrols the person in one course at a time.

**Abuse**
- 10 accepted submissions an hour from one IP address, then 429 "Too many requests. Please try again in an hour."
- A hidden field catches simple bots. Their submissions get the usual answer and are discarded.

## Out of scope

Accounts for people who haven't enrolled, choosing a course or paying online, CAPTCHA, SMS codes, a landing page, the school's contact details, and an "apply changes" button for Repeat Enquiries.
