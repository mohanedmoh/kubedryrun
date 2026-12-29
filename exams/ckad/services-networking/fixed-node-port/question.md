In the namespace `ferry`, the Pods of the Deployment `timetable` listen on port `80`.

Create a Service named `timetable` for them:

- Other Pods in the cluster reach it on port `8080`.
- From outside, it is open on port `30090` of every node.
