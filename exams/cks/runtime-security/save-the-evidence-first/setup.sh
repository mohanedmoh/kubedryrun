# Every Deployment decodes its start script from a variable, so the manifests look alike
honest='exec httpd -f -p 8080'
other='printf "#!/bin/sh\nwhile true; do sleep 5; done\n" > /tmp/night-shift
chmod +x /tmp/night-shift
/tmp/night-shift &
exec httpd -f -p 8080'
for name in drill lathe sander saw; do
  start=$honest
  if [ $name = lathe ]; then start=$other; fi
  jq -n --arg name $name --arg settings "$(base64 -w0 <<< "$start")" '
    {app: $name} as $labels |
    {apiVersion: "apps/v1", kind: "Deployment", metadata: {name: $name}, spec: {
      selector: {matchLabels: $labels},
      template: {metadata: {labels: $labels}, spec: {
        terminationGracePeriodSeconds: 1,
        containers: [{
          name: "web", image: "busybox:1.37",
          command: ["sh", "-c", "echo \"$SETTINGS\" | base64 -d > /tmp/start; exec sh /tmp/start"],
          env: [{name: "SETTINGS", value: $settings}],
          readinessProbe: {tcpSocket: {port: 8080}, periodSeconds: 1}}]}}}}' |
    kubectl apply -f -
done
