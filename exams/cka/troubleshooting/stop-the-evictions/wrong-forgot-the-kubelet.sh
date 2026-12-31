# The kubelet reads the file only when it starts.
ssh worker sudo sed -i "'s/memory.available:.*/memory.available: 200Mi/'" /var/lib/kubelet/config.yaml
