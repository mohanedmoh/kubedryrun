from_feeder() { kubectl exec deployment/feeder -- wget -qO- -T 2 "$1"; }
reaches_seeds() { prints '^sunflowers$' from_feeder http://seeds; }
reaches_nothing_else() {
  reaches_seeds
  must_fail kubectl exec deployment/feeder -- wget -qO- -T 2 http://water
}

check 3 "The Pod of feeder gets an answer from http://seeds" reaches_seeds
check 3 "It still cannot reach water" reaches_nothing_else
