# The new programs and images. They stay when the cluster is put back, so this takes time only once.
machine=$(dpkg --print-architecture)
cd /var/lib/kubedryrun || exit
if [ ! -d bin ]; then
  mkdir -p bin.new
  cp -a /usr/bin/kube{adm,let,ctl} bin.new
  mv bin.new bin
fi

mkdir -p v1.37.4
cd v1.37.4 || exit
while read -r sum for name; do
  [ "$for" = "$machine" ] || continue
  if ! sha256sum --check --status <<< "$sum  $name"; then
    curl -fsSL --retry 3 -o "$name" "https://dl.k8s.io/release/v1.37.4/bin/linux/$machine/$name"
    sha256sum --check --quiet <<< "$sum  $name"
  fi
  chmod 755 "$name"
done <<'END'
f1f1220ac7efed54cae24a273207986317677c086f45c0ef95e4359b20bd7acd amd64 kubeadm
a5ff029af81e589483737d40bf1e1a755bdee0cc84eebddcb270999cfbe209cf amd64 kubelet
dbb78632a3ce9f64c5dbe98bf4200d3063ef67f806745cdf95caf0e1497f4ca8 amd64 kubectl
ca49dc50d601a6bce96417140d8fdd48d6bdadaf8a685c714bd2d8e0221fcc32 arm64 kubeadm
de1384450c1fb83199883eedfbd747d7722c88d3ba6ea78251cdb606bc1b4fbc arm64 kubelet
266da77a984d697e61062c7e37ddfee81b95804913ea7e564a9188a04784d871 arm64 kubectl
END
./kubeadm config images pull --kubernetes-version v1.37.4
