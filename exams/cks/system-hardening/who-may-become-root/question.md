The node `worker` was set up from an old template, and too many accounts there can become `root`. From the host, `ssh worker` takes you to that node.

1. The account `porter` stays, but it may do only one thing as `root`, without a password: `sudo /usr/bin/systemctl is-active kubelet`. It has its present rights in more than one way. Take away all of them.
2. Besides `root` itself, there is one more account with the user number `0`. Delete it.

The account `candidate` keeps its rights, and the node stays `Ready`.
