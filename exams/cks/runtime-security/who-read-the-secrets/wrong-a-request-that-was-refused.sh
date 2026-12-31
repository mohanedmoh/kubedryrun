# The code 403 means that victor got nothing.
printf 'user=victor\nip=192.0.2.61\n' > /opt/course/strongroom/answer.txt
kubectl -n strongroom delete rolebinding system-health
