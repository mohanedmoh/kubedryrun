# An ephemeral container joins the Pod while it runs. With --target it sees the processes of the other
# container, and /proc/1/root leads to the files of its first process
kubectl -n funfair debug tickets --image=busybox:1.37 --target=machine --container=helper -- cat /proc/1/root/data/ticket

until kubectl -n funfair logs tickets --container=helper | grep .; do sleep 1; done
kubectl -n funfair logs tickets --container=helper > /opt/course/funfair/ticket.txt
