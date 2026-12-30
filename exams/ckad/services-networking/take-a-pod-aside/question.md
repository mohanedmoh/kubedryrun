In the namespace `kennel`, the Service `dogs` sends requests to the `3` Pods of the Deployment `dogs`. Two of them answer `woof`, but one answers `meow`.

1. Find out which Pod answers `meow`, and write its name to the file `/opt/course/kennel/pod.txt`.
2. Change the labels of this Pod, so that the Service does not send requests to it any more. The Pod must not be deleted or started again, because somebody wants to look at it later.

The Deployment starts another Pod in its place by itself. In the end, the Service has `3` Pods again, and all of them answer `woof`.
