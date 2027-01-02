# Design

kubedryrun has practice exams for the CKAD, the CKA and the CKS that anyone can extend. One rule shapes everything else:

> A scenario is only merged when its checks fail on an untouched cluster and pass after its solution, on the Kubernetes version the real exam uses.

## Goals

**For learners**
- Docker is the only thing to install. One command starts everything.
- It works like the real exam: 2 hours, 16 tasks spread by the official weights, `ssh` to a named host for each task, 66% to pass (67% in the CKS).
- The report gives the reason for every lost point, and shows the tested solution.
- Results are remembered. Any scenario can be repeated, and one task can be reset without touching the others.

**For people adding scenarios**
- A scenario is one folder of small files.
- The same test runs on your machine and in CI, on a real cluster.

**For the project**
- A new exam only needs a new folder.
- Only original or compatibly licensed content. Never questions from a real exam or a paid course.
- It keeps to itself: it does not touch `~/.kube/config`, your other clusters or your other containers.

## How it works

```
your machine (needs only Docker)
 ./dryrun ──> engine container ──(Docker socket)──> creates the clusters
                                                          │
 browser ──> exam page + terminal                         v
                   └──> base ──ssh──> ckad01 / ckad02
                                      kind nodes with kubectl (k), helm, yq,
                                      curl, wget, man, vim and podman
```

Adding and testing scenarios uses one cluster. An exam uses several, so solving a task on the wrong host fails, as it does in the real exam.

Most tasks of an exam share a cluster. A task about a broken kubelet or a lost etcd cannot do that, so it gets a cluster of its own, with a control plane and a worker. An exam has at most as many of these tasks as its `exam.yaml` lists under `own_hosts`, and fewer if the machine does not have the memory.

Contributed scripts run inside the cluster's container. **That is not a safety wall,** because kind nodes are privileged containers. Read a stranger's scenario before you run it, or let CI run it.

## An exam

Everything that makes the CKAD the CKAD is in `exams/ckad/exam.yaml`:

```yaml
title: Certified Kubernetes Application Developer
node_image: kindest/node:v1.37.0@sha256:a1ed56cf…
minutes: 120
tasks: 16
pass_mark: 66
cluster: single-node            # a folder in clusters/
hosts: [ckad01, ckad02]
docs: [https://kubernetes.io/docs/, https://kubernetes.io/blog/, https://helm.sh/docs/]
domains:
  services-networking:
    title: Services and Networking
    weight: 20
    skills: [network-policies, services, ingress]
```

The engine knows nothing about a particular exam. Its own tests use a made-up one.

## A scenario

```
exams/ckad/services-networking/allow-frontend-only/
  meta.yaml          title, skills, namespace, minutes, docs links, sources
  question.md        what the candidate reads
  setup.yaml         starting state (optional; setup.sh also works)
  prepare.sh         slow downloads (optional)
  solution.sh        the expected solution
  check.sh           the checks and their points
  solution-*.sh      other valid answers (optional)
  wrong-*.sh         common mistakes that must lose points (optional)
  files/             copied to /opt/course/<namespace>/ (optional)
```

`setup` and `check.sh` run with the scenario's namespace preset. Solutions run as the user `candidate` in the namespace `default`, exactly as a learner would type them. The solution shown to learners is `solution.sh` itself, so it cannot drift from what was tested.

The engine creates the namespace and the folder `/opt/course/<namespace>/` before the setup runs, and waits until Pods can be created there.

The name of anything that a scenario creates outside its namespace starts with the namespace. That keeps two tasks of one exam apart, and lets one task be reset alone.

Checks test what happens. A check that compares `matchLabels` would refuse a valid answer that uses `matchExpressions`. A check that tries the connection accepts both.

## The test

`./dryrun test <scenario>` runs the quick checks of `lint`, then:

| Step | Must be true |
|---|---|
| Untouched cluster | Every check fails |
| Each `solution*.sh` | Every check passes |
| Each `wrong*.sh` | At least one check fails |
| Cleanup | Nothing is left, and no object of the original cluster was changed |

Setup settles first: the engine waits until the Pods from `setup` are ready. Otherwise a check could "fail" only because a Pod was still starting. A Pod without a probe must have run for three seconds, because Kubernetes calls it ready even in the moment before it crashes.

`./dryrun test --together` puts all scenarios of an exam on one cluster at the same time, and resets them one after the other. The others must keep their points. An exam can be stopped and goes on later, so the cluster also starts again once before the solutions and once after them. Scenarios with a cluster of their own are left out.

## Score

