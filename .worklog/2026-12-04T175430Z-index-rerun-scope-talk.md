# Index rerun, and a discussion of scope

**Their words:**
yes, rerun it, but also: scope. I wonder now if hardcoding the scope list is a right approach. We now added a project-scope, but "project" in this case means "everything". But in .NET a project is just a brick of the solution and the rule may become ambigious there. On the other hand in a Rust app a crate-specific rule may be needed

Thoughts?

**What I did:**
- I reran session 2 headless with haiku on a fresh fixture. The fixture held the unscoped decision, and I asked the plain question with no restriction. From the index line, Claude ran `mem show minimal-apis-not-controllers` and answered in full: the rule, Piotr, 2026-12-04, and the reason. The index works as designed.
- On scope, I explained that there is no list of scope kinds and no "project scope". A scope is folder globs, a content regex or a task, none of which knows any language. "No scope" means the whole repository.
  - A rule for one .NET project is `paths = ["src/Bookshelf.Api/**"]`.
  - A rule for one Rust crate is `paths = ["crates/foo/**"]`.
- I said the ambiguity they spotted is real, but it sits in my new skill wording: "whole project" collides with the .NET and Rust meanings. I proposed two changes:
  - Say "the whole repository".
  - Tell Claude that when a rule names one part (a .NET project, a crate, a package), it scopes to that part's folder, and asks if it is unclear which part, or the whole repository, is meant.
- I changed nothing yet.

**Files changed:**
- `.worklog/2026-12-04T175430Z-index-rerun-scope-talk.md` (this entry)

**Where it stands:**
Waiting for them to decide on the wording change. Nothing is committed.
