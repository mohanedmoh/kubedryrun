# kubedryrun

Practice exams for the Certified Kubernetes Application Developer (CKAD), the Certified Kubernetes Administrator (CKA) and the Certified Kubernetes Security Specialist (CKS), on your own machine. Every question has a solution, and both are tested on a real cluster before the question is added.

![A demo: ./dryrun open shows the three exams, and the CKAD is started. A question about a Service and an Ingress is solved in the terminal next to it. The report says passed, and gives the reason for the lost points. Then the start page has the exam in its history](docs/demo/demo.gif)

An exam opens in your browser: the question on the left, a terminal on the right, and a clock. At the end you get a score by the official weights and the reason for every lost point. You can also practise single questions, in the browser or in your own terminal.

There are 122 questions so far, and 45 of them count for more than one exam: the CKAD has 55 to choose from, the CKA 72 and the CKS 47. Every skill in the three official curricula has at least one. An exam takes 16 questions and starts with those that you have not tried. [Yours](#add-a-question) could be the next one.

⭐ **If kubedryrun is useful to you, [star it on GitHub](https://github.com/mohanedmoh/kubedryrun).** It helps other people find it, and any of them can add a question.

## Start

You only need [Docker](https://docs.docker.com/get-docker/). Everything else runs in containers.

```sh
curl -fsSL https://raw.githubusercontent.com/mohanedmoh/kubedryrun/main/install.sh | sh
cd kubedryrun
./dryrun exam ckad
```

The line runs [install.sh](install.sh), which puts the latest release into the folder `kubedryrun`. To update, run the same line again in the same place: your results stay, and the old folder is kept next to the new one.

If you want to add questions, use `git clone https://github.com/mohanedmoh/kubedryrun` instead of the first line, and update with `git pull`.

For the CKA, it is `./dryrun exam cka`, and for the CKS `./dryrun exam cks`.

The first start downloads the images and creates the clusters. That takes a few minutes for the CKAD, and up to ten for the CKA and the CKS. Meanwhile `./dryrun` shows what it does, and writes the details to `.kubedryrun/kind.log`. Then it prints an address for your browser, and the clock starts. As in the real exam, every task names a host, and you go there with `ssh`.

If kubedryrun runs on another machine, forward the port in that address to your own, for example with `ssh -L 49153:localhost:49153 <machine>`.

Ctrl+C closes the page and stops the clock. `./dryrun exam` goes on where you stopped, with all your work still there.

`./dryrun open` opens a start page. There you can start an exam or go on with one, practise your weakest skills, and read the reports of earlier exams.

In the CKA, up to three tasks are about a cluster that is broken: a node that is not ready, an API server that does not answer, a backup of etcd. In the CKS, they change the API server, the kubelet or a whole node. Each of them has a cluster of its own with a second machine, and `ssh worker` takes you there. If you reset such a task, its whole cluster is put back. That takes between half a minute and a minute and a half, and the clock stops for that time.

## Practise one question

```sh
./dryrun try allow-frontend-only
```

You read the question, solve it in a shell on the exam host, and type `exit`. With `--browser` you get the same question on the exam page. In this example, the policy in `policy.yaml` forgets to say who may connect:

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
./dryrun test [--together] <exam>    the same for all scenarios that count for an exam
./dryrun lint [name...]              quick checks of scenarios, needs no cluster
./dryrun try <name>                  solve it in a shell, and get it graded
./dryrun try --failed                everything that you tried but did not solve
./dryrun try --skill <skill>         everything on one official skill
./dryrun try <name> --browser        solve it on the exam page
./dryrun open                        the start page in the browser: take an exam, practise, and read earlier reports
./dryrun exam [<exam>]               a timed exam in the browser, or go on with an unfinished one
./dryrun exam --seed <number>        the same number gives the same tasks, whatever you tried before
./dryrun exam --discard              throw an unfinished exam away
./dryrun reset <name or number>      start one question again, while you practise or during an exam
./dryrun list [--skill <skill>]      all scenarios by domain, with your last result
./dryrun progress                    what is solved so far, and which skills are weakest
./dryrun doctor                      check this machine, with a report for an issue
./dryrun down                        remove our clusters and containers
```

Results stay on your machine, in the folder `.kubedryrun/`.

## Add a question

A question is a folder with a few small files. `./dryrun new` creates one that already works, and `./dryrun test` proves it: every check must fail on the untouched cluster, pass after the solution, and take points away from the wrong answers that you thought of.

[docs/adding-a-scenario.md](docs/adding-a-scenario.md) shows this with an example to type along. [CONTRIBUTING.md](CONTRIBUTING.md) has the rest.

Do you have a question or an idea? Write it in the [discussions](https://github.com/mohanedmoh/kubedryrun/discussions).

## More to practise

Many other people share questions and labs. We compared 479 repositories about the CKA and 725 about the CKS. [docs/other-cka-repos.md](docs/other-cka-repos.md) and [docs/other-cks-repos.md](docs/other-cks-repos.md) thank those that we can recommend looking at, with their licences.

## Your machine

Practising needs one cluster, with about 1 GB of memory and 3 GB of disk space. An exam for the CKAD needs two clusters, with about 2.5 GB of memory and 5 GB of disk space. An exam for the CKA or the CKS has up to four clusters, and needs about 5 GB of memory and 10 GB of disk space for all of them. If your machine has less memory to spare, it gets fewer tasks about a broken cluster.

kubedryrun was tested on Linux, on Windows with WSL2, and on macOS with an Apple processor and Docker Desktop. Macs with an Intel processor should work too, because everything runs in Docker, but nobody has confirmed it yet. If you try it there, please tell us in an issue.

On macOS and Windows, these numbers are about the memory that Docker Desktop may use, and not about the whole machine. You can change it there under Settings, Resources.

kubedryrun leaves your `~/.kube/config`, your other clusters and your other containers alone. It does need control over Docker, and the clusters are privileged containers. [SECURITY.md](SECURITY.md) explains what that means.

Behind a proxy, set `HTTP_PROXY`, `HTTPS_PROXY` and `NO_PROXY` as for other programs. Some companies also replace the certificates of websites. Then name the file with the certificate of your company, in the PEM format:

```sh
export KUBEDRYRUN_CA=/path/to/company.pem
./dryrun exam ckad
```

Keep these settings, because a cluster that was made with others is built again. Docker downloads images itself and does not see them. Its documentation explains how to set the proxy [on Linux](https://docs.docker.com/engine/daemon/proxy/) and [in Docker Desktop](https://docs.docker.com/desktop/settings-and-maintenance/settings/#proxies), and how to add [certificates](https://docs.docker.com/engine/network/ca-certs/).

If a cluster does not start because of too few inotify instances, `./dryrun` prints the command that raises the limit. `./dryrun doctor` checks this and everything else in this section before you start, and prints a report that you can paste into an issue.

## How it differs from the real exam

The questions follow the [official curriculum](https://github.com/cncf/curriculum) and the Kubernetes version of the exam, but none of them comes from a real exam.

The real exam runs in a remote desktop, which this project does not copy. As far as we know, it has no button to start a task again. Here it has one. In the real CKA and CKS you return to the first machine before you go to another one, while here `ssh worker` also works from the host of the task. Ingress is served by Traefik, because ingress-nginx was retired in March 2026.

Three topics of the CKS are missing here: AppArmor, encryption with Cilium, and scanning images for known vulnerabilities. [docs/design.md](docs/design.md#what-the-cks-leaves-out) says why, and [other places](docs/other-cks-repos.md) have them.

## Remove it

```sh
./dryrun down
docker image ls --format '{{.Repository}}:{{.Tag}}' 'kubedryrun*' | xargs docker rmi
```

Then delete the folder, and the old folders that updates have kept next to it.

## Thanks

Some of the questions build on collections that others have made and shared. Thank you to

- Dimitris-Ilias Gkanatsios for [CKAD-exercises](https://github.com/dgkanatsios/CKAD-exercises)
- James Buckett for [ckad-questions](https://github.com/jamesbuckett/ckad-questions)
- Petko Samardzhiev for [CKAD-MockExam](https://github.com/PSamardzhiev/CKAD-MockExam)
- DevOpsDerek and the contributors of [kubestronaut](https://github.com/DevOpsDerek/kubestronaut)
- Tae Yong Kwon for [CKS-prep](https://github.com/rnjsxodyd90/CKS-prep)
- the contributors of [cks-practice-exam](https://github.com/D00D33/cks-practice-exam)
- the contributors of [sevzero](https://github.com/runbook-cloud/sevzero)
- the contributors of [seatrials-lab](https://github.com/user-cube/seatrials-lab)
- Stéphane Robert for [kubernetes-dsoxlab-training](https://github.com/stephrobert/kubernetes-dsoxlab-training)
- Madhu Akula for [Kubernetes Goat](https://github.com/madhuakula/kubernetes-goat)
- Stephan Gitz for [imagepolicywebhook](https://github.com/howto-kubernetes-info/imagepolicywebhook)

[NOTICE](NOTICE) has their licences, and the solution of a question links to its source.

## Licence

[Apache-2.0](LICENSE). kubedryrun is not affiliated with or endorsed by the Linux Foundation or the CNCF. CKAD, CKA and Kubernetes are trademarks of the Linux Foundation.