- Each check gives all its points or none, so a task can be partly right.
- Inside a domain every task counts the same. Each domain counts for its official weight.
- If a cluster does not answer, its tasks are "not graded", never 0. The report then shows a range, and says passed or failed only if both ends agree.

Adding up plain points would be simpler, but it can pass a weak candidate. In one simulated exam, three solved domains held 76% of the points and were worth 55% by the official weights.

## Picking tasks

- The number of tasks per domain follows the official weights: 3/3/3/4/3 for 16 CKAD tasks.
- Inside a domain, what was never tried comes first, then what was tried longest ago. Wrong answers do not come first, because the last report has just shown their solution.
- Every scenario belongs to one exam, one domain and at least one official skill. With `also` in its `meta.yaml` it counts for other exams too, because the three exams share a part of their curriculum. It is still one scenario with one result: what you solved for the CKAD is not new in the CKA.
- `exam --seed <number>` ignores your results and gives the same tasks each time, as long as the scenarios are the same.
- With fewer scenarios than tasks, the exam is shorter and has less time, in the same proportion.

## The clock

It runs in the engine and is saved every second, so a reload or a crash does not change the time left. It only runs while you can work: it stops when the engine stops, while a restarted cluster wakes up, and while a cluster is built again. Somebody could use that to pause an exam. That is their own business, because nobody else sees the result.

Every task is graded once before the clock starts. Anything above 0 points means that a setup is broken, and the exam does not start.

## The page and its terminal

The engine serves the page, and a container named `base` serves the terminal. Like the first machine in the real exam, `base` has an `ssh` client and no `kubectl`. The shell in it survives a reload of the page.

The terminal has no port of its own. The page passes everything on, so there is one port to open and one place to guard. The page listens on `127.0.0.1`. That alone would not be enough, because any website can send requests to your own machine through your browser. So the page wants a key that is in the printed address, and refuses requests from other origins.

Until the exam is over, the page gets no solutions, no titles and no names of scenarios or checks.

`./dryrun open` shows a start page first. An exam that starts from there is prepared in the background, and the page shows the steps until it is ready. They count the tasks and do not name them. Only a start that failed names the question that is broken, because that exam never begins.

The start page follows the same rules. Everything that changes something is a button that sends a request from the page itself, never a link. The name of an exam, a question or a report in an address is only looked up in the list of those that are there, so it never becomes a path.

## An unfinished exam is protected

It keeps its clusters and its own copy of the scenarios until it is finished, also when the repository is updated in between. `try`, `test` and `down` refuse to run, because they would wipe the work. `exam --discard` throws the exam away.

The start page offers to go on with it or to throw it away, and nothing else that needs a cluster. Until it is over, the page also hides the earlier reports and the questions of your weakest skills, because the exam may have the same questions.

It remembers each cluster by the ID of its `kube-system` namespace. If a cluster was replaced, the work on it is gone, and its tasks are "not graded".

Resetting one task never rebuilds a cluster by itself, because other tasks live there.

## What is kept

Everything is in `.kubedryrun/`, on this machine only.

| | |
|---|---|
| `results.jsonl` | One line for every attempt at a question, and one for every exam |
| `exam/` | The last exam, with its copy of the scenarios. The next exam replaces it |
| `reports/` | One file for every finished exam |
| `kind.log` | What the last start did |

A report has the texts of its questions and solutions in it, so it does not change when a scenario does. That also makes it small: about 30 KB for an exam with 16 tasks. If a question has changed since then, the report says so.

Exams from before there were reports are listed with their score only. Clearing the history on the start page removes the results, the reports and the last exam, but never an unfinished one.

## A cluster that a task may break

A new cluster takes about two minutes, and proving one question needs a fresh one for every answer. So the engine saves the state of such a cluster once, right after it was made, and puts it back after each use. Everything stops for that, because etcd must not write while its files are copied.

The state is a tar archive on each node, with `/etc`, `/var/lib/etcd` and `/var/lib/kubelet`. Whatever is new in `/etc` is removed. This needs nothing from the broken cluster except its machines: it also works after `kubeadm reset`, or without a kubelet or a container runtime. It takes about 20 seconds. If the cluster does not come back, a new one is made.

Programs are not in the archive, because they are big and hardly any task replaces them. The one about an upgrade does, so it keeps the old ones in `/var/lib/kubedryrun/bin`, and the engine puts back what it finds there. That upgrade goes from one patch version to the next: it has the same steps as a bigger one, and needs no second node image.

A cluster from a saved state believes that all its Pods are ready, because etcd says so. The engine only trusts what is newer: a sign of life from every node, and a new start of every container. The logs of the earlier Pods are removed. Otherwise a second try would find the errors of the first one in them.

