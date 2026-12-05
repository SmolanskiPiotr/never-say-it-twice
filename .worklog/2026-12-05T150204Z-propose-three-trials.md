# Propose three more stack trials

**Their words:**

> Let's do more testing. Come up with 3 different small projects. Three different stacks, not .NET. Make them fairly realistic, but not huge. No network ops, they have to stay local, don't download anything, avoid security exposure. You will run each in a subsession and supervise. Propose first

**What I did:** I read the handover and the C/CMake trial write-up, and checked which toolchains are installed (Python 3.15, Node 22, Rust 1.99, Java 21; no Go, Maven, Gradle, Ruby or PHP). I proposed three trials, each built only on what is installed with no packages fetched: Python stdlib, Node with no npm dependencies, and Java with plain javac. Each has its own planted rules and environment quirks, and runs in its own side session that drives headless Sonnet sittings, as the C trial did. Nothing was started.

**Files changed:** this entry only.

**Where it stands:** waiting for them to approve the proposal or change it.
