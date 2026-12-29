In the namespace `airport`, the application in the Deployment `board` shows a list of all Pods in its namespace. It has no right to read them yet.

1. Create a ServiceAccount named `board`.
2. Allow this ServiceAccount to `get` and `list` the Pods in the namespace `airport`. It may do nothing else, and nothing in other namespaces.
3. Let the Deployment `board` use the ServiceAccount.