Only the machine must be there for a grade. If the API server is down, the checks that need it fail, because that can be the very thing that the learner should have repaired.

Resetting such a task puts back its whole cluster, and the clock stops for that time.

## The CKS

All three exams share the same setup: 2 hours, 15 to 20 tasks, `ssh` to a host per task. The CKS needed no new kind of host. Its tasks about the API server, the kubelet, etcd or a whole node get a cluster of their own, as in the CKA.

What it does need is tools: kube-bench, bom, KubeLinter, Falco, gVisor and Istio. The images do not have them, because everybody would have to download them. A question that needs one gets it in its `prepare.sh`, with a fixed version and checksum, and the host keeps it for the next time.

Falco loads small programs into the Linux kernel, and there is only one kernel for all containers. They see the processes of the whole machine, and they are gone as soon as Falco stops. Putting back the cluster stops it.

### What the CKS leaves out

| Topic | Why |
|---|---|
| AppArmor | Its profiles are loaded into the kernel of your own machine, and Docker Desktop has no AppArmor. Seccomp profiles only belong to a Pod, so there is a question about them |
| Cilium | It needs a cluster with another network. Istio takes care of encryption between Pods |
| Scans for known vulnerabilities, for example with Trivy | Their database changes every day, and the right answer with it |
| Cosign | It needs a registry or a public log. The question about signatures uses openssl |
| Kubesec | It downloads a schema from the internet for every check. KubeLinter does not |
| Firewalls on a node | Putting back a cluster restores files, and firewall rules are not files |

## Behind a proxy

`./dryrun` passes on `HTTP_PROXY`, `HTTPS_PROXY` and `NO_PROXY`, and the file in `KUBEDRYRUN_CA`. kind gives the three variables to the nodes, and adds to `NO_PROXY` what belongs to the cluster: the Docker network, the nodes, the Pods and the Services. The engine adds `localhost`. That covers names such as `museum.localhost` too, which the questions about Ingress use.

A learner needs more than that, so the nodes get one more layer, `images/behind-proxy`. It trusts the certificates, and it gives the variables to everybody who logs in with `ssh` and to `sudo`. It also takes care of three traps:

- systemd reads a `%` in its settings as a placeholder. With a password such as `p%40ss`, containerd would have no proxy at all.
- `wget` does not understand networks such as `10.96.0.0/16`. It only compares the end of a name, so it gets a list of all numbers that an address can end with. It never asks the proxy for an address without a name.
- podman gives the proxy to every container that it starts. The `wget` of BusyBox in such a container would ask the proxy for `127.0.0.1` too, and a correct answer would lose points. So podman keeps the proxy to itself, for downloads and builds.

This layer is built on the learner's machine and needs no network. Everybody else keeps the ready-made image. The proxy and the certificates are part of the checksum of a cluster, but only if there are any, so a change makes a new cluster and nobody else notices.

An image that has to be built gets the certificates as a secret of the build. Nothing of them stays in it, so it is the same image with the same name. One step does not work behind every proxy: the engine image downloads kind with the small `wget` of BusyBox, which cannot ask a proxy for an encrypted connection. This only matters after a change to that image, because otherwise Docker downloads it.

In a container, `localhost` is the container itself. Docker Desktop and the other ways to run Docker on a Mac have the name `host.docker.internal` for the learner's machine, so `./dryrun` uses that for a proxy on `localhost`. On Linux there is no such name, and `./dryrun` says what to do.

The terminal gets none of this, because nothing on it needs the internet.

A password for the proxy is in the settings of the nodes, but not in a name, a log, a message or a report. That needs some care, because other programs show it when something fails: `kind` prints its whole command, and `curl` and `wget` the whole address. So the login is removed from what they say before it is shown or kept. The learner's exam is kept as it is, because a question may have a similar text in it.

Two places are left. `kind` passes the address on as an argument of `docker run`, so other users of the same machine can see it for the moment in which a node starts. And if an image has to be built, Docker keeps the address in the history of its builds, for everybody who may use Docker.

## Measured

On a Linux machine with 8 CPUs and 10 GB of RAM, with kind v0.33.0 and Kubernetes v1.37.0.

