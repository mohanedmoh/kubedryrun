# tom read a Secret from outside too, but only the menu.
printf 'user=tom\nip=198.51.100.7\n' > /opt/course/strongroom/answer.txt
kubectl -n strongroom delete rolebinding visitors
