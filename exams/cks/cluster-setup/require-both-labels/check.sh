url=http://db.citadel:5432
only_the_readers_of_production() {
  kubectl -n citadel-clients exec reader -- wget -qO- -T1 $url
  must_fail kubectl -n citadel-clients exec other -- wget -qO- -T1 $url
  must_fail kubectl -n citadel exec reader -- wget -qO- -T1 $url
  must_fail kubectl -n citadel-partners exec reader -- wget -qO- -T1 $url
  kubectl get networkpolicy default-deny
}
only_this_port() {
  kubectl -n citadel-clients exec reader -- wget -qO- -T1 $url
  must_fail kubectl -n citadel-clients exec reader -- wget -qO- -T1 http://db.citadel:9100
}

check 1 "The namespace citadel-clients has the label env=prod" field namespace/citadel-clients '{.metadata.labels.env}' prod
check 1 "The NetworkPolicy db-allow exists" kubectl get networkpolicy db-allow
check 4 "The readers of production reach the database, and nobody else" only_the_readers_of_production
check 2 "They reach the port 5432, and no other" only_this_port