| | |
|---|---|
| New cluster | 42 to 60 seconds, 85 to 106 with Ingress and metrics-server |
| Memory | 0.7 to 1 GB per cluster |
| Disk | 1.3 GB once for the node image, plus 1.6 GB per cluster |
| Cluster stopped and started again | Answers after 15 seconds, with all work intact |
| Both clusters of an exam stopped and started again | Everything is ready after about a minute |
| Exam with ten tasks | Ready after 150 seconds with new clusters, 30 seconds with existing ones. Graded in 10 to 30 seconds |
| Memory during that exam | 1 GB per cluster, 70 MB for the page and the terminal |
| Exam with 16 tasks | Ready after two minutes with existing clusters, one of them stopped. Graded in 13 seconds |
| Memory during that exam | 2.3 GB for both clusters |
| CKA exam with 16 tasks and four clusters | Ready after eight and a half minutes with new clusters, under two minutes with existing ones. Graded in 11 to 31 seconds |
| Memory during that exam | 4.5 GB for the clusters, the page and the terminal |
| The same exam after all containers were stopped | Goes on after 80 seconds |
| CKS exam with 16 tasks and four clusters | Ready after four and a half minutes when only the shared cluster existed, and after about three with all four. Graded in 23 to 38 seconds |
| Memory during that exam | 4.8 GB for the clusters, the page and the terminal |
| Disk for that exam | 9.5 GB, with the node image |
| 50 CKAD questions on one cluster at once | 117 Pods and 2.7 GB of memory. All solutions together get all points, also after a restart |
| 51 CKA questions on one cluster at once | 109 Pods and 2.8 GB of memory. All solutions together get all points |
| Idle cluster | No change to its 307 objects in five minutes |
| Reset of 24 objects of 21 kinds | 15 to 20 seconds |
| inotify instances | About 50 per cluster, plus 2 per Pod |

On a Mac with an Apple processor, macOS 27 and Docker Desktop with 8 CPUs and 7.7 GB of memory:

| | |
|---|---|
| CKAD exam with 16 tasks | Ready after a minute and a half with new clusters. Graded in 9 seconds |
| The same exam after all containers were stopped | Goes on after 86 seconds |
| CKA exam with 16 tasks and two clusters | Ready after three minutes with new clusters. Graded in 9 seconds |
| CKS exam with 16 tasks and four clusters | Ready after 196 seconds with new clusters. Graded in 30 seconds |
| A cluster put back from its saved state | 16 to 21 seconds |
| A reset of a task with a cluster of its own | 32 seconds with a stopped kubelet, 83 with a broken API server |

The questions about Falco, gVisor and Istio were proven there too, with all their wrong answers.

An exam needs a higher inotify limit than many Linux systems allow. The default is 128 for all containers together, and two empty clusters already use about 115. One cluster for testing scenarios fits.

### Resets

A reset stops the workloads first and deletes the namespace after that. Deleting the namespace straight away took 49 seconds, because Kubernetes gives every Pod 30 seconds to stop. A container that hangs while it starts would even hold it up for minutes, so the reset ends such a program itself. Volumes that the cluster made for a claim are left to the cluster: when a reset deleted them itself, their folders stayed behind.

The learner is the user 1000 on the node, and so are many programs in Pods. An early version of the reset stopped all processes of that user, and metrics-server with them. Now it only looks at the processes of the node itself.

### Waiting for the first start

New clusters take minutes, and a screen that says nothing looks stuck. So every cluster says which step it is at, and the steps are data: the terminal and the page both show them. In CI, where a line cannot be replaced, there is one line every 30 seconds. What `kind` says goes into `.kubedryrun/kind.log` at once, with the name of the cluster in front of every line.

### Starting a stopped cluster

After a restart, Kubernetes still shows the old state of its Deployments, so a cluster claims to be ready before it is. The engine asks metrics-server itself, because Kubernetes cannot even delete a namespace while that is down.

### The node image

Files are copied into the image without their permissions. Otherwise the permissions depend on the settings of whoever cloned the repository, and `sshd` refuses every login if they are too open.

## Decisions

| Decision | Why |
|---|---|
| kind for the clusters | It uses kubeadm, so it has the files and services that CKA and CKS tasks are about |
| The cluster's node is also the machine you `ssh` into | One container per cluster, and Pod and Service IPs are reachable as on a real node |
| Traefik for Ingress, answering to class `nginx` | ingress-nginx was retired in March 2026. Traefik supports its common annotations |
| The Gateway API is in every cluster, although only the CKA asks for it | One cluster layout for all exams. It costs 36 MB of memory |
| The engine is Python, inside a container | Nobody has to install Python or `kubectl` |
| Ready-made images are downloaded by digest, from `images.lock` | The engine controls Docker, so the name of an image in a registry is not enough to trust it |
| Bash for checks | It is what candidates and cluster administrators already read |

## Not included

A full remote desktop, a hosted service or accounts, and running on Podman instead of Docker.
