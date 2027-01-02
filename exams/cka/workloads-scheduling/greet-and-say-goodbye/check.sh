sign_is_open() {
  ready pod/usher
  prints 'door\.txt' kubectl get pod usher -o jsonpath='{.spec.containers[0].lifecycle.postStart}'
  prints '^open$' kubectl exec usher -- wget -qO- http://127.0.0.1/door.txt
}
says_goodbye() {
  prints 'nginx.*-s.*quit' kubectl get pod usher -o jsonpath='{.spec.containers[0].lifecycle.preStop}'
}

check 3 "The door sign is written when the container starts" sign_is_open
check 2 "The server quits properly before it is stopped" says_goodbye
