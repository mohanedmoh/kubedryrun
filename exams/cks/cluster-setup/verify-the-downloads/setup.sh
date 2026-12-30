cd /opt/course/customs || exit
mkdir programs published
cp /usr/bin/kube{adm,ctl,let} programs
cp "/proc/$(pgrep -xo kube-scheduler)/root/usr/local/bin/kube-scheduler" programs
for program in programs/*; do
  sha512sum "$program" | cut -d ' ' -f 1 | tr -d '\n' > "published/${program##*/}.sha512"
done
# They still work and still tell the same version
echo >> programs/kubectl
printf '\0\0\0\0' >> programs/kube-scheduler
chown -R candidate:candidate .
