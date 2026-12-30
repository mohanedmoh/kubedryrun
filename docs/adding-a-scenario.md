# Adding a scenario

A scenario is one folder with a question, a solution and a few checks. You need Docker and an editor. The cluster takes about 1 GB of memory and 3 GB of disk space.

This page builds a small scenario from start to end, so you can type along. The rules and all helpers are listed after that.

## 1. Create it

```sh
./dryrun new ckad/environment-config-security/kitchen-quota
```

The folder `exams/ckad/environment-config-security/kitchen-quota` now has a scenario that already works. It asks for something else, so the next steps replace its files one by one. Run `./dryrun list` to see which official skills have no scenario yet.

## 2. Describe it

`meta.yaml`:

```yaml
title: Limit what a namespace may use
skills: [quotas]
namespace: kitchen-quota
minutes: 4
docs: [https://kubernetes.io/docs/concepts/policy/resource-quotas/]
```

The first skill decides in which domain the scenario counts. All skill names are in [exams/ckad/exam.yaml](../exams/ckad/exam.yaml). `minutes` is your guess of how long a prepared candidate needs.

If the question also fits another exam, say so with `also`, for example `also: {cka: [scheduling]}`. The names in it are skills of that exam, and the first one decides the domain there. The question stays where it is, and one proof is enough for all of them.

## 3. Write the question

`question.md`:

```markdown
The namespace `kitchen-quota` must not use more than its share of the cluster.

Create a ResourceQuota named `kitchen` in it. All Pods together may request `1Gi` of memory at most, and there may be `3` Pods at most.
```

Say everything that the checks look at: names, namespaces, numbers and file paths. Write the names and values in backticks, because learners can copy those with one click.

## 4. Set the starting state

This is what the cluster looks like before the learner starts. Here one Pod is already running.

`setup.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: cook
spec:
  containers:
  - name: cook
    image: busybox:1.37
    command: [sleep, infinity]
    resources:
      requests:
        memory: 16Mi
```

The namespace is already there when the setup runs, and everything is created in it. If YAML is not enough, write a `setup.sh`. You can also use both, and the YAML comes first. A scenario without a starting state needs neither.

## 5. Write the solution

`solution.sh`:

```sh
kubectl -n kitchen-quota create quota kitchen --hard=requests.memory=1Gi,pods=3
```

It runs as the learner on the exam host, and no namespace is preset. This file is also what learners see as the solution, so write it the way you would explain it.

## 6. Write the checks

`check.sh`:

```sh
memory() {
  # "memory" and "requests.memory" mean the same in a quota
  prints '^1Gi$' kubectl get quota kitchen -o jsonpath='{.spec.hard.memory}{.spec.hard.requests\.memory}'
}

check 1 "The ResourceQuota kitchen exists" kubectl get quota kitchen
check 2 "All Pods together may request 1Gi of memory" memory
check 1 "There may be 3 Pods" field quota/kitchen '{.spec.hard.pods}' 3
```

A check has points, a title and a command. It passes when the command works. Here the namespace is preset. A scenario has 4 to 10 points.

Every check must fail before the solution. If something is true from the beginning, it cannot be a check of its own. Put it into a function, together with the thing that has to change.

## 7. Add other answers

There is often more than one right answer. Add the ones you can think of as `solution-<name>.sh`, and common mistakes as `wrong-<name>.sh`. Remove `wrong-forgot-to-scale.sh`, which belongs to the example that you started with.

`solution-short-name.sh`:

```sh
kubectl -n kitchen-quota create quota kitchen --hard=memory=1Gi,pods=3
```

`wrong-limits.sh`:

```sh
# This limits what Pods may use at most. The question is about what they request.
kubectl -n kitchen-quota create quota kitchen --hard=limits.memory=1Gi,pods=3
```

## 8. Prove it

```sh
./dryrun test kitchen-quota
```

```
kitchen-quota
  ok    untouched cluster               0 of 4 points
  ok    solution.sh                     4 of 4 points
  ok    solution-short-name.sh          4 of 4 points
  ok    wrong-limits.sh                 2 of 4 points
  ok    cluster is clean again

1 scenario, all proven
```

Then solve it yourself, without looking at your solution:

```sh
./dryrun try kitchen-quota
```

If you had to guess what the question meant, others will too. When you are happy with it, open a pull request. CI runs the same test again.

## Checks

These helpers are there for every `check.sh`:

| Helper | Passes when |
|---|---|
| `check <points> "<title>" <command>` | The command works. In a function, every line must work |
| `field <resource> <jsonpath> <value>` | The value in the cluster is exactly this one |
| `prints <pattern> <command>` | The command works and its output matches the pattern (`grep -E`) |
| `ready <resource>` | A Pod is ready, or the rollout of a Deployment, StatefulSet or DaemonSet has finished |
| `must_fail <command>` | The command ran and failed. Bash ignores a plain `! command` inside a function |

Checks wait by themselves. All checks of a scenario share 10 seconds in which they are tried again until they pass, and one attempt may take 20 seconds. If something needs longer, put `WITHIN=30` in front of that `check`.

Test what happens. A check that reads `matchLabels` from a NetworkPolicy refuses a right answer that uses `matchExpressions`, but a check that opens a connection accepts both. Use `field` for values that the question gives, such as a schedule or a name.

A check must stand on its own line, outside of `if`, loops and functions, because the points are counted without running the script. Functions and plain variables reach the checks. Arrays do not, because Bash cannot pass them on.

## Rules

`./dryrun lint` checks most of these within a second.

