# The kubelet starts the API server again, but with the same setting.
echo "connection refused" > /opt/course/tramway/error.txt
sudo systemctl restart kubelet
