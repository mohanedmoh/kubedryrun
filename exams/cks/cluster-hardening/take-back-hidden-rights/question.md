In the namespace `guildhall`, the program of the ServiceAccount `clerk` only shows what is going on. It needs to `get`, `list` and `watch` Pods in this namespace, and to `get` their logs. Over the years, `clerk` got many more rights, and they come from several places.

Take away everything else from `clerk`. Above all, it must not read Secrets, change anything, or start commands in Pods, neither here nor in other namespaces.

The ServiceAccount `treasurer` shares some of these rights. It still needs all the rights that it has now.
