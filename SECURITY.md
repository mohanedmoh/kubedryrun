# Security

## What kubedryrun can do on your machine

`test`, `try`, `exam`, `open`, `reset`, `down` and `doctor` control Docker, and whoever controls Docker controls the machine. The clusters are privileged containers, as always with [kind](https://kind.sigs.k8s.io/).

Scripts from scenarios run inside such a container. That keeps them away from your files by accident, but it would not stop a script that wants to harm you. Read a scenario from somebody you do not know before you run it, or let the CI of a pull request run it. `lint`, `new`, `list` and `progress` never run a script from a scenario. They have no access to Docker or to the network.

## Ready-made images

The containers of kubedryrun come from this repository. `./dryrun` downloads one only if the digest of its content is in `images.lock`, and builds it on your machine otherwise. So a change to what you download has to go through a pull request, like a change to the code.

## The exam page

The page contains a terminal, so only your own browser may reach it. It listens on `127.0.0.1`, gives nothing away without the key in the address that `./dryrun` prints, and refuses requests that come from other websites. Everybody who works on your machine and has that address can use the terminal while the exam runs, so do not share it.

## Reporting a problem

Please report security problems [privately on GitHub](https://github.com/mohanedmoh/kubedryrun/security/advisories/new), so that they can be fixed before everybody knows about them.
