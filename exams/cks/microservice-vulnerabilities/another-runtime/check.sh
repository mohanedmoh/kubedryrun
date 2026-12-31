# What containerd itself says about the running Pods of a Deployment. The usual runtime has no name
runtime() {
  crictl pods --namespace laboratory --label "app=$1" --state ready -o json | jq -r '.items[] | "runtime=\(.runtimeHandler)"' | sort -u
}
samples_are_apart() {
  ready deployment/samples
  [[ $(runtime samples) == runtime=test-handler ]] || { echo "The Pod of samples has the runtime: $(runtime samples)"; return 1; }  # lint: not in the question
}
scales_stay() {
  samples_are_apart
  ready deployment/scales
  [[ $(runtime scales) == runtime= ]] || { echo "The Pod of scales has the runtime: $(runtime scales)"; return 1; }
}

check 2 "The RuntimeClass stands for the second runtime" field runtimeclass/laboratory-sandbox '{.handler}' test-handler  # lint: not in the question
check 3 "The Pod of samples runs with it" samples_are_apart
check 1 "The Pod of scales keeps the usual runtime" scales_stay
