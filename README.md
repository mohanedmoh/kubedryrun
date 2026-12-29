# kubedryrun

Practice exams for the Certified Kubernetes Application Developer (CKAD), on your own machine. Every question has a solution, and both are tested on a real cluster before the question is added.

You can practise single questions in the terminal today. The timed exam in the browser is still being built.

## Start

You only need [Docker](https://docs.docker.com/get-docker/). Everything else runs in containers.

```sh
git clone https://github.com/mohanedmoh/kubedryrun
cd kubedryrun
./dryrun try allow-frontend-only
```

The first start downloads the images and creates a cluster, which takes a few minutes. After that a question is ready within half a minute. You read it, solve it in a shell on the exam host, and type `exit`. In this example, the policy in `policy.yaml` forgets to say who may connect:

```
Only the frontend may reach the API  (6 points, about 8 minutes)

The namespace `gallery` runs three applications: `api`, `frontend` and `other`. At the moment, every Pod can reach the API on all of its ports.

Create a NetworkPolicy named `api-ingress` in the namespace `gallery`:

- It applies to the Pods behind the Service `api`.
- Only the Pod `frontend` may connect to them, and only on port `80`.

Do not change the Pods or the Service.

candidate@ckad01:~$ k -n gallery create -f policy.yaml
networkpolicy.networking.k8s.io/api-ingress created
candidate@ckad01:~$ exit
logout

Checking ...

  ok    1  The NetworkPolicy api-ingress exists
  FAIL  3  The frontend reaches the API, and other Pods do not
           all paintings
           should have failed but worked: kubectl exec other -- wget -qO- -T2 api
  ok    2  The frontend reaches port 80, and no other port

3 of 6 points in 0:02 (target 8:00)

[c] continue   [a] start again   [s] show the solution   [q] quit:
```

## Commands

```
./dryrun new <exam>/<domain>/<name>  create a working scenario to edit
./dryrun test [name...]              prove that the checks fail before the solution and pass after it
./dryrun test --together [name...]   prove that they work on one cluster at the same time, as in an exam
./dryrun lint [name...]              quick checks of scenarios, needs no cluster
./dryrun try <name>                  solve it in a shell, and get it graded
./dryrun try --failed                everything that you tried but did not solve
./dryrun try --skill <skill>         everything on one official skill
./dryrun reset <name>                start one question again, for example while you work on it
./dryrun list [--skill <skill>]      all scenarios by domain, with your last result
./dryrun progress                    what is solved so far, and which skills are weakest
./dryrun down                        remove our clusters and containers
```

Results stay on your machine, in the folder `.kubedryrun/`.

## Add a question

A question is a folder with a few small files. `./dryrun new` creates one that already works, and `./dryrun test` proves it: every check must fail on the untouched cluster, pass after the solution, and take points away from the wrong answers that you thought of.

[docs/adding-a-scenario.md](docs/adding-a-scenario.md) shows this with an example to type along. [CONTRIBUTING.md](CONTRIBUTING.md) has the rest.

## Your machine

One cluster needs about 1 GB of memory and 3 GB of disk space. It was tested on Linux only. macOS and Windows with WSL2 should work, because everything runs in Docker, but nobody has confirmed it yet. If you try it there, please tell us in an issue.

kubedryrun leaves your `~/.kube/config`, your other clusters and your other containers alone. It does need control over Docker, and the clusters are privileged containers. [SECURITY.md](SECURITY.md) explains what that means.

If a cluster does not start because of too few inotify instances, `./dryrun` prints the command that raises the limit.

## How it differs from the real exam

The questions are our own. They follow the [official curriculum](https://github.com/cncf/curriculum) and the Kubernetes version of the exam, but none of them comes from a real exam. The real one runs in a remote desktop, which this project does not copy. Ingress is served by Traefik, because ingress-nginx was retired in March 2026.

## Remove it

```sh
./dryrun down
docker image ls --format '{{.Repository}}:{{.Tag}}' 'kubedryrun*' | xargs docker rmi
```

Then delete the folder.

## Licence

[Apache-2.0](LICENSE). kubedryrun is not affiliated with or endorsed by the Linux Foundation or the CNCF. CKAD and Kubernetes are trademarks of the Linux Foundation.
