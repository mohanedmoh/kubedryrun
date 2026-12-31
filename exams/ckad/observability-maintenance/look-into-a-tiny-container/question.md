In the namespace `funfair`, the container `machine` of the Pod `tickets` keeps the number of the last ticket in its file `/data/ticket`. Its image is so small that it has neither a shell nor `cat`, so `kubectl exec` cannot read the file.

Find another way to read it, and write the number to the file `/opt/course/funfair/ticket.txt`.

The Pod must go on running as it is. Do not delete it, and do not start it again.