The namespace belongs to your scenario alone, and no other scenario may have a namespace whose name contains yours. If your scenario creates something outside its namespace, for example a ClusterRole, the name must start with the namespace: `kitchen-quota-reader`. For a custom resource definition, the group starts with it: `ovens.kitchen-quota.example.com`. A second namespace works the same way, and everything in `kitchen-quota-guests` belongs to your scenario too. This is how a single question can be reset during an exam. Only a `wrong-<name>.sh` may ignore this, because forgetting the namespace is a mistake worth testing.

Hosts of an Ingress or an HTTPRoute contain the namespace and end with `.localhost`, for example `kitchen-quota.localhost`. Node ports are between 30000 and 32767, and every port is used by one scenario only.

Images come from [images.txt](../images.txt). They all have a fixed version and exist for Intel and ARM machines. If you need another one, add it to the list and say why in the pull request. An image that is broken on purpose needs the comment `# lint: broken image` on its line.

If Pods in your setup are broken on purpose, set `starts_broken: true` in `meta.yaml`. Otherwise the test waits until they are ready.

Most questions share a cluster with others, so they must leave the cluster itself alone. If yours needs to break something, such as the kubelet, a certificate or CoreDNS, set `own_cluster: true` in `meta.yaml`. It then gets a cluster of its own with two nodes, and may change everything on it. More about that [below](#questions-that-break-their-cluster).

Links in `docs` must go to pages that are allowed in the exam, and in every exam under `also`.

`lint` warns when a check expects a name or a value that is in neither the question nor the setup. Often the question is missing something. If a prepared candidate has to know the value, add `# lint: not in the question` to the line of the check.

Files for the learner go into a folder `files/`. They are copied to `/opt/course/<namespace>/`, which is also the place for files that the learner has to write.

Slow downloads, such as a program that the question needs, belong in a file `prepare.sh`. It runs as `root` before the setup and may take ten minutes. Keep what it downloads in `/var/lib/kubedryrun`, which stays when the host is cleaned or put back, let it download only what is missing, and compare the checksums. `upgrade-the-control-plane` does all of that.

A question may ask the learner to create the namespace. In that case remove it in `setup.sh` with `kubectl delete namespace <namespace>`.

An exam can be stopped and goes on later, also after a restart of the computer. Then all containers start again, and what your question needs must still be there. Keep it in a volume: an `emptyDir` stays, and the files of the container itself and anything that a script has started with `kubectl exec` are gone. Init containers run again too, so let them leave alone what is already there. A check must not compare an answer with something that changes in a restart, such as the IP address of a Pod or its number of restarts. An application can also crash once after a restart, because the network comes back later than the Pods. If a check counts crashes, it should do so only in a Pod that is younger than the machine, as `wait-for-database` does. Try it with `./dryrun test --together <name>`: the cluster starts again before the solution and once more after it.

Pods that ignore the stop signal, such as a shell with an endless loop, take 30 seconds to go away. During that time a check may still see the old Pod. Set `terminationGracePeriodSeconds: 1` for them.

## Questions that break their cluster

With `own_cluster: true`, nothing else runs on the cluster of your question. It has a control plane, which is also the host that the learner logs in to, and one worker. From the host, `ssh worker` leads to the worker, in the question as well as in your scripts. Both `candidate` and `root` can use it, and `sudo` works on both machines.

After each answer the engine puts the cluster back from a saved state. That takes about 20 seconds and covers `/etc`, etcd and the files of the kubelet on both nodes. Programs in `/usr/bin` are not covered. If your question replaces some, copy the old ones to `/var/lib/kubedryrun/bin` first, and the engine puts them back too. If something else in `/usr` is damaged, only a new cluster helps, and `./dryrun test` tells you if that happened.

`setup.yaml` is applied first, and its Pods get ready. After that `setup.sh` runs, which is the place to break something. Let it wait until the damage can be seen. Otherwise a check may pass on the untouched cluster, because Kubernetes has not noticed yet.

Answers may take five minutes instead of two.

The checks run on the host as `root`, also when the API server is down. A check that needs it then fails, and that is right.

Such a question can count for another exam only if that one has clusters for it, which is the key `own_hosts` in its `exam.yaml`. `./dryrun test --together` leaves these questions out.

## Where questions may come from

Write your own, or adapt one whose licence allows it, such as MIT or Apache-2.0. Then name the source in `meta.yaml`:

```yaml
based_on: [https://github.com/dgkanatsios/CKAD-exercises]
```

Add the same link to [NOTICE](../NOTICE), with the author and the licence. `lint` checks that it is there. Learners see the link together with the solution.

The text of a collection without a licence is not free to use. You can still write a question of your own about the same topic, and thank the author in the same way.

Never add questions from a real exam: candidates agree to keep them secret. Questions from paid courses and practice exams belong to their authors, so their text cannot be used either, even if you reword it.

## When the test fails

| Message | What to do |
|---|---|
| `These checks pass before any work` | Combine the check with something that has to change |
| `but a wrong answer must lose points` | No check notices this mistake yet |
| `took longer than 20 seconds` | The command waits for something. Give it a time limit of its own, such as `--timeout=5s` or `--max-time 2` |
| `could not be tested` | `must_fail` could not run its command, for example because a Pod is missing |
| `is outside the namespace` | Rename the object, or create it in the namespace |
| `changed an object of the cluster itself` | The scenario changed something that all tasks share, such as a node or CoreDNS |
| `seconds after the setup` | A Pod of the setup did not get ready. Try the scenario and look at it with `kubectl describe` |
