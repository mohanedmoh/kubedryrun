# Contributing

New questions are the most useful thing you can add. [docs/adding-a-scenario.md](docs/adding-a-scenario.md) shows how, with an example to type along. `./dryrun list` shows the official skills that have no question yet.

You can also help without writing one. If a check refuses a right answer, or accepts a wrong one, open an issue with your commands. That is a bug, and your commands can become a new test for that question.

## Working on the engine

The engine is the Python code in `engine/`. It runs in a container, so there is nothing to install.

```sh
./dryrun unit                # quick tests, about 10 seconds
./dryrun unit --cluster      # also the tests that need real clusters, about 20 minutes
sh tests/wrapper.sh          # tests of the ./dryrun script itself
sh tests/install.sh          # tests of install.sh, without a network
engine/tests/browser/run.sh  # a whole exam in a real browser, with pictures of every page
engine/tests/proxy/run.sh    # questions in a network with a proxy as its only way out
```

`docs/design.md` explains how the parts fit together and why they are built that way. The engine must not know anything about a particular exam. Everything that belongs to one exam is in its folder in `exams/`, and the engine's own tests use a made-up exam about tea.

Please write a test first, and keep a pull request to one topic.

After a change to `images/`, `versions.env` or a node image, your machine builds the new images itself. Once the change is on `main`, the workflow `images` publishes them and lists their digests in its summary. Copy those lines into `images.lock` in a second pull request, and everybody else can download them.

## Pull requests

CI checks the format of every scenario, runs the tests, and proves the scenarios that your change affects on a real cluster. A pull request can only be merged when all of that passes.

By contributing you agree that your work is published under the [Apache-2.0 licence](LICENSE).
