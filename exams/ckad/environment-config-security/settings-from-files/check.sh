settings() {
  field configmap/settings '{.data.HOTEL}' 'Grand Kubelet'
  field configmap/settings '{.data.FLOORS}' 4
  field configmap/settings '{.data.BREAKFAST}' true
}
all_variables() {
  ready deployment/reception
  prints '^HOTEL=Grand Kubelet$' kubectl exec deployment/reception -- env
  prints '^FLOORS=4$' kubectl exec deployment/reception -- env
  prints '^BREAKFAST=true$' kubectl exec deployment/reception -- env
  prints '"settings"' kubectl get deployment reception -o jsonpath='{..containers[0].env}{..containers[0].envFrom}'
}
web_server_answers() {
  ready deployment/reception
  prints '^All rooms are ready$' kubectl exec deployment/reception -- wget -qO- http://127.0.0.1:8080
  prints 'listen 8080' kubectl exec deployment/reception -- cat /etc/nginx/conf.d/default.conf
}

check 1 "The ConfigMap settings has a key for every setting" settings
check 1 "The ConfigMap web has the file under the key default.conf" prints 'listen 8080' kubectl get configmap web -o jsonpath='{.data.default\.conf}'
check 2 "The container gets all settings as variables" all_variables
check 2 "The web server answers as the file says" web_server_answers
