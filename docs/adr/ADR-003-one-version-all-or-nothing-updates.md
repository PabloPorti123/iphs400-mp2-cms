# ADR-003: Each post has one version, and a site update sends every waiting change

**Status:** accepted
**Date:** 2026-12-17

## Context

Publishing and updating the site are separate steps (see ADR-001), so published
content can be edited before those edits reach visitors. Karen, Tom, and Linda
share one computer and one set of content, so one person's site update can carry
another person's unfinished edit. Options considered:

- **One version, everything sent together.** Saving a published post changes the
  only copy, and the next site update sends every waiting change.
- **A separate draft copy of each published post.** Edits stay private until they
  are published again. This is safer for long rewrites, but every post can then
  exist in two versions that editors have to understand.
- **Choosing items one by one at update time.** This needs the same second
  version, because a skipped item must still appear as it was last sent.

## Decision

Each post and page has one version. Updating the site sends every waiting change
or none. Before it runs, a warning lists each new, modified, or removed item with
who last edited it and when, and the person proceeds or cancels.

There is one exception. If the waiting changes include an edit to a protected post
or page that was already published, the CMS refuses a site update from an editor
and says to ask an admin. An admin can still update the site. Publishing or
unpublishing a protected item does not trigger this, because an admin did it on
purpose.

## Consequences

- There is one thing to edit and one thing to send, which suits volunteers who are
  not technical.
- A site update can take a half-finished edit to an unprotected post public with
  it. The warning is the only safeguard there, but any editor can finish that edit
  or unpublish the post first.
- An editor can never send an admin's unfinished edit to protected content, such as
  Tom's research.
- The cost is that such an edit holds back everything, including an urgent
  announcement, until an admin updates the site. The CMS cannot tell a finished
  edit from an unfinished one, so this applies until the edit has been sent.
- The CMS must remember what the last successful site update contained, or it
  cannot list modified and removed items.
- Moving to separate draft copies later would change the database, the editing
  screens, and the meaning of "publish".

## Why this is an ADR

It is hard to reverse, it is surprising without context (a reader may expect edits
to a published post to stay private until published again), and it was chosen over
real alternatives.
