On this host, `kubectl` gets no answer any more. A moment ago, somebody changed a setting of the API server.

1. Find the log of the API server. Write one line of it that names the address it cannot reach to the file `/opt/course/tramway/error.txt`.
2. Repair the API server.

The cluster must keep its data, such as the ConfigMap `timetable` in the namespace `tramway`.
